import csv
import datetime

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from django.views.generic import ListView, TemplateView

from ..models import Client, Order, OrderItem, Payment
from ..permissions import AdminRequiredMixin

User = get_user_model()


def day_start(day):
    return timezone.make_aware(datetime.datetime.combine(day, datetime.time.min))


def revenue(start, end):
    return Payment.objects.filter(created_at__gte=start, created_at__lt=end).aggregate(s=Sum("amount"))["s"] or 0


def avg_check(start, end):
    orders = Order.objects.active().filter(start__gte=start, start__lt=end)
    count = orders.count()
    total = OrderItem.objects.filter(order__in=orders).aggregate(s=Sum("price"))["s"] or 0
    return round(total / count) if count else 0


def change(now, before):
    if not before:
        return None
    return round((now - before) / before * 100)


def kpi(title, value, before, suffix="", hint=""):
    return {"title": title, "value": value, "change": change(value, before), "suffix": suffix, "hint": hint}


class DashboardView(AdminRequiredMixin, TemplateView):
    template_name = "crm/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        now = timezone.localtime()
        today = now.date()
        tomorrow = today + datetime.timedelta(days=1)
        week_start = today - datetime.timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        prev_month_start = (month_start - datetime.timedelta(days=1)).replace(day=1)

        t0, t1 = day_start(today), day_start(tomorrow)
        y0 = day_start(today - datetime.timedelta(days=1))
        w0 = day_start(week_start)
        pw0 = day_start(week_start - datetime.timedelta(days=7))
        pw1 = day_start(tomorrow - datetime.timedelta(days=7))
        m0 = day_start(month_start)
        pm0 = day_start(prev_month_start)
        pm1 = pm0 + (t1 - m0)

        orders_today = Order.objects.active().filter(start__gte=t0, start__lt=t1).count()
        orders_yesterday = Order.objects.active().filter(start__gte=y0, start__lt=t0).count()
        new_clients = Client.objects.filter(created_at__gte=m0, created_at__lt=t1).count()
        new_clients_prev = Client.objects.filter(created_at__gte=pm0, created_at__lt=pm1).count()

        ctx["kpis"] = [
            kpi("Выручка сегодня", revenue(t0, t1), revenue(y0, t0), " сом", "к вчера"),
            kpi("Выручка за неделю", revenue(w0, t1), revenue(pw0, pw1), " сом", "к прошлой неделе"),
            kpi("Выручка за месяц", revenue(m0, t1), revenue(pm0, pm1), " сом", "к прошлому месяцу"),
            kpi("Заказов сегодня", orders_today, orders_yesterday, "", "к вчера"),
            kpi("Средний чек", avg_check(m0, t1), avg_check(pm0, pm1), " сом", "к прошлому месяцу"),
            kpi("Новых клиентов", new_clients, new_clients_prev, "", "за месяц, к прошлому"),
        ]

        days = [today - datetime.timedelta(days=i) for i in range(29, -1, -1)]
        by_day = dict(
            Payment.objects.filter(created_at__gte=day_start(days[0]), created_at__lt=t1)
            .annotate(day=TruncDate("created_at"))
            .values_list("day")
            .annotate(s=Sum("amount"))
        )

        popular = (
            OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
            .values("service__title")
            .annotate(c=Count("id"))
            .order_by("-c")[:8]
        )

        sources = dict(Client.objects.values_list("source").annotate(c=Count("id")))

        masters = User.objects.filter(role=User.Role.MASTER, is_active=True).order_by("first_name", "username")
        load = []
        for m in masters:
            orders = Order.objects.active().filter(master=m, start__gte=m0, start__lt=t1)
            hours = sum((o.end - o.start).total_seconds() for o in orders) / 3600
            load.append({"name": m.get_full_name() or m.username, "hours": round(hours, 1), "color": m.color})

        ctx["charts"] = {
            "revenue": {
                "labels": [d.strftime("%d.%m") for d in days],
                "values": [by_day.get(d, 0) for d in days],
            },
            "services": {
                "labels": [p["service__title"] for p in popular],
                "values": [p["c"] for p in popular],
            },
            "sources": {
                "labels": [label for _, label in Client.Source.choices],
                "values": [sources.get(value, 0) for value, _ in Client.Source.choices],
            },
            "masters": {
                "labels": [m["name"] for m in load],
                "values": [m["hours"] for m in load],
                "colors": [m["color"] for m in load],
            },
        }

        ctx["upcoming"] = (
            Order.objects.active()
            .filter(start__gte=t0, start__lt=t1)
            .exclude(status=Order.Status.DONE)
            .select_related("client", "car", "master")
            .prefetch_related("items__service")
            .order_by("start")
        )
        ctx["page_title"] = "Дашборд"
        ctx["today"] = today
        return ctx


class PaymentsView(AdminRequiredMixin, ListView):
    template_name = "crm/payments.html"
    context_object_name = "payments"
    paginate_by = 30

    def get_period(self):
        today = timezone.localdate()
        g = self.request.GET
        try:
            date_from = datetime.date.fromisoformat(g.get("from", ""))
        except ValueError:
            date_from = today.replace(day=1)
        try:
            date_to = datetime.date.fromisoformat(g.get("to", ""))
        except ValueError:
            date_to = today
        if date_to < date_from:
            date_from, date_to = date_to, date_from
        return date_from, date_to

    def get_queryset(self):
        date_from, date_to = self.get_period()
        qs = Payment.objects.filter(
            created_at__gte=day_start(date_from),
            created_at__lt=day_start(date_to + datetime.timedelta(days=1)),
        )
        method = self.request.GET.get("method", "")
        if method in Payment.Method.values:
            qs = qs.filter(method=method)
        return qs.select_related("order__client").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        if request.GET.get("export") == "csv":
            return self.export_csv()
        return super().get(request, *args, **kwargs)

    def export_csv(self):
        date_from, date_to = self.get_period()
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="payments_{date_from}_{date_to}.csv"'
        response.write("\ufeff")
        writer = csv.writer(response, delimiter=";")
        writer.writerow(["Дата", "Заказ", "Клиент", "Телефон", "Способ", "Сумма"])
        total = 0
        for p in self.get_queryset():
            total += p.amount
            writer.writerow([
                timezone.localtime(p.created_at).strftime("%d.%m.%Y %H:%M"),
                p.order_id,
                p.order.client.name,
                p.order.client.phone,
                p.get_method_display(),
                p.amount,
            ])
        writer.writerow(["", "", "", "", "Итого", total])
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        date_from, date_to = self.get_period()
        qs = self.get_queryset()
        ctx["page_title"] = "Оплаты"
        ctx["date_from"] = date_from
        ctx["date_to"] = date_to
        ctx["method"] = self.request.GET.get("method", "")
        ctx["methods"] = Payment.Method.choices
        ctx["total"] = qs.aggregate(s=Sum("amount"))["s"] or 0
        ctx["count"] = qs.count()
        labels = dict(Payment.Method.choices)
        ctx["by_method"] = [
            {"label": labels[row["method"]], "sum": row["s"]}
            for row in qs.values("method").annotate(s=Sum("amount")).order_by("-s")
        ]
        params = self.request.GET.copy()
        params.pop("page", None)
        params.pop("export", None)
        ctx["query_string"] = params.urlencode()
        return ctx
