"""attack_date: год (IntegerField) → дата и время (DateTimeField).

Postgres не приводит integer к timestamptz напрямую, поэтому через временное поле:
год N превращается в 1 января N, 00:00 по TIME_ZONE (Asia/Bishkek).
Откат возвращает год (по тому же часовому поясу).
"""
import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import migrations, models

import CTI_APP.models

MODELS = ('blacklistip', 'blacklisturl')


def year_to_datetime(apps, schema_editor):
    tz = ZoneInfo(settings.TIME_ZONE)
    for model_name in MODELS:
        Model = apps.get_model('CTI_APP', model_name)
        rows = list(Model.objects.only('id', 'attack_date'))
        for row in rows:
            row.attack_date_new = datetime.datetime(row.attack_date, 1, 1, tzinfo=tz)
        Model.objects.bulk_update(rows, ['attack_date_new'], batch_size=1000)


def datetime_to_year(apps, schema_editor):
    tz = ZoneInfo(settings.TIME_ZONE)
    for model_name in MODELS:
        Model = apps.get_model('CTI_APP', model_name)
        rows = list(Model.objects.only('id', 'attack_date_new'))
        for row in rows:
            row.attack_date = row.attack_date_new.astimezone(tz).year
        Model.objects.bulk_update(rows, ['attack_date'], batch_size=1000)


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0004_created_date_editable'),
    ]

    operations = [
        # 1. Временное поле для даты и времени
        *[
            migrations.AddField(
                model_name=model_name,
                name='attack_date_new',
                field=models.DateTimeField(null=True),
            )
            for model_name in MODELS
        ],
        # 2. Старое поле — nullable, чтобы откат мог заново добавить его на непустую таблицу
        *[
            migrations.AlterField(
                model_name=model_name,
                name='attack_date',
                field=models.IntegerField(null=True),
            )
            for model_name in MODELS
        ],
        # 3. Перенос данных: год → 1 января этого года, 00:00
        migrations.RunPython(year_to_datetime, datetime_to_year),
        # 4. Удаляем год и переименовываем новое поле
        *[
            migrations.RemoveField(model_name=model_name, name='attack_date')
            for model_name in MODELS
        ],
        *[
            migrations.RenameField(model_name=model_name, old_name='attack_date_new', new_name='attack_date')
            for model_name in MODELS
        ],
        # 5. Итоговое определение поля
        migrations.AlterField(
            model_name='blacklistip',
            name='attack_date',
            field=models.DateTimeField(
                help_text='Дата и время, когда была обнаружена атака',
                validators=[CTI_APP.models.validate_attack_datetime],
                verbose_name='Дата и время появления атаки',
            ),
        ),
        migrations.AlterField(
            model_name='blacklisturl',
            name='attack_date',
            field=models.DateTimeField(
                help_text='Дата и время, когда было обнаружено вредоносное ПО',
                validators=[CTI_APP.models.validate_attack_datetime],
                verbose_name='Дата и время появления URL',
            ),
        ),
    ]
