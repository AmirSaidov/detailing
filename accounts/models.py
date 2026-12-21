from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Администратор"
        MASTER = "master", "Мастер"

    role = models.CharField("роль", max_length=10, choices=Role.choices, default=Role.MASTER)
    telegram_id = models.BigIntegerField("Telegram ID", null=True, blank=True, unique=True)

    class Meta(AbstractUser.Meta):
        verbose_name = "сотрудник"
        verbose_name_plural = "сотрудники"

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        self.is_staff = self.role == self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_admin(self) -> bool:
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def is_master(self) -> bool:
        return not self.is_admin and self.role == self.Role.MASTER

    @property
    def initials(self) -> str:
        parts = [self.first_name, self.last_name]
        letters = "".join(p[0] for p in parts if p)
        return (letters or self.username[:2]).upper()
