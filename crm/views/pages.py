from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views import View
from django.views.generic import TemplateView

from ..permissions import AdminRequiredMixin, StaffRequiredMixin


class HomeRedirectView(LoginRequiredMixin, View):
    def get(self, request):
        if request.user.is_admin:
            return redirect("crm:dashboard")
        return redirect("crm:orders")


class SectionView(TemplateView):
    template_name = "crm/section_placeholder.html"
    title = ""

    def get_title(self):
        return self.title

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.get_title()
        return ctx


class DashboardView(AdminRequiredMixin, SectionView):
    title = "Дашборд"


class OrdersView(StaffRequiredMixin, SectionView):
    title = "Заказы"

    def get_title(self):
        return "Заказы" if self.request.user.is_admin else "Мои заказы"


class KanbanView(AdminRequiredMixin, SectionView):
    title = "Канбан"


class ScheduleView(StaffRequiredMixin, SectionView):
    title = "Расписание"


class ClientsView(AdminRequiredMixin, SectionView):
    title = "Клиенты"


class ServicesView(AdminRequiredMixin, SectionView):
    title = "Услуги"


class StaffView(AdminRequiredMixin, SectionView):
    title = "Сотрудники"


class PaymentsView(AdminRequiredMixin, SectionView):
    title = "Оплаты"
