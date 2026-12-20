from .clients import CarCreateView, ClientCreateView, ClientDetailView, ClientListView, ClientUpdateView
from .dashboard import DashboardView, PaymentsView
from .directory import (
    ServiceCreateView,
    ServiceListView,
    ServiceMoveView,
    ServiceToggleView,
    ServiceUpdateView,
    StaffCreateView,
    StaffListView,
    StaffUpdateView,
    StudioSettingsView,
)
from .orders import (
    KanbanView,
    OrderCommentView,
    OrderCreateView,
    OrderDetailView,
    OrderListView,
    OrderPaymentView,
    OrderStatusView,
)
from .pages import HomeRedirectView
