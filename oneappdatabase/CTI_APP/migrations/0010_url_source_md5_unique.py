"""BlackListURL.url_source: уникальность по MD5(url_source) вместо обычного unique-индекса.

Строка btree-индекса PostgreSQL ограничена ~2,7 КБ — длинный URL не сохранился бы.
Сначала снимается unique (вместе с его индексами), затем создаётся ограничение по хешу;
дублей нет (их удалила 0006), данные не меняются.
"""

import django.db.models.functions.text
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0009_signature_textfield'),
    ]

    operations = [
        migrations.AlterField(
            model_name='blacklisturl',
            name='url_source',
            field=models.TextField(verbose_name='URL Источника'),
        ),
        migrations.AddConstraint(
            model_name='blacklisturl',
            constraint=models.UniqueConstraint(django.db.models.functions.text.MD5('url_source'), name='blacklisturl_unique_url_source', violation_error_message='Такой URL уже есть в чёрном списке'),
        ),
    ]
