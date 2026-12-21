import datetime
import re

from django.db import transaction
from django.utils import timezone

from .models import Order, OrderItem, StatusLog, StudioSettings


def normalize_phone(phone):
    phone = (phone or "").strip()
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10 and digits.startswith("0"):
        digits = "996" + digits[1:]
    if len(digits) == 9:
        digits = "996" + digits
    if len(digits) == 12 and digits.startswith("996"):
        return f"+996 {digits[3:6]} {digits[6:9]} {digits[9:]}"
    return phone


def compute_end(start, services):
    minutes = sum(s.duration_minutes for s in services)
    return start + datetime.timedelta(minutes=minutes or 60)


@transaction.atomic
def create_order(*, client, services, start, **fields):
    services = list(services)
    order = Order.objects.create(client=client, start=start, end=compute_end(start, services), **fields)
    for s in services:
        OrderItem.objects.create(order=order, service=s, price=s.price)

    if not order.master_id:
        from .bot.notify import notify_masters_new_order

        transaction.on_commit(lambda: notify_masters_new_order(order))
    return order


def change_status(order, new_status, user=None):
    old_status = order.status
    if new_status not in Order.Status.values or old_status == new_status:
        return None
    order.status = new_status
    order.save(update_fields=["status"])
    StatusLog.objects.create(order=order, old_status=old_status, new_status=new_status, user=user)

    already_sent = StatusLog.objects.filter(order=order, new_status=new_status).count() > 1
    if not already_sent:
        from .bot.notify import notify_client_status

        transaction.on_commit(lambda: notify_client_status(order))
    return order


def day_slots(day, duration):
    studio = StudioSettings.load()
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.datetime.combine(day, studio.open_time), tz)
    close_at = timezone.make_aware(datetime.datetime.combine(day, studio.close_time), tz)
    busy = list(Order.objects.active().filter(start__date=day).values_list("start", "end"))
    now = timezone.now()
    slots = []
    while start + duration <= close_at:
        end = start + duration
        free = start > now and all(not (s < end and e > start) for s, e in busy)
        slots.append({"start": start, "free": free})
        start += datetime.timedelta(minutes=30)
    return slots
