from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Администратор"
        MASTER = "master", "Мастер"

    role = models.CharField("роль", max_length=10, choices=Role.choices, default=Role.MASTER)
    phone = models.CharField("телефон", max_length=20, blank=True)
    color = models.CharField("цвет в расписании", max_length=7, default="#81D8D0")

    class Meta(AbstractUser.Meta):
        verbose_name = "сотрудник"
        verbose_name_plural = "сотрудники"

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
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
