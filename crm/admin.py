from django.contrib import admin

from .models import Car, Client, Order, OrderItem, Payment, Service, StatusLog, StudioSettings

admin.site.register([Client, Car, Service, Order, OrderItem, Payment, StatusLog, StudioSettings])
