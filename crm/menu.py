from dataclasses import dataclass

ADMIN = "admin"
MASTER = "master"


@dataclass(frozen=True)
class MenuItem:
    url_name: str
    title: str
    icon: str
    roles: tuple[str, ...]
    master_title: str = ""


MENU = [
    MenuItem("crm:dashboard", "Дашборд", "dashboard", (ADMIN,)),
    MenuItem("crm:orders", "Заказы", "orders", (ADMIN, MASTER), master_title="Мои заказы"),
    MenuItem("crm:kanban", "Канбан", "kanban", (ADMIN,)),
    MenuItem("crm:schedule", "Расписание", "schedule", (ADMIN, MASTER)),
    MenuItem("crm:clients", "Клиенты", "clients", (ADMIN,)),
    MenuItem("crm:services", "Услуги", "services", (ADMIN,)),
    MenuItem("crm:staff", "Сотрудники", "staff", (ADMIN,)),
    MenuItem("crm:payments", "Оплаты", "payments", (ADMIN,)),
]


def menu_for(user):
    role = ADMIN if user.is_admin else MASTER
    return [
        {
            "url_name": item.url_name,
            "title": (item.master_title or item.title) if role == MASTER else item.title,
            "icon": item.icon,
        }
        for item in MENU
        if role in item.roles
    ]
