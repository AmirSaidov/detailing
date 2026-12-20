import datetime

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from crm.models import Car, Client, Order, Service, StudioSettings
from crm.services import create_order, day_slots
from crm.telegram import notify_new_site_order

from .forms import BOOKING_DAYS, BookingForm

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def booking_days():
    today = timezone.localdate()
    days = []
    for i in range(BOOKING_DAYS):
        day = today + datetime.timedelta(days=i)
        label = "Сегодня" if i == 0 else "Завтра" if i == 1 else WEEKDAYS[day.weekday()]
        days.append({"value": day.isoformat(), "label": label, "num": day.strftime("%d.%m")})
    return days


class IndexView(View):
    template_name = "site/index.html"

    def get(self, request):
        return self.render(request, BookingForm())

    def post(self, request):
        form = BookingForm(request.POST)
        if form.is_valid():
            order = self.book(form)
            if order:
                request.session["booked"] = order.pk
                return redirect(reverse("site_public:index") + "#booking")
        return self.render(request, form)

    def book(self, form):
        data = form.cleaned_data
        service = data["service"]
        duration = datetime.timedelta(minutes=service.duration_minutes)
        free = [s["start"] for s in day_slots(data["date"], duration) if s["free"]]
        if data["start"] not in free:
            form.add_error("time", "Это время уже занято, выберите другое.")
            return None
        with transaction.atomic():
            client = Client.objects.filter(phone=data["phone"]).first()
            if not client:
                client = Client.objects.create(name=data["name"].strip(), phone=data["phone"], source=Client.Source.SITE)
            car = self.find_car(client, data["car"])
            order = create_order(
                client=client,
                services=[service],
                start=data["start"],
                car=car,
                source=Order.Source.SITE,
            )
        notify_new_site_order(order)
        return order

    def find_car(self, client, text):
        parts = text.split(maxsplit=1)
        if not parts:
            return None
        brand = parts[0]
        model = parts[1] if len(parts) > 1 else ""
        car = client.cars.filter(brand__iexact=brand, model__iexact=model).first()
        return car or Car.objects.create(client=client, brand=brand, model=model)

    def render(self, request, form):
        booked = None
        booked_pk = request.session.pop("booked", None)
        if booked_pk:
            booked = Order.objects.filter(pk=booked_pk).select_related("client").prefetch_related("items__service").first()
        return render(request, self.template_name, {
            "form": form,
            "services": Service.objects.filter(is_active=True),
            "studio": StudioSettings.load(),
            "days": booking_days(),
            "booked": booked,
            "selected_service": str(form["service"].value() or ""),
            "selected_date": str(form["date"].value() or ""),
            "selected_time": str(form["time"].value() or ""),
        })


class SlotsView(View):
    def get(self, request):
        service = Service.objects.filter(is_active=True, pk=request.GET.get("service") or 0).first()
        try:
            day = datetime.date.fromisoformat(request.GET.get("date", ""))
        except ValueError:
            day = None
        today = timezone.localdate()
        if not service or not day or not today <= day < today + datetime.timedelta(days=BOOKING_DAYS):
            return JsonResponse({"slots": []})
        duration = datetime.timedelta(minutes=service.duration_minutes)
        slots = [
            {"time": timezone.localtime(s["start"]).strftime("%H:%M"), "free": s["free"]}
            for s in day_slots(day, duration)
        ]
        return JsonResponse({"slots": slots})
