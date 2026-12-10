from datetime import datetime
from typing import Optional

from django.utils import timezone
from ninja import Schema
from pydantic import Field, field_validator


class AttackDateIn(Schema):
    """Дата и время атаки во входных данных.

    Без часового пояса трактуется как время по TIME_ZONE (Бишкек) — как в админке.
    Диапазон (с 1900 года и не в будущем) проверяет валидатор модели при full_clean().
    """
    attack_date: datetime

    @field_validator('attack_date')
    @classmethod
    def make_aware(cls, value: datetime) -> datetime:
        return timezone.make_aware(value) if timezone.is_naive(value) else value


class BlackListURLOut(Schema):
    id: int
    url_source: str
    attack_date: datetime = Field(..., title="Дата и время появления URL")
    # null — у записей, созданных до появления этих полей
    created_date: Optional[datetime] = Field(None, title="Дата и время создания")
    updated_date: Optional[datetime] = Field(None, title="Дата и время обновления")


class BlackListURLIn(AttackDateIn):
    url_source: str = Field(..., min_length=1, title="URL Источника")


class BlackListUrlData(Schema):
    total: int
    result: list[BlackListURLOut]
    limit: int
    offset: int


class BlackListIPOut(Schema):
    id: int
    ip_source: str
    country_source: str
    attack_date: datetime = Field(..., title="Дата и время появления атаки")
    # null — у записей, созданных до появления этих полей
    created_date: Optional[datetime] = Field(None, title="Дата и время создания")
    updated_date: Optional[datetime] = Field(None, title="Дата и время обновления")


class BlackListIPIn(AttackDateIn):
    ip_source: str = Field(..., min_length=1, title="IP Источника")
    country_source: str = Field(..., min_length=1, max_length=50, title="Страна источник")


class BlackListIpData(Schema):
    total: int
    result: list[BlackListIPOut]
    limit: int
    offset: int


class CtiLogIn(Schema):
    cve: Optional[str] = Field(None, title="CVE")
    signature: Optional[str] = Field(None, title="Сигнатура")
    description: str = Field(..., min_length=1, title="Описание атаки")
    response_measures: str = Field(..., min_length=1, title="Меры реагирования")

    @field_validator('cve', 'signature')
    @classmethod
    def empty_to_none(cls, value: Optional[str]) -> Optional[str]:
        """Пробелы по краям убираются, пустая строка — то же, что отсутствие значения."""
        if value is None:
            return None
        return value.strip() or None


class CtiOutSchema(Schema):
    id: int
    cve: Optional[str]
    signature: Optional[str]
    description: str
    response_measures: str
    # null — у записей, созданных до появления этих полей
    created_date: Optional[datetime] = Field(None, title="Дата и время создания")
    updated_date: Optional[datetime] = Field(None, title="Дата и время обновления")


class CtiOutDataSchema(Schema):
    total: int
    result: list[CtiOutSchema]
    limit: int
    offset: int
