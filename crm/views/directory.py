from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from ..forms import ServiceForm, StaffForm, StudioSettingsForm
from ..models import Order, OrderItem, Service, StudioSettings
from ..permissions import AdminRequiredMixin
from .dashboard import day_start

User = get_user_model()


class ServiceListView(AdminRequiredMixin, ListView):
    template_name = "crm/services/list.html"
    context_object_name = "services"

    def get_queryset(self):
        return Service.objects.annotate(
            used=Count("orderitem", filter=~Q(orderitem__order__status=Order.Status.CANCELLED))
        ).order_by("order", "title")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Услуги"
        return ctx


class ServiceCreateView(AdminRequiredMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = "crm/services/form.html"
    success_url = reverse_lazy("crm:services")
    extra_context = {"page_title": "Новая услуга"}

    def get_initial(self):
        last = Service.objects.order_by("-order").first()
        return {"order": (last.order + 1) if last else 1, "is_active": True}

    def form_valid(self, form):
        messages.success(self.request, f"Услуга «{form.instance.title}» добавлена.")
        return super().form_valid(form)


class ServiceUpdateView(AdminRequiredMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = "crm/services/form.html"
    success_url = reverse_lazy("crm:services")
    extra_context = {"page_title": "Редактировать услугу"}

    def form_valid(self, form):
        messages.success(self.request, "Изменения сохранены.")
        return super().form_valid(form)


class ServiceToggleView(AdminRequiredMixin, View):
    def post(self, request, pk):
        service = get_object_or_404(Service, pk=pk)
        service.is_active = not service.is_active
        service.save(update_fields=["is_active"])
        state = "включена" if service.is_active else "выключена"
        messages.success(request, f"Услуга «{service.title}» {state}.")
        return redirect("crm:services")


class ServiceMoveView(AdminRequiredMixin, View):
    def post(self, request, pk):
        services = list(Service.objects.order_by("order", "title"))
        index = next((i for i, s in enumerate(services) if s.pk == pk), None)
        if index is None:
            return redirect("crm:services")
        target = index - 1 if request.POST.get("dir") == "up" else index + 1
        if 0 <= target < len(services):
            services[index], services[target] = services[target], services[index]
            for i, s in enumerate(services, start=1):
                if s.order != i:
                    s.order = i
                    s.save(update_fields=["order"])
        return redirect("crm:services")


def month_start():
    return day_start(timezone.localdate().replace(day=1))


class StaffListView(AdminRequiredMixin, ListView):
    template_name = "crm/staff/list.html"
    context_object_name = "staff"

    def get_queryset(self):
        return User.objects.order_by("-is_active", "role", "first_name", "username")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        start = month_start()
        for user in ctx["staff"]:
            orders = Order.objects.active().filter(master=user, start__gte=start)
            user.month_orders = orders.count()
            user.month_done = orders.filter(status=Order.Status.DONE).count()
            user.month_revenue = OrderItem.objects.filter(order__in=orders).aggregate(s=Sum("price"))["s"] or 0
        ctx["page_title"] = "Сотрудники"
        ctx["month"] = timezone.localdate()
        return ctx


class StaffCreateView(AdminRequiredMixin, CreateView):
    model = User
    form_class = StaffForm
    template_name = "crm/staff/form.html"
    success_url = reverse_lazy("crm:staff")
    extra_context = {"page_title": "Новый сотрудник"}

    def get_initial(self):
        return {"role": User.Role.MASTER, "color": "#81D8D0", "is_active": True}

    def form_valid(self, form):
        messages.success(self.request, f"Сотрудник {form.instance.username} добавлен.")
        return super().form_valid(form)


class StaffUpdateView(AdminRequiredMixin, UpdateView):
    model = User
    form_class = StaffForm
    template_name = "crm/staff/form.html"
    success_url = reverse_lazy("crm:staff")
    context_object_name = "staff_user"
    extra_context = {"page_title": "Редактировать сотрудника"}

    def form_valid(self, form):
        if form.instance.pk == self.request.user.pk:
            if form.cleaned_data["role"] != User.Role.ADMIN or not form.cleaned_data["is_active"]:
                form.add_error(None, "Нельзя снять с себя роль администратора или отключить свой аккаунт.")
                return self.form_invalid(form)
        response = super().form_valid(form)
        if self.object.pk == self.request.user.pk:
            update_session_auth_hash(self.request, self.object)
        messages.success(self.request, "Изменения сохранены.")
        return response


class StudioSettingsView(AdminRequiredMixin, UpdateView):
    form_class = StudioSettingsForm
    template_name = "crm/settings.html"
    extra_context = {"page_title": "Настройки студии"}

    def get_object(self, queryset=None):
        return StudioSettings.load()

    def get_success_url(self):
        messages.success(self.request, "Настройки сохранены.")
        return reverse("crm:settings")
