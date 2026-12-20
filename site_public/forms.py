import datetime

from django import forms
from django.utils import timezone

from crm.models import Service
from crm.services import normalize_phone

BOOKING_DAYS = 7


class BookingForm(forms.Form):
    service = forms.ModelChoiceField(Service.objects.filter(is_active=True), label="Услуга", empty_label=None)
    date = forms.DateField(label="Дата")
    time = forms.TimeField(label="Время", input_formats=["%H:%M"])
    name = forms.CharField(label="Имя", max_length=100)
    phone = forms.CharField(label="Телефон", max_length=20)
    car = forms.CharField(label="Автомобиль", max_length=100, required=False)

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if sum(c.isdigit() for c in phone) < 9:
            raise forms.ValidationError("Введите телефон полностью.")
        return phone

    def clean_date(self):
        day = self.cleaned_data["date"]
        today = timezone.localdate()
        if not today <= day < today + datetime.timedelta(days=BOOKING_DAYS):
            raise forms.ValidationError("Запись доступна на ближайшие 7 дней.")
        return day

    def clean(self):
        data = super().clean()
        if data.get("date") and data.get("time"):
            data["start"] = timezone.make_aware(datetime.datetime.combine(data["date"], data["time"]))
        return data
