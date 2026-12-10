import datetime

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import MD5
from django.utils import timezone

MIN_ATTACK_YEAR = 1900


def validate_attack_year(value: int) -> None:
    """Устарел: attack_date был годом (IntegerField). Оставлен, т.к. на него ссылается миграция 0002."""
    current_year = datetime.date.today().year
    if not MIN_ATTACK_YEAR <= value <= current_year:
        raise ValidationError(
            f"Год должен быть в диапазоне {MIN_ATTACK_YEAR}–{current_year}",
            code='invalid_year',
        )


def validate_attack_datetime(value: datetime.datetime) -> None:
    """Дата и время атаки: не раньше MIN_ATTACK_YEAR и не в будущем (проверяется в момент валидации)."""
    if value.year < MIN_ATTACK_YEAR:
        raise ValidationError(
            f"Дата не может быть раньше {MIN_ATTACK_YEAR} года",
            code='invalid_attack_date',
        )
    if value > timezone.now():
        raise ValidationError("Дата не может быть в будущем", code='invalid_attack_date')


# Идентификатор CVE: CVE-ГГГГ-NNNN, номер — 4 и более цифр (CVE-2021-44228, CVE-2024-123456)
validate_cve = RegexValidator(
    regex=r'^CVE-\d{4}-\d{4,}$',
    message="CVE должен быть в формате CVE-ГГГГ-NNNN (например, CVE-2021-44228)",
    code='invalid_cve',
)


class CVEField(models.CharField):
    """CharField для CVE: при валидации (full_clean, формы админки) значение
    очищается от пробелов по краям и приводится к верхнему регистру — до проверки формата
    и уникальности, поэтому `cve-2021-44228` и `CVE-2021-44228` — одно и то же."""

    def to_python(self, value):
        value = super().to_python(value)
        return value.strip().upper() if value else value


class CtiLog(models.Model):
    id = models.AutoField(primary_key=True)  # ID поля автоматически создается для каждой записи
    cve = CVEField("CVE", max_length=50, null=True, blank=True, validators=[validate_cve])
    signature = models.TextField("Сигнатура", blank=True, null=True)
    description = models.TextField("Описание атаки")
    response_measures = models.TextField("Меры реагирования")
    # default вместо auto_now_add: поле редактируемое — при добавлении в админке
    # подставляется текущий момент, но его можно заменить (например, для исторических записей)
    created_date = models.DateTimeField("Дата и время создания", default=timezone.now, null=True)
    updated_date = models.DateTimeField("Дата и время обновления", auto_now=True, null=True)

    class Meta:
        verbose_name = "CTI запись"
        verbose_name_plural = "CTI записи"
        constraints = [
            # Одна CVE может иметь несколько сигнатур, но пара (CVE, сигнатура) — уникальна.
            # Сигнатура в индексе — MD5-хеш: строка btree-индекса PostgreSQL ограничена ~2,7 КБ,
            # а сигнатура (TextField) может быть длиннее.
            # nulls_distinct=False: пустые CVE/сигнатуры тоже считаются совпадающими
            models.UniqueConstraint(
                'cve', MD5('signature'),
                name='ctilog_unique_cve_signature',
                nulls_distinct=False,
                violation_error_message="Запись с такой CVE и сигнатурой уже существует",
            ),
        ]

    def __str__(self):
        return f"{self.cve} - {self.id}"


class BlackListIP(models.Model):
    ip_source = models.GenericIPAddressField("IP Источника", null=False, blank=False, unique=True)
    attack_date = models.DateTimeField(
        "Дата и время появления атаки",
        validators=[validate_attack_datetime],
        help_text="Дата и время, когда была обнаружена атака"
    )
    country_source = models.CharField("Страна источник", max_length=50)
    # default вместо auto_now_add: поле редактируемое — при добавлении в админке
    # подставляется текущий момент, но его можно заменить (например, для исторических записей)
    created_date = models.DateTimeField("Дата и время создания", default=timezone.now, null=True)
    updated_date = models.DateTimeField("Дата и время обновления", auto_now=True, null=True)

    class Meta:
        verbose_name = "Black List IP"
        verbose_name_plural = "Black List IP"

    def __str__(self):
        return f"{self.ip_source} - {timezone.localtime(self.attack_date):%d.%m.%Y %H:%M}"

class BlackListURL(models.Model):
    # Уникальность — через MD5 в Meta.constraints (длинный URL не помещается в btree-индекс)
    url_source = models.TextField("URL Источника", null=False, blank=False)
    attack_date = models.DateTimeField(
        "Дата и время появления URL",
        validators=[validate_attack_datetime],
        help_text="Дата и время, когда было обнаружено вредоносное ПО"
    )
    # default вместо auto_now_add: поле редактируемое — при добавлении в админке
    # подставляется текущий момент, но его можно заменить (например, для исторических записей)
    created_date = models.DateTimeField("Дата и время создания", default=timezone.now, null=True)
    updated_date = models.DateTimeField("Дата и время обновления", auto_now=True, null=True)

    class Meta:
        verbose_name = "Black List URL"
        verbose_name_plural = "Black List URL"
        constraints = [
            # URL в индексе — MD5-хеш: строка btree-индекса PostgreSQL ограничена ~2,7 КБ
            models.UniqueConstraint(
                MD5('url_source'),
                name='blacklisturl_unique_url_source',
                violation_error_message="Такой URL уже есть в чёрном списке",
            ),
        ]

    def __str__(self):
        return f"{self.url_source} - {timezone.localtime(self.attack_date):%d.%m.%Y %H:%M}"