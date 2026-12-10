"""CtiLog.signature: CharField(100) → TextField (без ограничения длины).

Уникальность пары пересоздаётся по (cve, MD5(signature)): строка btree-индекса
PostgreSQL ограничена ~2,7 КБ, длинная сигнатура в обычный индекс не поместилась бы.
Данные не меняются. Откат вернёт CharField(100) и упадёт, если есть сигнатуры длиннее 100 символов.
"""

import django.db.models.functions.text
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0008_cve_format'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='ctilog',
            name='ctilog_unique_cve_signature',
        ),
        migrations.AlterField(
            model_name='ctilog',
            name='signature',
            field=models.TextField(blank=True, null=True, verbose_name='Сигнатура'),
        ),
        migrations.AddConstraint(
            model_name='ctilog',
            constraint=models.UniqueConstraint(models.F('cve'), django.db.models.functions.text.MD5('signature'), name='ctilog_unique_cve_signature', nulls_distinct=False, violation_error_message='Запись с такой CVE и сигнатурой уже существует'),
        ),
    ]
