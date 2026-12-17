import datetime

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from crm import services
from crm.models import Box, Client, Order, Payment, Service, StatusLog


@pytest.fixture
def setup(db):
    return {
        "client": Client.objects.create(name="Иван", phone="+996 555 000 001"),
        "box1": Box.objects.create(name="Бокс 1"),
        "box2": Box.objects.create(name="Бокс 2"),
        "master": User.objects.create_user("m", password="x", role=User.Role.MASTER),
        "wash": Service.objects.create(title="Мойка", description="", price=1500, duration_minutes=60),
        "polish": Service.objects.create(title="Полировка", description="", price=15000, duration_minutes=180),
    }


def at(hour, minute=0):
    day = timezone.localdate() + datetime.timedelta(days=1)
    return timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour, minute)))


def test_end_is_start_plus_durations(setup):
    order = services.create_order(
        client=setup["client"], services=[setup["wash"], setup["polish"]], start=at(10), box=setup["box1"]
    )
    assert order.end == at(14)
    assert order.total == 16500


def test_overlap_in_same_box_rejected(setup):
    services.create_order(client=setup["client"], services=[setup["polish"]], start=at(10), box=setup["box1"])
    with pytest.raises(ValidationError) as exc:
        services.create_order(client=setup["client"], services=[setup["wash"]], start=at(12), box=setup["box1"])
    assert "box" in exc.value.message_dict
    assert Order.objects.count() == 1


def test_overlap_rejected_on_plain_save(setup):
    services.create_order(client=setup["client"], services=[setup["polish"]], start=at(10), box=setup["box1"])
    with pytest.raises(ValidationError):
        Order.objects.create(client=setup["client"], start=at(11), end=at(12), box=setup["box1"])


def test_other_box_and_adjacent_slots_allowed(setup):
    services.create_order(client=setup["client"], services=[setup["polish"]], start=at(10), box=setup["box1"])
    services.create_order(client=setup["client"], services=[setup["wash"]], start=at(11), box=setup["box2"])
    services.create_order(client=setup["client"], services=[setup["wash"]], start=at(13), box=setup["box1"])
    assert Order.objects.count() == 3


def test_overlap_for_master_rejected(setup):
    services.create_order(
        client=setup["client"], services=[setup["polish"]], start=at(10), box=setup["box1"], master=setup["master"]
    )
    with pytest.raises(ValidationError) as exc:
        services.create_order(
            client=setup["client"], services=[setup["wash"]], start=at(11), box=setup["box2"], master=setup["master"]
        )
    assert "master" in exc.value.message_dict


def test_cancelled_order_frees_slot(setup):
    first = services.create_order(client=setup["client"], services=[setup["polish"]], start=at(10), box=setup["box1"])
    services.change_status(first, Order.Status.CANCELLED)
    services.create_order(client=setup["client"], services=[setup["wash"]], start=at(11), box=setup["box1"])
    with pytest.raises(ValidationError):
        services.change_status(first, Order.Status.NEW)


def test_change_status_writes_log(setup):
    order = services.create_order(client=setup["client"], services=[setup["wash"]], start=at(10), box=setup["box1"])
    order, log = services.change_status(order, Order.Status.IN_PROGRESS, user=setup["master"])
    assert order.status == Order.Status.IN_PROGRESS
    assert (log.old_status, log.new_status, log.user) == ("new", "in_progress", setup["master"])
    _, same = services.change_status(order, Order.Status.IN_PROGRESS)
    assert same is None
    assert StatusLog.objects.count() == 1


def test_paid_and_balance(setup):
    order = services.create_order(client=setup["client"], services=[setup["polish"]], start=at(10))
    Payment.objects.create(order=order, amount=5000, method=Payment.Method.CARD)
    assert (order.total, order.paid, order.balance) == (15000, 5000, 10000)


def test_seed_demo(db):
    call_command("seed_demo", clients=15, days_back=10, days_ahead=3)
    assert Box.objects.count() == 2
    assert Service.objects.count() == 8
    assert User.objects.filter(role=User.Role.MASTER).count() == 3
    assert User.objects.get(username="admin").check_password("admin12345")
    assert User.objects.get(username="master").check_password("master12345")
    for order in Order.objects.active():
        assert not order.schedule_conflicts()
