"""Уникальная пара (cve, signature) у CtiLog.

Перед добавлением ограничения удаляются полные дубли — записи с той же CVE и той же
сигнатурой (NULL считается совпадающим с NULL); остаётся самая новая (наибольший id).
Записи одной CVE с разными сигнатурами не трогаются.
Откат снимает ограничение; удалённые дубли не восстанавливаются.
"""
from django.db import migrations, models
from django.db.models import Max


def delete_duplicates(apps, schema_editor):
    model = apps.get_model('CTI_APP', 'CtiLog')
    # GROUP BY объединяет NULL-значения в одну группу
    keep_ids = model.objects.values('cve', 'signature').annotate(keep_id=Max('id')).values('keep_id')
    model.objects.exclude(id__in=keep_ids).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('CTI_APP', '0006_unique_ip_url_source'),
    ]

    operations = [
        migrations.RunPython(delete_duplicates, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='ctilog',
            constraint=models.UniqueConstraint(
                fields=('cve', 'signature'),
                name='ctilog_unique_cve_signature',
                nulls_distinct=False,
                violation_error_message='Запись с такой CVE и сигнатурой уже существует',
            ),
        ),
    ]
