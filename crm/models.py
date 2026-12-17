import datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone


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


class Box(models.Model):
    name = models.CharField("название", max_length=30)

    class Meta:
        verbose_name = "бокс"
        verbose_name_plural = "боксы"
        ordering = ["name"]

    def __str__(self):
        return self.name


class OrderQuerySet(models.QuerySet):
    def active(self):
        return self.exclude(status=Order.Status.CANCELLED)

    def overlapping(self, start, end):
        return self.active().filter(start__lt=end, end__gt=start)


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
    box = models.ForeignKey(Box, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders", verbose_name="бокс")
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
        indexes = [
            models.Index(fields=["start", "end"]),
            models.Index(fields=["status"]),
        ]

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

    @property
    def duration(self):
        return self.end - self.start

    def schedule_conflicts(self):
        if self.status == self.Status.CANCELLED or not self.start or not self.end:
            return {}
        qs = Order.objects.overlapping(self.start, self.end)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        conflicts = {}
        if self.box_id:
            clash = qs.filter(box_id=self.box_id).order_by("start").first()
            if clash:
                conflicts["box"] = clash
        if self.master_id:
            clash = qs.filter(master_id=self.master_id).order_by("start").first()
            if clash:
                conflicts["master"] = clash
        return conflicts

    def schedule_errors(self):
        errors = {}
        for field, clash in self.schedule_conflicts().items():
            start = timezone.localtime(clash.start).strftime("%d.%m %H:%M")
            end = timezone.localtime(clash.end).strftime("%H:%M")
            who = "Бокс" if field == "box" else "Мастер"
            errors[field] = f"{who} занят: заказ №{clash.pk} {start}–{end}."
        return errors

    def clean(self):
        super().clean()
        if self.start and self.end and self.end <= self.start:
            raise ValidationError({"end": "Окончание должно быть позже начала."})
        errors = self.schedule_errors()
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self._lock_resources()
            errors = self.schedule_errors()
            if errors:
                raise ValidationError(errors)
            super().save(*args, **kwargs)

    def _lock_resources(self):
        if self.box_id:
            list(Box.objects.select_for_update().filter(pk=self.box_id))
        if self.master_id:
            list(get_user_model().objects.select_for_update().filter(pk=self.master_id))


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
