import datetime
import random
from contextlib import contextmanager

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from faker import Faker

from crm import services as order_services
from crm.models import Box, Car, Client, Order, OrderItem, Payment, Service, StatusLog, StudioSettings

User = get_user_model()

SERVICES = [
    ("Мойка премиум", "Двухфазная ручная мойка, чистка дисков и сушка", 1500, 60),
    ("Химчистка салона", "Глубокая чистка сидений, потолка, ковров и пластика", 9000, 240),
    ("Полировка кузова", "Восстановительная полировка, удаление царапин и голограмм", 15000, 300),
    ("Керамическое покрытие", "Защитная керамика в два слоя с подготовкой кузова", 35000, 480),
    ("Бронеплёнка: зоны риска", "Капот, бампер, фары и зеркала полиуретановой плёнкой", 28000, 360),
    ("Озонирование салона", "Удаление запахов и бактерий озоном", 2500, 60),
    ("Полировка фар", "Восстановление прозрачности и защитный лак", 2000, 60),
    ("Антидождь", "Гидрофобное покрытие лобового и боковых стёкол", 1500, 30),
]

SERVICE_WEIGHTS = [30, 14, 10, 5, 4, 10, 9, 12]

CARS = {
    "Toyota": ["Camry", "Land Cruiser 200", "Land Cruiser Prado", "RAV4", "Corolla"],
    "Lexus": ["RX 350", "LX 570", "ES 250", "GX 460"],
    "Mercedes-Benz": ["E-Class", "S-Class", "GLE", "G-Class"],
    "BMW": ["X5", "X7", "5 Series", "3 Series"],
    "Hyundai": ["Sonata", "Tucson", "Santa Fe"],
    "Kia": ["K5", "Sportage", "Sorento"],
    "Honda": ["Fit", "CR-V", "Accord"],
    "Porsche": ["Cayenne", "Macan"],
    "Volkswagen": ["Passat", "Touareg"],
    "Chevrolet": ["Malibu", "Tahoe"],
}

CAR_COLORS = ["Чёрный", "Белый", "Серый", "Серебристый", "Синий", "Красный", "Белый перламутр", "Графит"]
PHONE_PREFIXES = ["550", "555", "559", "700", "705", "707", "770", "777", "779", "500", "505", "220"]
PLATE_LETTERS = "ABEKMHOPCTYX"
MASTER_COLORS = ["#B794F6", "#F6C177", "#7AA2F7"]

CLIENT_SOURCES = [
    (Client.Source.INSTAGRAM, 35),
    (Client.Source.PHONE, 25),
    (Client.Source.SITE, 25),
    (Client.Source.WALK_IN, 15),
]

FLOW = [
    Order.Status.NEW,
    Order.Status.CONFIRMED,
    Order.Status.IN_PROGRESS,
    Order.Status.READY,
    Order.Status.DONE,
]

SLOT = datetime.timedelta(minutes=30)


@contextmanager
def manual_timestamps(*models):
    fields = [m._meta.get_field("created_at") for m in models]
    for f in fields:
        f.auto_now_add = False
    try:
        yield
    finally:
        for f in fields:
            f.auto_now_add = True


class Command(BaseCommand):
    help = "Заполняет базу демо-данными: боксы, сотрудники, услуги, клиенты, заказы и оплаты"

    def add_arguments(self, parser):
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--clients", type=int, default=20)
        parser.add_argument("--days-back", type=int, default=30)
        parser.add_argument("--days-ahead", type=int, default=7)

    def handle(self, *args, **opts):
        self.rng = random.Random(opts["seed"])
        self.fake = Faker("ru_RU")
        self.fake.seed_instance(opts["seed"])
        self.now = timezone.localtime()

        with transaction.atomic(), manual_timestamps(Client, Order, Payment, StatusLog):
            self.reset()
            self.studio = self.create_studio()
            self.boxes = self.create_boxes()
            self.admin, self.masters = self.create_staff()
            self.services = self.create_services()
            self.clients = self.create_clients(opts["clients"])
            orders = self.create_orders(opts["days_back"], opts["days_ahead"])
            self.fix_client_dates()

        payments = Payment.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: боксов {len(self.boxes)}, мастеров {len(self.masters)}, услуг {len(self.services)}, "
                f"клиентов {len(self.clients)}, авто {Car.objects.count()}, заказов {orders}, оплат {payments}"
            )
        )
        self.stdout.write("Вход: admin / admin12345 (администратор), master / master12345 (мастер)")

    def reset(self):
        Payment.objects.all().delete()
        StatusLog.objects.all().delete()
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        Car.objects.all().delete()
        Client.objects.all().delete()
        Service.objects.all().delete()
        Box.objects.all().delete()

    def create_studio(self):
        studio = StudioSettings.load()
        studio.open_time = datetime.time(10, 0)
        studio.close_time = datetime.time(20, 0)
        studio.address = "Бишкек, ул. Токтогула, 125"
        studio.phone = "+996 555 010 203"
        studio.save()
        return studio

    def create_boxes(self):
        return [Box.objects.create(name=name) for name in ("Бокс 1", "Бокс 2")]

    def create_staff(self):
        admin = self.upsert_user(
            "admin",
            "admin12345",
            role=User.Role.ADMIN,
            first_name="Азамат",
            last_name="Садыков",
            is_staff=True,
            is_superuser=True,
            phone="+996 555 100 100",
        )
        masters = []
        for i, color in enumerate(MASTER_COLORS):
            username = "master" if i == 0 else f"master{i + 1}"
            masters.append(
                self.upsert_user(
                    username,
                    "master12345",
                    role=User.Role.MASTER,
                    first_name=self.fake.first_name_male(),
                    last_name=self.fake.last_name_male(),
                    is_staff=False,
                    is_superuser=False,
                    phone=self.make_phone(set()),
                    color=color,
                )
            )
        return admin, masters

    def upsert_user(self, username, password, **fields):
        user, _ = User.objects.get_or_create(username=username)
        for key, value in fields.items():
            setattr(user, key, value)
        user.is_active = True
        user.set_password(password)
        user.save()
        return user

    def create_services(self):
        return [
            Service.objects.create(title=t, description=d, price=p, duration_minutes=m, order=i)
            for i, (t, d, p, m) in enumerate(SERVICES, start=1)
        ]

    def make_phone(self, used):
        while True:
            digits = f"{self.rng.randint(0, 999999):06d}"
            phone = f"+996 {self.rng.choice(PHONE_PREFIXES)} {digits[:3]} {digits[3:]}"
            if phone not in used:
                used.add(phone)
                return phone

    def make_plate(self, used):
        while True:
            region = self.rng.choice(["01", "01", "01", "02", "03", "08"])
            letters = "".join(self.rng.choices(PLATE_LETTERS, k=3))
            plate = f"{region} {self.rng.randint(1, 999):03d} {letters}"
            if plate not in used:
                used.add(plate)
                return plate

    def create_clients(self, count):
        phones, plates = set(), set()
        sources = [s for s, _ in CLIENT_SOURCES]
        weights = [w for _, w in CLIENT_SOURCES]
        clients = []
        for _ in range(count):
            male = self.rng.random() < 0.75
            first = self.fake.first_name_male() if male else self.fake.first_name_female()
            last = self.fake.last_name_male() if male else self.fake.last_name_female()
            created = self.now - datetime.timedelta(
                days=self.rng.randint(1, 45), hours=self.rng.randint(0, 9), minutes=self.rng.randint(0, 59)
            )
            client = Client.objects.create(
                name=f"{first} {last}",
                phone=self.make_phone(phones),
                email=self.fake.free_email() if self.rng.random() < 0.4 else "",
                source=self.rng.choices(sources, weights)[0],
                note=self.rng.choice(["", "", "", "Постоянный клиент", "Просит звонить заранее", "Любит керамику"]),
                created_at=created,
            )
            for _ in range(2 if self.rng.random() < 0.2 else 1):
                brand = self.rng.choice(list(CARS))
                Car.objects.create(
                    client=client,
                    brand=brand,
                    model=self.rng.choice(CARS[brand]),
                    plate=self.make_plate(plates),
                    color=self.rng.choice(CAR_COLORS),
                    year=self.rng.randint(2012, 2025),
                )
            clients.append(client)
        self.client_weights = [self.rng.paretovariate(1.5) for _ in clients]
        return clients

    def pick_services(self):
        count = self.rng.choices([1, 2, 3], [55, 33, 12])[0]
        picked = []
        while len(picked) < count:
            service = self.rng.choices(self.services, SERVICE_WEIGHTS)[0]
            if service not in picked:
                picked.append(service)
        return picked

    def find_slot(self, day, duration, busy, need_master):
        tz = timezone.get_current_timezone()
        open_at = timezone.make_aware(datetime.datetime.combine(day, self.studio.open_time), tz)
        close_at = timezone.make_aware(datetime.datetime.combine(day, self.studio.close_time), tz)
        starts = []
        t = open_at
        while t + duration <= close_at:
            starts.append(t)
            t += SLOT
        self.rng.shuffle(starts)
        boxes = self.boxes[:]
        masters = self.masters[:]
        for start in starts:
            end = start + duration
            self.rng.shuffle(boxes)
            box = next((b for b in boxes if self.free(busy, b, start, end)), None)
            if not box:
                continue
            if not need_master:
                return start, box, None
            self.rng.shuffle(masters)
            master = next((m for m in masters if self.free(busy, m, start, end)), None)
            if master:
                return start, box, master
        return None

    @staticmethod
    def free(busy, resource, start, end):
        return all(not (s < end and e > start) for s, e in busy.get(resource, []))

    def pick_status(self, start, end, today):
        r = self.rng.random()
        if end <= self.now and start.date() < today:
            return Order.Status.CANCELLED if r < 0.1 else Order.Status.DONE
        if end <= self.now:
            return Order.Status.READY if r < 0.6 else Order.Status.DONE
        if start <= self.now:
            return Order.Status.IN_PROGRESS
        if start.date() == today:
            return Order.Status.CONFIRMED if r < 0.8 else Order.Status.NEW
        if r < 0.08:
            return Order.Status.CANCELLED
        days = (start.date() - today).days
        return Order.Status.CONFIRMED if r < (0.7 if days <= 3 else 0.45) else Order.Status.NEW

    def create_orders(self, days_back, days_ahead):
        today = self.now.date()
        created = 0
        for offset in range(-days_back, days_ahead + 1):
            day = today + datetime.timedelta(days=offset)
            busy = {}
            weekend = day.weekday() >= 5
            per_day = self.rng.choices([1, 2, 3], [30, 50, 20] if weekend else [50, 40, 10])[0]
            for _ in range(per_day):
                picked = self.pick_services()
                duration = order_services.compute_end(self.now, picked) - self.now
                need_master = offset <= 0 or self.rng.random() < 0.7
                slot = self.find_slot(day, duration, busy, need_master)
                if not slot:
                    continue
                start, box, master = slot
                end = start + duration
                status = self.pick_status(start, end, today)
                if status == Order.Status.NEW and self.rng.random() < 0.5:
                    master = None
                if status != Order.Status.CANCELLED:
                    busy.setdefault(box, []).append((start, end))
                    if master:
                        busy.setdefault(master, []).append((start, end))
                self.make_order(start, picked, box, master, status)
                created += 1
        return created

    def make_order(self, start, picked, box, master, status):
        client = self.rng.choices(self.clients, self.client_weights)[0]
        cars = list(client.cars.all())
        source = Order.Source.SITE if self.rng.random() < 0.3 else Order.Source.CRM
        lead = datetime.timedelta(days=self.rng.randint(0, 6), hours=self.rng.randint(1, 20))
        created_at = min(start - lead, self.now - datetime.timedelta(minutes=5))
        order = order_services.create_order(
            client=client,
            services=picked,
            start=start,
            car=self.rng.choice(cars) if cars else None,
            box=box,
            master=master,
            status=status,
            source=source,
            comment=self.rng.choice(["", "", "", "Клиент подождёт в зоне отдыха", "Забрать до 19:00", "Есть скол на капоте"]),
            created_at=created_at,
        )
        self.make_logs(order, created_at)
        self.make_payments(order, created_at)

    def make_logs(self, order, created_at):
        if order.status == Order.Status.NEW:
            return
        if order.status == Order.Status.CANCELLED:
            chain = [Order.Status.NEW, Order.Status.CONFIRMED, Order.Status.CANCELLED]
            if self.rng.random() < 0.5:
                chain = [Order.Status.NEW, Order.Status.CANCELLED]
        else:
            chain = FLOW[: FLOW.index(order.status) + 1]
        moments = {
            Order.Status.CONFIRMED: created_at + datetime.timedelta(minutes=self.rng.randint(10, 240)),
            Order.Status.IN_PROGRESS: order.start + datetime.timedelta(minutes=self.rng.randint(0, 15)),
            Order.Status.READY: order.end - datetime.timedelta(minutes=self.rng.randint(0, 20)),
            Order.Status.DONE: order.end + datetime.timedelta(minutes=self.rng.randint(15, 180)),
            Order.Status.CANCELLED: min(order.start, self.now) - datetime.timedelta(hours=self.rng.randint(1, 20)),
        }
        user = order.master if order.master and self.rng.random() < 0.6 else self.admin
        logs = []
        for old, new in zip(chain, chain[1:]):
            when = min(max(moments[new], created_at + datetime.timedelta(minutes=1)), self.now)
            actor = self.admin if new in (Order.Status.CONFIRMED, Order.Status.CANCELLED, Order.Status.DONE) else user
            logs.append(StatusLog(order=order, old_status=old, new_status=new, user=actor, created_at=when))
        StatusLog.objects.bulk_create(logs)

    def make_payments(self, order, created_at):
        total = sum(item.price for item in order.items.all())
        method = self.rng.choices(list(Payment.Method), [40, 45, 15])[0]
        payments = []
        prepay_at = min(created_at + datetime.timedelta(hours=self.rng.randint(1, 12)), self.now)
        done_at = min(order.end + datetime.timedelta(minutes=self.rng.randint(15, 180)), self.now)
        if order.status == Order.Status.DONE:
            if total >= 9000 and self.rng.random() < 0.35:
                prepay = self.round_amount(total * self.rng.choice([0.3, 0.5]))
                payments.append((prepay, Payment.Method.TRANSFER, prepay_at))
                payments.append((total - prepay, method, done_at))
            else:
                payments.append((total, method, done_at))
        elif order.status in (Order.Status.READY, Order.Status.IN_PROGRESS, Order.Status.CONFIRMED):
            chance = {Order.Status.READY: 0.5, Order.Status.IN_PROGRESS: 0.35, Order.Status.CONFIRMED: 0.2}[order.status]
            if total >= 5000 and self.rng.random() < chance:
                payments.append((self.round_amount(total * 0.3), Payment.Method.TRANSFER, prepay_at))
        Payment.objects.bulk_create(
            Payment(order=order, amount=amount, method=m, created_at=when) for amount, m, when in payments if amount > 0
        )

    @staticmethod
    def round_amount(value):
        return int(round(value / 100.0)) * 100

    def fix_client_dates(self):
        for client in Client.objects.all():
            first = client.orders.order_by("created_at").values_list("created_at", flat=True).first()
            if first and first < client.created_at:
                client.created_at = first - datetime.timedelta(hours=self.rng.randint(1, 72))
                client.save(update_fields=["created_at"])
