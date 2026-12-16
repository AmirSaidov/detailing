# GLOSSLAB CRM

CRM для детейлинг-студии: сайт с онлайн-записью для клиентов и панель для сотрудников (клиенты, заказы, расписание, оплаты). Django без DRF.

## Запуск

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Сайт: http://127.0.0.1:8000/
