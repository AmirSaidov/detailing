import pytest
from django.urls import reverse

from accounts.models import User

ADMIN_ONLY = ["crm:dashboard", "crm:kanban", "crm:clients", "crm:services", "crm:staff", "crm:payments"]
STAFF = ["crm:orders", "crm:schedule"]


@pytest.fixture
def admin_user(db):
    return User.objects.create_user("admin", password="admin12345", role=User.Role.ADMIN)


@pytest.fixture
def master_user(db):
    return User.objects.create_user("master", password="master12345", role=User.Role.MASTER)


@pytest.mark.parametrize("username,password", [("admin", "admin12345"), ("master", "master12345")])
def test_login(client, admin_user, master_user, username, password):
    resp = client.post(reverse("accounts:login"), {"username": username, "password": password})
    assert resp.status_code == 302
    assert resp.url == reverse("crm:home")


def test_login_wrong_password(client, admin_user):
    resp = client.post(reverse("accounts:login"), {"username": "admin", "password": "nope"})
    assert resp.status_code == 200
    assert "Неверный логин или пароль" in resp.content.decode()


def test_home_redirect_by_role(client, admin_user, master_user):
    client.force_login(admin_user)
    assert client.get(reverse("crm:home")).url == reverse("crm:dashboard")
    client.force_login(master_user)
    assert client.get(reverse("crm:home")).url == reverse("crm:orders")


@pytest.mark.parametrize("name", ADMIN_ONLY + STAFF)
def test_anonymous_redirected_to_login(client, db, name):
    resp = client.get(reverse(name))
    assert resp.status_code == 302
    assert resp.url.startswith(reverse("accounts:login"))


@pytest.mark.parametrize("name", ADMIN_ONLY)
def test_master_gets_403_on_admin_pages(client, master_user, name):
    client.force_login(master_user)
    assert client.get(reverse(name)).status_code == 403


@pytest.mark.parametrize("name", STAFF)
def test_master_opens_own_pages(client, master_user, name):
    client.force_login(master_user)
    assert client.get(reverse(name)).status_code == 200


@pytest.mark.parametrize("name", ADMIN_ONLY + STAFF)
def test_admin_opens_everything(client, admin_user, name):
    client.force_login(admin_user)
    assert client.get(reverse(name)).status_code == 200


def test_master_menu_has_only_orders_and_schedule(client, master_user):
    client.force_login(master_user)
    resp = client.get(reverse("crm:orders"))
    titles = [item["title"] for item in resp.context["crm_menu"]]
    assert titles == ["Мои заказы", "Расписание"]


def test_admin_menu_full(client, admin_user):
    client.force_login(admin_user)
    resp = client.get(reverse("crm:dashboard"))
    titles = [item["title"] for item in resp.context["crm_menu"]]
    assert titles == ["Дашборд", "Заказы", "Канбан", "Расписание", "Клиенты", "Услуги", "Сотрудники", "Оплаты"]


def test_logout_post(client, admin_user):
    client.force_login(admin_user)
    resp = client.post(reverse("accounts:logout"))
    assert resp.status_code == 302
    assert client.get(reverse("crm:dashboard")).status_code == 302
