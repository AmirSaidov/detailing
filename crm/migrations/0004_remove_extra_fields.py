from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('crm', '0003_remove_telegram_chat_id'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='car',
            name='color',
        ),
        migrations.RemoveField(
            model_name='car',
            name='year',
        ),
        migrations.RemoveField(
            model_name='client',
            name='email',
        ),
    ]
