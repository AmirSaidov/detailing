import requests
from django.conf import settings

from accounts.models import User


def send(method, **data):
    if not settings.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN не задан, сообщение не отправлено")
        return
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    try:
        response = requests.post(url, json=data, timeout=10)
        if not response.ok:
            print("Telegram отклонил сообщение:", response.text)
    except requests.RequestException as error:
        print("Не удалось отправить в Telegram:", error)


def master_name(master):
    return master.get_full_name() or master.username


def order_text(order):
    services = ", ".join(s.title for s in order.services.all())
    return (
        f"🆕 Новый заказ №{order.pk}\n"
        f"Клиент: {order.client.name}, {order.client.phone}\n"
        f"Авто: {order.car or 'не указано'}\n"
        f"Дата: {order.start:%d.%m.%Y %H:%M}\n"
        f"Услуги: {services}"
    )


def take_keyboard(order_id):
    return {"inline_keyboard": [[{"text": "✅ Взяться", "callback_data": f"take:{order_id}"}]]}


def notify_masters_new_order(order):
    text = order_text(order)
    keyboard = take_keyboard(order.pk)

    masters = User.objects.filter(role=User.Role.MASTER, is_active=True, telegram_id__isnull=False)
    for master in masters:
        send("sendMessage", chat_id=master.telegram_id, text=text, reply_markup=keyboard)


def notify_client_master_took(order):
    if not order.client.telegram_id:
        return
    text = f"👨‍🔧 Мастер {master_name(order.master)} взялся за ваш заказ №{order.pk}"
    send("sendMessage", chat_id=order.client.telegram_id, text=text)


STATUS_MESSAGES = {
    "new": "🕐 Ваш заказ №{pk} принят, ищем мастера.",
    "confirmed": "✅ Ваш заказ №{pk} подтверждён.",
    "in_progress": "🔧 Ваш автомобиль принят в работу (заказ №{pk}).",
    "ready": "🚗 Ваша машина готова к выезду! Можно забирать (заказ №{pk}).",
    "done": "🎉 Заказ №{pk} выдан. Спасибо, что выбрали нас!",
    "cancelled": "❌ Заказ №{pk} отменён. Если это ошибка - свяжитесь с нами.",
}


def notify_client_status(order):
    text = STATUS_MESSAGES.get(order.status)
    if not text or not order.client.telegram_id:
        return
    send("sendMessage", chat_id=order.client.telegram_id, text=text.format(pk=order.pk))
