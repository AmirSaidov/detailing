from django.contrib import messages
from django.db.models import Count, Max, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Replace
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from ..forms import CarForm, ClientForm
from ..models import Client, Order, OrderItem
from ..permissions import AdminRequiredMixin


def spent_subquery():
    return Subquery(
        OrderItem.objects.filter(order__client=OuterRef("pk"))
        .exclude(order__status=Order.Status.CANCELLED)
        .values("order__client")
        .annotate(s=Sum("price"))
        .values("s")
    )


def search_clients(qs, q):
    q = q.strip()
    if not q:
        return qs
    q_clean = q.replace(" ", "").replace("-", "")
    qs = qs.annotate(
        phone_clean=Replace(Replace("phone", Value(" "), Value("")), Value("-"), Value("")),
        plate_clean=Replace("cars__plate", Value(" "), Value("")),
    )
    return qs.filter(
        Q(name__icontains=q)
        | Q(phone_clean__icontains=q_clean)
        | Q(plate_clean__icontains=q_clean)
    ).distinct()


class ClientListView(AdminRequiredMixin, ListView):
    template_name = "crm/clients/list.html"
    context_object_name = "clients"
    paginate_by = 20

    def get_queryset(self):
        qs = Client.objects.all()
        qs = search_clients(qs, self.request.GET.get("q", ""))
        source = self.request.GET.get("source", "")
        if source:
            qs = qs.filter(source=source)
        ids = qs.values("pk")
        return (
            Client.objects.filter(pk__in=ids)
            .annotate(
                orders_count=Count("orders", filter=~Q(orders__status=Order.Status.CANCELLED)),
                last_visit=Max("orders__start", filter=~Q(orders__status=Order.Status.CANCELLED)),
                spent=spent_subquery(),
            )
            .prefetch_related("cars")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Клиенты"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["source"] = self.request.GET.get("source", "")
        ctx["sources"] = Client.Source.choices
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx["query_string"] = params.urlencode()
        return ctx


class ClientDetailView(AdminRequiredMixin, DetailView):
    model = Client
    template_name = "crm/clients/detail.html"
    context_object_name = "client"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        client = self.object
        orders = (
            client.orders.select_related("car", "master", "box")
            .prefetch_related("items__service")
            .annotate(total_sum=Sum("items__price"))
            .order_by("-start")
        )
        done_orders = [o for o in orders if o.status != Order.Status.CANCELLED]
        spent = sum(o.total_sum or 0 for o in done_orders)
        ctx["page_title"] = client.name
        ctx["orders"] = orders
        ctx["cars"] = client.cars.all()
        ctx["spent"] = spent
        ctx["orders_count"] = len(done_orders)
        ctx["avg_check"] = round(spent / len(done_orders)) if done_orders else 0
        ctx["car_form"] = CarForm()
        return ctx


class ClientCreateView(AdminRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = "crm/clients/form.html"
    extra_context = {"page_title": "Новый клиент"}

    def get_success_url(self):
        messages.success(self.request, "Клиент добавлен.")
        return reverse("crm:client_detail", args=[self.object.pk])


class ClientUpdateView(AdminRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = "crm/clients/form.html"
    extra_context = {"page_title": "Редактировать клиента"}

    def get_success_url(self):
        messages.success(self.request, "Изменения сохранены.")
        return reverse("crm:client_detail", args=[self.object.pk])


class CarCreateView(AdminRequiredMixin, CreateView):
    form_class = CarForm
    template_name = "crm/clients/car_form.html"

    def get_client(self):
        return get_object_or_404(Client, pk=self.kwargs["pk"])

    def form_valid(self, form):
        client = self.get_client()
        form.instance.client = client
        form.save()
        messages.success(self.request, "Автомобиль добавлен.")
        return redirect("crm:client_detail", pk=client.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Новый автомобиль"
        ctx["client"] = self.get_client()
        return ctx
