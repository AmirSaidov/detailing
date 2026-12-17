from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.utils.html import format_html

from . import services
from .models import Box, Car, Client, Order, OrderItem, Payment, Service, StatusLog, StudioSettings


class CarInline(admin.TabularInline):
    model = Car
    extra = 0


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "source", "orders_count", "created_at")
    list_filter = ("source",)
    search_fields = ("name", "phone", "email", "cars__plate")
    inlines = [CarInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_orders=Count("orders"))

    @admin.display(description="заказов", ordering="_orders")
    def orders_count(self, obj):
        return obj._orders


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ("brand", "model", "plate", "color", "year", "client")
    search_fields = ("brand", "model", "plate", "client__name", "client__phone")
    autocomplete_fields = ("client",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "duration_minutes", "is_active", "order")
    list_editable = ("price", "duration_minutes", "is_active", "order")
    search_fields = ("title",)


@admin.register(Box)
class BoxAdmin(admin.ModelAdmin):
    list_display = ("name",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    autocomplete_fields = ("service",)


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ("created_at",)


class StatusLogInline(admin.TabularInline):
    model = StatusLog
    extra = 0
    can_delete = False
    readonly_fields = ("old_status", "new_status", "user", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "client", "start", "master", "box", "status_badge", "source", "total_display")
    list_filter = ("status", "source", "master", "box")
    search_fields = ("client__name", "client__phone", "car__plate")
    date_hierarchy = "start"
    autocomplete_fields = ("client",)
    inlines = [OrderItemInline, PaymentInline, StatusLogInline]
    list_select_related = ("client", "master", "box")

    @admin.display(description="статус", ordering="status")
    def status_badge(self, obj):
        return format_html(
            '<span style="background:{};color:#0A0A0B;padding:2px 10px;border-radius:999px">{}</span>',
            obj.status_color,
            obj.get_status_display(),
        )

    @admin.display(description="сумма")
    def total_display(self, obj):
        return obj.total

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            new_status = obj.status
            obj.status = form.initial["status"]
            super().save_model(request, obj, form, change)
            services.change_status(obj, new_status, user=request.user)
            obj.refresh_from_db()
        else:
            super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        order = form.instance
        if order.items.exists():
            try:
                services.recalc_end(order)
            except ValidationError as exc:
                messages.warning(request, f"Окончание не пересчитано: {' '.join(exc.messages)}")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "amount", "method", "created_at")
    list_filter = ("method",)
    date_hierarchy = "created_at"
    list_select_related = ("order__client",)


@admin.register(StatusLog)
class StatusLogAdmin(admin.ModelAdmin):
    list_display = ("order", "old_status", "new_status", "user", "created_at")
    list_filter = ("new_status",)
    list_select_related = ("order__client", "user")


@admin.register(StudioSettings)
class StudioSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not StudioSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
