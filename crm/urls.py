from django.urls import path

from . import views

app_name = "crm"

urlpatterns = [
    path("", views.HomeRedirectView.as_view(), name="home"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("orders/", views.OrderListView.as_view(), name="orders"),
    path("orders/new/", views.OrderCreateView.as_view(), name="order_create"),
    path("orders/<int:pk>/", views.OrderDetailView.as_view(), name="order_detail"),
    path("orders/<int:pk>/status/", views.OrderStatusView.as_view(), name="order_status"),
    path("orders/<int:pk>/payments/", views.OrderPaymentView.as_view(), name="order_payment"),
    path("orders/<int:pk>/comment/", views.OrderCommentView.as_view(), name="order_comment"),
    path("kanban/", views.KanbanView.as_view(), name="kanban"),
    path("clients/", views.ClientListView.as_view(), name="clients"),
    path("clients/new/", views.ClientCreateView.as_view(), name="client_create"),
    path("clients/<int:pk>/", views.ClientDetailView.as_view(), name="client_detail"),
    path("clients/<int:pk>/edit/", views.ClientUpdateView.as_view(), name="client_update"),
    path("clients/<int:pk>/cars/new/", views.CarCreateView.as_view(), name="car_create"),
    path("services/", views.ServiceListView.as_view(), name="services"),
    path("services/new/", views.ServiceCreateView.as_view(), name="service_create"),
    path("services/<int:pk>/edit/", views.ServiceUpdateView.as_view(), name="service_update"),
    path("services/<int:pk>/toggle/", views.ServiceToggleView.as_view(), name="service_toggle"),
    path("services/<int:pk>/move/", views.ServiceMoveView.as_view(), name="service_move"),
    path("staff/", views.StaffListView.as_view(), name="staff"),
    path("staff/new/", views.StaffCreateView.as_view(), name="staff_create"),
    path("staff/<int:pk>/edit/", views.StaffUpdateView.as_view(), name="staff_update"),
    path("payments/", views.PaymentsView.as_view(), name="payments"),
    path("settings/", views.StudioSettingsView.as_view(), name="settings"),
]
