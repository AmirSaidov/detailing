from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('crm', '0002_remove_order_box_and_more'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='studiosettings',
            name='telegram_chat_id',
        ),
    ]
