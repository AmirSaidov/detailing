from django.urls import path

from . import views

app_name = "crm"

urlpatterns = [
    path("", views.HomeRedirectView.as_view(), name="home"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("orders/", views.OrdersView.as_view(), name="orders"),
    path("kanban/", views.KanbanView.as_view(), name="kanban"),
    path("schedule/", views.ScheduleView.as_view(), name="schedule"),
    path("clients/", views.ClientListView.as_view(), name="clients"),
    path("clients/new/", views.ClientCreateView.as_view(), name="client_create"),
    path("clients/<int:pk>/", views.ClientDetailView.as_view(), name="client_detail"),
    path("clients/<int:pk>/edit/", views.ClientUpdateView.as_view(), name="client_update"),
    path("clients/<int:pk>/cars/new/", views.CarCreateView.as_view(), name="car_create"),
    path("services/", views.ServicesView.as_view(), name="services"),
    path("staff/", views.StaffView.as_view(), name="staff"),
    path("payments/", views.PaymentsView.as_view(), name="payments"),
]
