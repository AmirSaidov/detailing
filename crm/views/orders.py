import datetime

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, FormView, ListView, TemplateView

from ..forms import OrderCommentForm, OrderForm, PaymentForm
from ..models import Car, Client, Order, Service
from ..permissions import AdminRequiredMixin, StaffRequiredMixin
from ..services import change_status, create_order

User = get_user_model()


def visible_orders(user):
    qs = Order.objects.all()
    if not user.is_admin:
        qs = qs.filter(master=user)
    return qs


def masters_qs():
    return User.objects.filter(role=User.Role.MASTER, is_active=True).order_by("first_name", "username")


def wants_json(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


class OrderListView(StaffRequiredMixin, ListView):
    template_name = "crm/orders/list.html"
    context_object_name = "orders"
    paginate_by = 20

    def get_queryset(self):
        g = self.request.GET
        qs = visible_orders(self.request.user)
        if g.get("status"):
            qs = qs.filter(status=g["status"])
        if g.get("master") and self.request.user.is_admin:
            qs = qs.filter(master_id=g["master"])
        if g.get("source"):
            qs = qs.filter(source=g["source"])
        if g.get("date"):
            try:
                qs = qs.filter(start__date=datetime.date.fromisoformat(g["date"]))
            except ValueError:
                pass
        q = g.get("q", "").strip()
        if q:
            q_clean = q.replace(" ", "").replace("-", "")
            qs = qs.filter(Q(client__name__icontains=q) | Q(client__phone__icontains=q_clean))
        return (
            qs.select_related("client", "car", "master")
            .prefetch_related("items__service")
            .annotate(total_sum=Sum("items__price"))
            .order_by("-start")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        ctx["page_title"] = "Заказы" if self.request.user.is_admin else "Мои заказы"
        ctx["f"] = {k: g.get(k, "") for k in ("q", "status", "master", "source", "date")}
        ctx["statuses"] = Order.Status.choices
        ctx["sources"] = Order.Source.choices
        ctx["masters"] = masters_qs()
        params = g.copy()
        params.pop("page", None)
        ctx["query_string"] = params.urlencode()
        ctx["has_filters"] = any(ctx["f"].values())
        return ctx


class OrderCreateView(AdminRequiredMixin, FormView):
    form_class = OrderForm
    template_name = "crm/orders/form.html"

    def get_initial(self):
        g = self.request.GET
        initial = {}
        if g.get("client", "").isdigit():
            initial["client"] = g["client"]
        return initial

    def form_valid(self, form):
        data = form.cleaned_data
        with transaction.atomic():
            client = data["client"] or Client.objects.create(
                name=data["new_client_name"].strip(),
                phone=data["new_client_phone"],
            )
            car = data["car"]
            if not car and data["new_car_brand"] and data["new_car_model"]:
                car = Car.objects.create(
                    client=client,
                    brand=data["new_car_brand"],
                    model=data["new_car_model"],
                    plate=data["new_car_plate"],
                )
            order = create_order(
                client=client,
                services=data["services"],
                start=data["start"],
                car=car,
                master=data["master"],
                comment=data["comment"],
                source=Order.Source.CRM,
            )
        messages.success(self.request, f"Заказ №{order.pk} создан.")
        return redirect("crm:order_detail", pk=order.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = ctx["form"]
        ctx["page_title"] = "Новый заказ"
        ctx["services"] = Service.objects.filter(is_active=True)
        ctx["selected_services"] = [str(v) for v in (form["services"].value() or [])]
        ctx["cars"] = Car.objects.select_related("client").order_by("brand", "model")
        ctx["selected_car"] = str(form["car"].value() or "")
        return ctx


class OrderDetailView(StaffRequiredMixin, DetailView):
    template_name = "crm/orders/detail.html"
    context_object_name = "order"

    def get_queryset(self):
        return visible_orders(self.request.user).select_related("client", "car", "master")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order = self.object
        ctx["page_title"] = f"Заказ №{order.pk}"
        ctx["items"] = order.items.select_related("service")
        ctx["payments"] = order.payments.all()
        ctx["logs"] = order.logs.select_related("user")
        ctx["statuses"] = [
            {"value": v, "label": label, "color": Order.STATUS_COLORS[v]}
            for v, label in Order.Status.choices
            if v != order.status
        ]
        ctx.setdefault("payment_form", PaymentForm(order=order))
        ctx.setdefault("comment_form", OrderCommentForm(instance=order))
        return ctx


class OrderStatusView(StaffRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(visible_orders(request.user), pk=pk)
        changed = change_status(order, request.POST.get("status", ""), user=request.user)
        if wants_json(request):
            return JsonResponse({
                "ok": True,
                "status": order.status,
                "label": order.get_status_display(),
                "color": order.status_color,
            })
        if changed:
            messages.success(request, f"Статус: {order.get_status_display()}.")
        return redirect("crm:order_detail", pk=pk)


class OrderPaymentView(AdminRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        form = PaymentForm(request.POST, order=order)
        if form.is_valid():
            form.instance.order = order
            form.save()
            messages.success(request, f"Оплата {form.instance.amount} сом добавлена.")
            return redirect("crm:order_detail", pk=pk)
        view = OrderDetailView()
        view.setup(request, pk=pk)
        view.object = view.get_object()
        return view.render_to_response(view.get_context_data(payment_form=form))


class OrderCommentView(StaffRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(visible_orders(request.user), pk=pk)
        form = OrderCommentForm(request.POST, instance=order)
        if form.is_valid():
            Order.objects.filter(pk=order.pk).update(comment=form.cleaned_data["comment"])
            messages.success(request, "Комментарий сохранён.")
        return redirect("crm:order_detail", pk=pk)


class KanbanView(StaffRequiredMixin, TemplateView):
    template_name = "crm/orders/kanban.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.localdate()
        tomorrow = today + datetime.timedelta(days=1)
        qs = visible_orders(self.request.user)
        if self.request.user.is_admin:
            qs = qs.filter(start__date__in=[today, tomorrow])
        else:
            qs = qs.filter(
                Q(start__date__in=[today, tomorrow])
                | ~Q(status__in=[Order.Status.DONE, Order.Status.CANCELLED])
            )
        orders = list(
            qs
            .select_related("client", "car", "master")
            .prefetch_related("items__service")
            .order_by("start")
        )
        columns = []
        for value, label in Order.Status.choices:
            columns.append({
                "value": value,
                "label": label,
                "color": Order.STATUS_COLORS[value],
                "orders": [o for o in orders if o.status == value],
            })
        ctx["page_title"] = "Канбан"
        ctx["columns"] = columns
        ctx["today"] = today
        ctx["tomorrow"] = tomorrow
        return ctx
