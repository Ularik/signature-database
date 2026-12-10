"""Проверка формата CVE (CVE-ГГГГ-NNNN) и приведение к верхнему регистру.

Только изменение поля в Django (валидатор, CVEField) — схема БД и данные не меняются.
Существующие записи с неверным форматом остаются как есть; при редактировании
в админке их CVE нужно будет исправить.
"""

import CTI_APP.models
import django.core.validators
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0007_unique_cve_signature'),
    ]

    operations = [
        migrations.AlterField(
            model_name='ctilog',
            name='cve',
            field=CTI_APP.models.CVEField(blank=True, max_length=50, null=True, validators=[django.core.validators.RegexValidator(code='invalid_cve', message='CVE должен быть в формате CVE-ГГГГ-NNNN (например, CVE-2021-44228)', regex='^CVE-\\d{4}-\\d{4,}$')], verbose_name='CVE'),
        ),
    ]
