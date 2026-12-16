from django.urls import path

from . import views

app_name = "crm"

urlpatterns = [
    path("", views.HomeRedirectView.as_view(), name="home"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("orders/", views.OrdersView.as_view(), name="orders"),
    path("kanban/", views.KanbanView.as_view(), name="kanban"),
    path("schedule/", views.ScheduleView.as_view(), name="schedule"),
    path("clients/", views.ClientsView.as_view(), name="clients"),
    path("services/", views.ServicesView.as_view(), name="services"),
    path("staff/", views.StaffView.as_view(), name="staff"),
    path("payments/", views.PaymentsView.as_view(), name="payments"),
]
