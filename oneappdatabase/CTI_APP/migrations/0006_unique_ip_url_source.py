"""Уникальные ip_source / url_source.

Перед добавлением ограничения удаляются дубли: для каждого значения остаётся
самая новая запись (с наибольшим id), остальные удаляются.
Откат снимает ограничение; удалённые дубли не восстанавливаются.
"""
from django.db import migrations, models
from django.db.models import Max

UNIQUE_FIELDS = (
    ('BlackListIP', 'ip_source'),
    ('BlackListURL', 'url_source'),
)


def delete_duplicates(apps, schema_editor):
    for model_name, field in UNIQUE_FIELDS:
        model = apps.get_model('CTI_APP', model_name)
        keep_ids = model.objects.values(field).annotate(keep_id=Max('id')).values('keep_id')
        model.objects.exclude(id__in=keep_ids).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0005_attack_date_datetime'),
    ]

    operations = [
        migrations.RunPython(delete_duplicates, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='blacklistip',
            name='ip_source',
            field=models.GenericIPAddressField(unique=True, verbose_name='IP Источника'),
        ),
        migrations.AlterField(
            model_name='blacklisturl',
            name='url_source',
            field=models.TextField(unique=True, verbose_name='URL Источника'),
        ),
    ]
