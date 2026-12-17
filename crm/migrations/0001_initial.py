import datetime
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Box',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=30, verbose_name='название')),
            ],
            options={
                'verbose_name': 'бокс',
                'verbose_name_plural': 'боксы',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='имя')),
                ('phone', models.CharField(max_length=20, unique=True, verbose_name='телефон')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='email')),
                ('source', models.CharField(choices=[('site', 'Сайт'), ('phone', 'Звонок'), ('walk_in', 'Пришёл сам'), ('instagram', 'Instagram')], default='phone', max_length=20, verbose_name='источник')),
                ('note', models.TextField(blank=True, verbose_name='заметка')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='создан')),
            ],
            options={
                'verbose_name': 'клиент',
                'verbose_name_plural': 'клиенты',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Service',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=100, verbose_name='название')),
                ('description', models.CharField(max_length=255, verbose_name='описание')),
                ('price', models.PositiveIntegerField(verbose_name='цена')),
                ('duration_minutes', models.PositiveIntegerField(default=60, verbose_name='длительность, мин')),
                ('is_active', models.BooleanField(default=True, verbose_name='активна')),
                ('order', models.PositiveSmallIntegerField(default=0, verbose_name='порядок')),
            ],
            options={
                'verbose_name': 'услуга',
                'verbose_name_plural': 'услуги',
                'ordering': ['order', 'title'],
            },
        ),
        migrations.CreateModel(
            name='StudioSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('open_time', models.TimeField(default=datetime.time(10, 0), verbose_name='открытие')),
                ('close_time', models.TimeField(default=datetime.time(20, 0), verbose_name='закрытие')),
                ('address', models.CharField(blank=True, max_length=255, verbose_name='адрес')),
                ('phone', models.CharField(blank=True, max_length=30, verbose_name='телефон')),
                ('telegram_chat_id', models.CharField(blank=True, max_length=50, verbose_name='Telegram chat id')),
            ],
            options={
                'verbose_name': 'настройки студии',
                'verbose_name_plural': 'настройки студии',
            },
        ),
        migrations.CreateModel(
            name='Car',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('brand', models.CharField(max_length=50, verbose_name='марка')),
                ('model', models.CharField(max_length=50, verbose_name='модель')),
                ('plate', models.CharField(blank=True, max_length=15, verbose_name='госномер')),
                ('color', models.CharField(blank=True, max_length=30, verbose_name='цвет')),
                ('year', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='год')),
                ('client', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cars', to='crm.client', verbose_name='клиент')),
            ],
            options={
                'verbose_name': 'автомобиль',
                'verbose_name_plural': 'автомобили',
            },
        ),
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start', models.DateTimeField(verbose_name='начало')),
                ('end', models.DateTimeField(verbose_name='окончание')),
                ('status', models.CharField(choices=[('new', 'Новый'), ('confirmed', 'Подтверждён'), ('in_progress', 'В работе'), ('ready', 'Готов'), ('done', 'Выдан'), ('cancelled', 'Отменён')], default='new', max_length=15, verbose_name='статус')),
                ('source', models.CharField(choices=[('crm', 'CRM'), ('site', 'Сайт')], default='crm', max_length=20, verbose_name='источник')),
                ('comment', models.TextField(blank=True, verbose_name='комментарий')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='создан')),
                ('box', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='orders', to='crm.box', verbose_name='бокс')),
                ('car', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='crm.car', verbose_name='автомобиль')),
                ('client', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='crm.client', verbose_name='клиент')),
                ('master', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='orders', to=settings.AUTH_USER_MODEL, verbose_name='мастер')),
            ],
            options={
                'verbose_name': 'заказ',
                'verbose_name_plural': 'заказы',
                'ordering': ['-start'],
            },
        ),
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('amount', models.PositiveIntegerField(verbose_name='сумма')),
                ('method', models.CharField(choices=[('cash', 'Наличные'), ('card', 'Карта'), ('transfer', 'Перевод')], default='cash', max_length=10, verbose_name='способ')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='дата')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to='crm.order', verbose_name='заказ')),
            ],
            options={
                'verbose_name': 'оплата',
                'verbose_name_plural': 'оплаты',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='OrderItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('price', models.PositiveIntegerField(blank=True, verbose_name='цена')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='crm.order', verbose_name='заказ')),
                ('service', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='crm.service', verbose_name='услуга')),
            ],
            options={
                'verbose_name': 'позиция заказа',
                'verbose_name_plural': 'позиции заказа',
            },
        ),
        migrations.AddField(
            model_name='order',
            name='services',
            field=models.ManyToManyField(related_name='orders', through='crm.OrderItem', to='crm.service', verbose_name='услуги'),
        ),
        migrations.CreateModel(
            name='StatusLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_status', models.CharField(choices=[('new', 'Новый'), ('confirmed', 'Подтверждён'), ('in_progress', 'В работе'), ('ready', 'Готов'), ('done', 'Выдан'), ('cancelled', 'Отменён')], max_length=15, verbose_name='было')),
                ('new_status', models.CharField(choices=[('new', 'Новый'), ('confirmed', 'Подтверждён'), ('in_progress', 'В работе'), ('ready', 'Готов'), ('done', 'Выдан'), ('cancelled', 'Отменён')], max_length=15, verbose_name='стало')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='когда')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='logs', to='crm.order', verbose_name='заказ')),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name='кто')),
            ],
            options={
                'verbose_name': 'смена статуса',
                'verbose_name_plural': 'история статусов',
                'ordering': ['created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='order',
            index=models.Index(fields=['start', 'end'], name='crm_order_start_a28c62_idx'),
        ),
        migrations.AddIndex(
            model_name='order',
            index=models.Index(fields=['status'], name='crm_order_status_51dd80_idx'),
        ),
    ]
