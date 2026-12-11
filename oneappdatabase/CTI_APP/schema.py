import re
from datetime import datetime
from typing import Optional

from django.utils import timezone
from ninja import Schema
from pydantic import Field, field_validator


# Единственный принимаемый формат attack_date: местное время Бишкека без часового пояса
ATTACK_DATE_FORMAT = '%Y-%m-%dT%H:%M:%S'
ATTACK_DATE_PATTERN = r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$'
ATTACK_DATE_EXAMPLE = '2024-01-01T10:00:00'
ATTACK_DATE_DESCRIPTION = (
    "Дата и время атаки по Бишкеку (UTC+6) в формате `YYYY-MM-DDTHH:MM:SS`, "
    f"например `{ATTACK_DATE_EXAMPLE}`. Без часового пояса: `Z`, `+06:00` и доли секунды не принимаются. "
    "С 1900 года и не в будущем."
)


def _attack_date_json_schema(schema: dict) -> None:
    """В OpenAPI — строка с шаблоном, а не date-time: иначе Swagger подставляет пример с `Z` (UTC)."""
    schema.pop('format', None)
    schema.update(
        type='string',
        pattern=ATTACK_DATE_PATTERN,
        description=ATTACK_DATE_DESCRIPTION,
        examples=[ATTACK_DATE_EXAMPLE],
    )


class AttackDateIn(Schema):
    """Дата и время атаки во входных данных — строго ATTACK_DATE_FORMAT, время по TIME_ZONE (Бишкек).

    Диапазон (с 1900 года и не в будущем) проверяет валидатор модели при full_clean().
    """
    attack_date: datetime = Field(..., title="Дата и время атаки", json_schema_extra=_attack_date_json_schema)

    @field_validator('attack_date', mode='before')
    @classmethod
    def parse_bishkek_time(cls, value) -> datetime:
        parsed = None
        if isinstance(value, str) and re.fullmatch(ATTACK_DATE_PATTERN, value):
            try:
                parsed = datetime.strptime(value, ATTACK_DATE_FORMAT)
            except ValueError:  # несуществующая дата, например 2024-02-30
                pass
        if parsed is None:
            raise ValueError(
                f"attack_date должен быть в формате YYYY-MM-DDTHH:MM:SS по времени Бишкека "
                f"(например, {ATTACK_DATE_EXAMPLE}), без часового пояса"
            )
        return timezone.make_aware(parsed)


class BlackListURLPublicOut(Schema):
    """Запись для неавторизованных — без даты и времени создания/обновления."""
    id: int
    url_source: str
    attack_date: datetime = Field(..., title="Дата и время появления URL")


class BlackListURLOut(BlackListURLPublicOut):
    # null — у записей, созданных до появления этих полей.
    # Обязательные (без значения по умолчанию): иначе ответ для анонима, лишённый этих полей,
    # прошёл бы через эту схему в Union и получил бы их обратно как null
    created_date: Optional[datetime] = Field(..., title="Дата и время создания")
    updated_date: Optional[datetime] = Field(..., title="Дата и время обновления")


class BlackListURLIn(AttackDateIn):
    url_source: str = Field(..., min_length=1, title="URL Источника")


class BlackListUrlData(Schema):
    total: int
    result: list[BlackListURLOut]
    limit: int
    offset: int


class BlackListUrlPublicData(Schema):
    total: int
    result: list[BlackListURLPublicOut]
    limit: int
    offset: int


class BlackListIPPublicOut(Schema):
    """Запись для неавторизованных — без даты и времени создания/обновления."""
    id: int
    ip_source: str
    country_source: str
    attack_date: datetime = Field(..., title="Дата и время появления атаки")


class BlackListIPOut(BlackListIPPublicOut):
    # null — у записей, созданных до появления этих полей.
    # Обязательные (без значения по умолчанию): иначе ответ для анонима, лишённый этих полей,
    # прошёл бы через эту схему в Union и получил бы их обратно как null
    created_date: Optional[datetime] = Field(..., title="Дата и время создания")
    updated_date: Optional[datetime] = Field(..., title="Дата и время обновления")


class BlackListIPIn(AttackDateIn):
    ip_source: str = Field(..., min_length=1, title="IP Источника")
    country_source: str = Field(..., min_length=1, max_length=50, title="Страна источник")


class BlackListIpData(Schema):
    total: int
    result: list[BlackListIPOut]
    limit: int
    offset: int


class BlackListIpPublicData(Schema):
    total: int
    result: list[BlackListIPPublicOut]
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
