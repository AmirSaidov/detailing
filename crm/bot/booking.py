import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from asgiref.sync import sync_to_async
from django.utils import timezone

from .menus import ALL_BUTTONS, BOOK_BUTTON, client_menu
from crm.models import Car, Client, Order, Service
from crm.services import create_order, day_slots, normalize_phone

router = Router()

DAYS_AHEAD = 7


class Booking(StatesGroup):
    service = State()
    day = State()
    time = State()
    phone = State()
    brand = State()
    model = State()
    plate = State()


def get_services():
    return list(Service.objects.filter(is_active=True))


def get_service(service_id):
    return Service.objects.filter(pk=service_id, is_active=True).first()


def get_free_times(day, service_id):
    service = Service.objects.get(pk=service_id)
    duration = datetime.timedelta(minutes=service.duration_minutes)
    slots = day_slots(day, duration)
    return [timezone.localtime(s["start"]).strftime("%H:%M") for s in slots if s["free"]]


def get_client_phone(tg_id):
    client = Client.objects.filter(telegram_id=tg_id).first()
    return client.phone if client else None


def make_order(tg_id, tg_name, phone, service_id, day, time_str, brand, model, plate):
    phone = normalize_phone(phone)
    client = Client.objects.filter(telegram_id=tg_id).first()
    if not client:
        client = Client.objects.filter(phone=phone).first()
        if client and client.telegram_id is None:
            client.telegram_id = tg_id
            client.save(update_fields=["telegram_id"])
    if not client:
        client = Client.objects.create(
            name=tg_name, phone=phone, telegram_id=tg_id, source=Client.Source.TELEGRAM
        )

    car, _ = Car.objects.get_or_create(client=client, brand=brand, model=model, plate=plate)

    service = Service.objects.get(pk=service_id)
    hour, minute = map(int, time_str.split(":"))
    start = timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour, minute)))

    if time_str not in get_free_times(day, service_id):
        return None

    return create_order(
        client=client,
        services=[service],
        start=start,
        car=car,
        source=Order.Source.TELEGRAM,
    )


def phone_keyboard():
    button = KeyboardButton(text="📱 Отправить мой номер", request_contact=True)
    return ReplyKeyboardMarkup(keyboard=[[button]], resize_keyboard=True, one_time_keyboard=True)


def services_keyboard(services):
    rows = [
        [InlineKeyboardButton(text=f"{s.title} · {s.price} сом", callback_data=f"svc:{s.pk}")]
        for s in services
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def days_keyboard():
    today = timezone.localdate()
    rows = []
    for i in range(DAYS_AHEAD):
        day = today + datetime.timedelta(days=i)
        rows.append([InlineKeyboardButton(text=day.strftime("%d.%m (%a)"), callback_data=f"day:{day.isoformat()}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def times_keyboard(times):
    rows = []
    for i in range(0, len(times), 4):
        rows.append([
            InlineKeyboardButton(text=t, callback_data=f"time:{t}") for t in times[i:i + 4]
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(Command("book"))
@router.message(F.text == BOOK_BUTTON)
async def start_booking(message: Message, state: FSMContext):
    services = await sync_to_async(get_services)()
    if not services:
        await message.answer("Сейчас нет доступных услуг")
        return
    await state.clear()
    await state.set_state(Booking.service)
    await message.answer("Выберите услугу:", reply_markup=services_keyboard(services))


@router.callback_query(Booking.service, F.data.startswith("svc:"))
async def choose_service(callback: CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split(":")[1])
    service = await sync_to_async(get_service)(service_id)
    if not service:
        await callback.answer("Услуга недоступна", show_alert=True)
        return
    await state.update_data(service_id=service_id, service_title=service.title)
    await state.set_state(Booking.day)
    await callback.message.edit_text(f"Услуга: {service.title}\nВыберите дату:", reply_markup=days_keyboard())
    await callback.answer()


@router.callback_query(Booking.day, F.data.startswith("day:"))
async def choose_day(callback: CallbackQuery, state: FSMContext):
    day = datetime.date.fromisoformat(callback.data.split(":")[1])
    data = await state.get_data()
    times = await sync_to_async(get_free_times)(day, data["service_id"])
    if not times:
        await callback.answer("На этот день нет свободного времени", show_alert=True)
        return
    await state.update_data(day=day.isoformat())
    await state.set_state(Booking.time)
    await callback.message.edit_text(f"Дата: {day:%d.%m.%Y}\nВыберите время:", reply_markup=times_keyboard(times))
    await callback.answer()


@router.callback_query(Booking.time, F.data.startswith("time:"))
async def choose_time(callback: CallbackQuery, state: FSMContext):
    time_str = callback.data.split(":", 1)[1]
    await state.update_data(time=time_str)
    await callback.message.edit_text(f"Время: {time_str}")
    await callback.answer()

    phone = await sync_to_async(get_client_phone)(callback.from_user.id)
    if phone:
        await state.update_data(phone=phone)
        await ask_brand(callback.message, state)
    else:
        await state.set_state(Booking.phone)
        await callback.message.answer("Отправьте номер телефона кнопкой ниже", reply_markup=phone_keyboard())


@router.message(Booking.phone, F.contact)
async def got_contact(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await ask_brand(message, state)


@router.message(Booking.phone, F.text, ~F.text.in_(ALL_BUTTONS), ~F.text.startswith("/"))
async def got_phone_text(message: Message, state: FSMContext):
    await state.update_data(phone=message.text or "")
    await ask_brand(message, state)


async def ask_brand(message: Message, state: FSMContext):
    await state.set_state(Booking.brand)
    await message.answer("Марка автомобиля? (например: Toyota)")


@router.message(Booking.brand, F.text, ~F.text.in_(ALL_BUTTONS), ~F.text.startswith("/"))
async def got_brand(message: Message, state: FSMContext):
    brand = message.text.strip()
    if not brand or len(brand) > 50:
        await message.answer("Введите марку, не длиннее 50 символов")
        return
    await state.update_data(brand=brand)
    await state.set_state(Booking.model)
    await message.answer("Модель? (например: Camry)")


@router.message(Booking.model, F.text, ~F.text.in_(ALL_BUTTONS), ~F.text.startswith("/"))
async def got_model(message: Message, state: FSMContext):
    model = message.text.strip()
    if not model or len(model) > 50:
        await message.answer("Введите модель, не длиннее 50 символов")
        return
    await state.update_data(model=model)
    await state.set_state(Booking.plate)
    await message.answer("Госномер? (например: 01 123 ABC)")


@router.message(Booking.plate, F.text, ~F.text.in_(ALL_BUTTONS), ~F.text.startswith("/"))
async def got_plate(message: Message, state: FSMContext):
    plate = message.text.strip().upper()
    if not plate or len(plate) > 15:
        await message.answer("Введите госномер, не длиннее 15 символов")
        return
    await state.update_data(plate=plate)
    await finish_booking(message, state, message.from_user)


async def finish_booking(message: Message, state: FSMContext, user):
    data = await state.get_data()
    day = datetime.date.fromisoformat(data["day"])
    order = await sync_to_async(make_order)(
        user.id, user.full_name, data["phone"], data["service_id"], day, data["time"],
        data["brand"], data["model"], data["plate"],
    )
    await state.clear()

    if order is None:
        await message.answer("Это время только что заняли. Попробуйте ещё раз: /book", reply_markup=client_menu())
        return
    await message.answer(
        f"✅ Вы записаны!\n"
        f"Услуга: {data['service_title']}\n"
        f"Дата: {day:%d.%m.%Y} в {data['time']}\n"
        f"Авто: {data['brand']} {data['model']}, {data['plate']}\n"
        "Как только мастер возьмёт заказ, мы сообщим.",
        reply_markup=client_menu(),
    )
