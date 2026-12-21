from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async

from accounts.models import User
from crm.models import Order
from crm.services import change_status

from .menus import (
    ADMIN_BUTTON,
    FREE_ORDERS_BUTTON,
    ORDERS_BUTTON,
    REFRESH_BUTTON,
    STATUS_BUTTON,
    client_menu,
    master_menu,
)
from .notify import STATUS_MESSAGES, notify_client_master_took, order_text, take_keyboard

router = Router()

KANBAN = [
    Order.Status.NEW,
    Order.Status.CONFIRMED,
    Order.Status.IN_PROGRESS,
    Order.Status.READY,
    Order.Status.DONE,
]


def get_master(tg_id):
    return User.objects.filter(telegram_id=tg_id, role=User.Role.MASTER, is_active=True).first()


def take_order(order_id, tg_id):
    master = get_master(tg_id)
    if not master:
        return "no_master", None

    updated = Order.objects.filter(pk=order_id, master__isnull=True).update(
        master=master, status=Order.Status.CONFIRMED
    )
    if not updated:
        return "taken", None

    order = Order.objects.select_related("client", "master").get(pk=order_id)
    notify_client_master_took(order)
    return "ok", order


def get_free_orders():
    orders = (
        Order.objects.filter(master__isnull=True, status=Order.Status.NEW)
        .select_related("client", "car")
        .prefetch_related("services")
        .order_by("start")[:10]
    )
    return [(o.pk, order_text(o)) for o in orders]


def card_text(order):
    services = ", ".join(s.title for s in order.services.all())
    return (
        f"📋 Заказ №{order.pk}\n"
        f"Клиент: {order.client.name}, {order.client.phone}\n"
        f"Авто: {order.car or 'не указано'}\n"
        f"Дата: {order.start:%d.%m.%Y %H:%M}\n"
        f"Услуги: {services}\n"
        f"Статус: {order.get_status_display()}"
    )


def kanban_keyboard(order):
    if order.status not in KANBAN:
        return None
    i = KANBAN.index(order.status)
    buttons = []
    if i > 0:
        prev_status = KANBAN[i - 1]
        buttons.append(InlineKeyboardButton(
            text=f"⬅️ {Order.Status(prev_status).label}", callback_data=f"mv:{order.pk}:{prev_status}"))
    if i < len(KANBAN) - 1:
        next_status = KANBAN[i + 1]
        buttons.append(InlineKeyboardButton(
            text=f"{Order.Status(next_status).label} ➡️", callback_data=f"mv:{order.pk}:{next_status}"))
    return InlineKeyboardMarkup(inline_keyboard=[buttons]) if buttons else None


def get_master_cards(tg_id):
    orders = (
        Order.objects.filter(master__telegram_id=tg_id)
        .exclude(status__in=[Order.Status.DONE, Order.Status.CANCELLED])
        .select_related("client", "car")
        .prefetch_related("services")
        .order_by("start")[:10]
    )
    return [(card_text(o), kanban_keyboard(o)) for o in orders]


def move_order(order_id, new_status, tg_id):
    master = get_master(tg_id)
    order = Order.objects.filter(pk=order_id, master=master).first() if master else None
    if not order:
        return None
    if new_status in KANBAN:
        change_status(order, new_status, user=master)
    order = Order.objects.select_related("client", "car").prefetch_related("services").get(pk=order_id)
    return card_text(order), kanban_keyboard(order)


def get_client_status(tg_id):
    orders = (
        Order.objects.filter(client__telegram_id=tg_id)
        .exclude(status__in=[Order.Status.DONE, Order.Status.CANCELLED])
        .select_related("car")
        .order_by("start")[:5]
    )
    lines = []
    for o in orders:
        text = STATUS_MESSAGES.get(o.status, "Статус: {status}").format(pk=o.pk, status=o.get_status_display())
        lines.append(f"{text}\n{o.start:%d.%m.%Y %H:%M} · {o.car or 'авто не указано'}")
    return lines


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    master = await sync_to_async(get_master)(message.from_user.id)
    if master:
        await message.answer("Привет, мастер! Новые заказы будут приходить сюда.", reply_markup=master_menu())
    else:
        await message.answer(
            "Привет! Здесь можно записаться на услугу и узнать, на каком этапе ваш заказ.\n"
            f"(Если вы мастер - ваш Telegram ID: {message.from_user.id})",
            reply_markup=client_menu(),
        )


async def show_free_orders(message: Message, tg_id):
    orders = await sync_to_async(get_free_orders)()
    if not orders:
        await message.answer("Свободных заказов нет")
    for order_id, text in orders:
        await message.answer(text, reply_markup=InlineKeyboardMarkup.model_validate(take_keyboard(order_id)))


async def show_my_orders(message: Message, tg_id):
    cards = await sync_to_async(get_master_cards)(tg_id)
    if not cards:
        await message.answer("У вас нет активных заказов")
    for text, keyboard in cards:
        await message.answer(text, reply_markup=keyboard)


@router.message(Command("free"))
@router.message(F.text == FREE_ORDERS_BUTTON)
async def cmd_free(message: Message):
    if not await sync_to_async(get_master)(message.from_user.id):
        await message.answer("Эта команда только для мастеров")
        return
    await show_free_orders(message, message.from_user.id)


@router.message(Command("orders"))
@router.message(F.text.in_({ORDERS_BUTTON, "📋 Мои заказы"}))
async def cmd_orders(message: Message):
    if not await sync_to_async(get_master)(message.from_user.id):
        await message.answer("Эта команда только для мастеров")
        return
    await show_my_orders(message, message.from_user.id)


@router.message(F.text == REFRESH_BUTTON)
async def cmd_refresh(message: Message):
    if not await sync_to_async(get_master)(message.from_user.id):
        await message.answer("Эта команда только для мастеров")
        return
    await message.answer("🔄 Обновляю...")
    await show_free_orders(message, message.from_user.id)
    await show_my_orders(message, message.from_user.id)


@router.callback_query(F.data.startswith("take:"))
async def on_take(callback: CallbackQuery):
    order_id = int(callback.data.split(":")[1])
    result, order = await sync_to_async(take_order)(order_id, callback.from_user.id)

    if result == "no_master":
        await callback.answer("Вы не привязаны как мастер", show_alert=True)
    elif result == "taken":
        await callback.message.edit_text("Этот заказ уже взял другой мастер")
        await callback.answer()
    else:
        await callback.message.edit_text(f"✅ Вы взяли заказ №{order.pk}. Он в разделе «{ORDERS_BUTTON}».")
        await callback.answer()


@router.callback_query(F.data.startswith("mv:"))
async def on_move(callback: CallbackQuery):
    _, order_id, new_status = callback.data.split(":")
    result = await sync_to_async(move_order)(int(order_id), new_status, callback.from_user.id)
    if not result:
        await callback.answer("Это не ваш заказ", show_alert=True)
        return
    text, keyboard = result
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer("Статус изменён, клиент уведомлён")


@router.message(F.text == STATUS_BUTTON)
async def cmd_status(message: Message, state: FSMContext):
    await state.clear()
    lines = await sync_to_async(get_client_status)(message.from_user.id)
    if lines:
        await message.answer("\n\n".join(lines))
    else:
        await message.answer("У вас нет активных заказов. Нажмите «Записаться», чтобы оформить новый.")


@router.message(F.text == ADMIN_BUTTON)
async def cmd_admin(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Эта функция скоро появится.")
