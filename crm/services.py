import datetime

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Order, OrderItem, StatusLog


def compute_end(start, services):
    minutes = sum(s.duration_minutes for s in services)
    return start + datetime.timedelta(minutes=minutes or 60)


def find_conflicts(start, end, box=None, master=None, exclude=None):
    probe = Order(
        pk=getattr(exclude, "pk", exclude),
        start=start,
        end=end,
        box=box,
        master=master,
    )
    return probe.schedule_conflicts()


def is_slot_free(start, end, box=None, master=None, exclude=None):
    return not find_conflicts(start, end, box=box, master=master, exclude=exclude)


@transaction.atomic
def create_order(*, client, services, start, user=None, **fields):
    services = list(services)
    if not services:
        raise ValidationError({"services": "Выберите хотя бы одну услугу."})
    order = Order(client=client, start=start, end=compute_end(start, services), **fields)
    order.full_clean(exclude=["services"])
    order.save()
    OrderItem.objects.bulk_create(OrderItem(order=order, service=s, price=s.price) for s in services)
    return order


@transaction.atomic
def set_services(order, services):
    services = list(services)
    if not services:
        raise ValidationError({"services": "Выберите хотя бы одну услугу."})
    order.items.all().delete()
    OrderItem.objects.bulk_create(OrderItem(order=order, service=s, price=s.price) for s in services)
    return recalc_end(order)


@transaction.atomic
def recalc_end(order):
    services = [item.service for item in order.items.select_related("service")]
    order.end = compute_end(order.start, services)
    order.save(update_fields=["end"])
    return order


@transaction.atomic
def change_status(order, new_status, user=None):
    if new_status not in Order.Status.values:
        raise ValidationError(f"Неизвестный статус: {new_status}")
    order = Order.objects.select_for_update().get(pk=order.pk)
    old_status = order.status
    if old_status == new_status:
        return order, None
    order.status = new_status
    order.save(update_fields=["status"])
    log = StatusLog.objects.create(order=order, old_status=old_status, new_status=new_status, user=user)
    return order, log
