import json
import logging
import urllib.request

from django.conf import settings
from django.utils import timezone

from .models import StudioSettings

logger = logging.getLogger("glosslab")


def send_message(text):
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = StudioSettings.load().telegram_chat_id
    if not token or not chat_id:
        logger.info("Telegram не настроен, сообщение:\n%s", text)
        return False
    data = json.dumps({"chat_id": chat_id, "text": text}).encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(request, timeout=5)
    except Exception as e:
        logger.warning("Не удалось отправить в Telegram: %s\n%s", e, text)
        return False
    return True


def order_lines(order):
    start = timezone.localtime(order.start)
    services = ", ".join(item.service.title for item in order.items.select_related("service"))
    lines = [
        f"Клиент: {order.client.name}, {order.client.phone}",
        f"Когда: {start:%d.%m.%Y %H:%M}",
        f"Услуги: {services}",
    ]
    if order.car:
        lines.append(f"Авто: {order.car}")
    return lines


def notify_new_site_order(order):
    text = "\n".join([f"Новая заявка с сайта №{order.pk}", *order_lines(order)])
    return send_message(text)


def notify_ready(order):
    text = "\n".join([f"Заказ №{order.pk} готов", *order_lines(order), f"К оплате: {order.balance} сом"])
    return send_message(text)
