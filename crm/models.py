import datetime

from django.conf import settings
from django.db import models
from django.db.models import Sum


class Client(models.Model):
    class Source(models.TextChoices):
        SITE = "site", "Сайт"
        PHONE = "phone", "Звонок"
        WALK_IN = "walk_in", "Пришёл сам"
        INSTAGRAM = "instagram", "Instagram"

    name = models.CharField("имя", max_length=100)
    phone = models.CharField("телефон", max_length=20, unique=True)
    email = models.EmailField("email", blank=True)
    source = models.CharField("источник", max_length=20, choices=Source.choices, default=Source.PHONE)
    note = models.TextField("заметка", blank=True)
    created_at = models.DateTimeField("создан", auto_now_add=True)

    class Meta:
        verbose_name = "клиент"
        verbose_name_plural = "клиенты"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Car(models.Model):
    client = models.ForeignKey(Client, related_name="cars", on_delete=models.CASCADE, verbose_name="клиент")
    brand = models.CharField("марка", max_length=50)
    model = models.CharField("модель", max_length=50)
    plate = models.CharField("госномер", max_length=15, blank=True)
    color = models.CharField("цвет", max_length=30, blank=True)
    year = models.PositiveSmallIntegerField("год", null=True, blank=True)

    class Meta:
        verbose_name = "автомобиль"
        verbose_name_plural = "автомобили"

    def __str__(self):
        name = f"{self.brand} {self.model}"
        return f"{name} · {self.plate}" if self.plate else name


class Service(models.Model):
    title = models.CharField("название", max_length=100)
    description = models.CharField("описание", max_length=255)
    price = models.PositiveIntegerField("цена")
    duration_minutes = models.PositiveIntegerField("длительность, мин", default=60)
    is_active = models.BooleanField("активна", default=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "услуга"
        verbose_name_plural = "услуги"
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    @property
    def duration_label(self):
        hours, minutes = divmod(self.duration_minutes, 60)
        if hours and minutes:
            return f"{hours} ч {minutes} мин"
        return f"{hours} ч" if hours else f"{minutes} мин"


class OrderQuerySet(models.QuerySet):
    def active(self):
        return self.exclude(status=Order.Status.CANCELLED)


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новый"
        CONFIRMED = "confirmed", "Подтверждён"
        IN_PROGRESS = "in_progress", "В работе"
        READY = "ready", "Готов"
        DONE = "done", "Выдан"
        CANCELLED = "cancelled", "Отменён"

    STATUS_COLORS = {
        Status.NEW: "#81D8D0",
        Status.CONFIRMED: "#5B8DEF",
        Status.IN_PROGRESS: "#F5A623",
        Status.READY: "#3DDC84",
        Status.DONE: "#6E737B",
        Status.CANCELLED: "#E5484D",
    }

    class Source(models.TextChoices):
        CRM = "crm", "CRM"
        SITE = "site", "Сайт"

    client = models.ForeignKey(Client, related_name="orders", on_delete=models.PROTECT, verbose_name="клиент")
    car = models.ForeignKey(Car, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="автомобиль")
    services = models.ManyToManyField(Service, through="OrderItem", related_name="orders", verbose_name="услуги")
    master = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="orders",
        verbose_name="мастер",
    )
    start = models.DateTimeField("начало")
    end = models.DateTimeField("окончание")
    status = models.CharField("статус", max_length=15, choices=Status.choices, default=Status.NEW)
    source = models.CharField("источник", max_length=20, choices=Source.choices, default=Source.CRM)
    comment = models.TextField("комментарий", blank=True)
    created_at = models.DateTimeField("создан", auto_now_add=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        verbose_name = "заказ"
        verbose_name_plural = "заказы"
        ordering = ["-start"]

    def __str__(self):
        return f"Заказ №{self.pk} — {self.client.name}" if self.pk else "Новый заказ"

    @property
    def status_color(self):
        return self.STATUS_COLORS.get(self.status, "#6E737B")

    @property
    def total(self):
        return self.items.aggregate(s=Sum("price"))["s"] or 0

    @property
    def paid(self):
        return self.payments.aggregate(s=Sum("amount"))["s"] or 0

    @property
    def balance(self):
        return max(self.total - self.paid, 0)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE, verbose_name="заказ")
    service = models.ForeignKey(Service, on_delete=models.PROTECT, verbose_name="услуга")
    price = models.PositiveIntegerField("цена", blank=True)

    class Meta:
        verbose_name = "позиция заказа"
        verbose_name_plural = "позиции заказа"

    def __str__(self):
        return f"{self.service} — {self.price}"

    def save(self, *args, **kwargs):
        if self.price is None:
            self.price = self.service.price
        super().save(*args, **kwargs)


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Наличные"
        CARD = "card", "Карта"
        TRANSFER = "transfer", "Перевод"

    order = models.ForeignKey(Order, related_name="payments", on_delete=models.CASCADE, verbose_name="заказ")
    amount = models.PositiveIntegerField("сумма")
    method = models.CharField("способ", max_length=10, choices=Method.choices, default=Method.CASH)
    created_at = models.DateTimeField("дата", auto_now_add=True)

    class Meta:
        verbose_name = "оплата"
        verbose_name_plural = "оплаты"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.amount} ({self.get_method_display()})"


class StatusLog(models.Model):
    order = models.ForeignKey(Order, related_name="logs", on_delete=models.CASCADE, verbose_name="заказ")
    old_status = models.CharField("было", max_length=15, choices=Order.Status.choices)
    new_status = models.CharField("стало", max_length=15, choices=Order.Status.choices)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, verbose_name="кто")
    created_at = models.DateTimeField("когда", auto_now_add=True)

    class Meta:
        verbose_name = "смена статуса"
        verbose_name_plural = "история статусов"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.get_old_status_display()} → {self.get_new_status_display()}"


class StudioSettings(models.Model):
    open_time = models.TimeField("открытие", default=datetime.time(10, 0))
    close_time = models.TimeField("закрытие", default=datetime.time(20, 0))
    address = models.CharField("адрес", max_length=255, blank=True)
    phone = models.CharField("телефон", max_length=30, blank=True)
    telegram_chat_id = models.CharField("Telegram chat id", max_length=50, blank=True)

    class Meta:
        verbose_name = "настройки студии"
        verbose_name_plural = "настройки студии"

    def __str__(self):
        return "Настройки студии"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
