import datetime
import operator
from functools import reduce
from typing import Optional, Type

from django.db import IntegrityError, models, transaction
from ninja import Schema

from .schemas import SearchFields


def is_year(value: str) -> bool:
    """Строка из 1–4 цифр — год, который можно искать через lookup `__year` (datetime поддерживает 1..9999)."""
    return value.isdigit() and len(value) <= 4 and int(value) > 0


# Форматы полной даты в поиске: как на сайте (15.06.2023, 5.6.2023) и ISO (2023-06-15)
DATE_FORMATS = ('%d.%m.%Y', '%Y-%m-%d')


def parse_date(value: str) -> Optional[datetime.date]:
    """Строка — полная дата в одном из DATE_FORMATS? Иначе None."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def attack_date_conditions(search: str) -> dict[str, datetime.date | int]:
    """Условия поиска по `attack_date`: полная дата → `__date`, год → `__year`, иначе ничего.

    Оба lookup-а считают дату в часовом поясе TIME_ZONE (Бишкек).
    """
    date = parse_date(search)
    if date:
        return {'attack_date__date': date}
    if is_year(search):
        return {'attack_date__year': int(search)}
    return {}


class BaseRepository:
    """Поиск по модели с пагинацией.

    Наследник задаёт `model` и `schema` (схема вида {total, result, limit, offset}).
    Условия поиска передаются схемой-наследником `SearchFields` (см. repositories/schemas.py).
    """
    model: Type[models.Model] = None
    schema: Type[Schema] = None
    ordering: tuple[str, ...] = ('-id',)
    # Уникальное поле или набор полей, по которым create_or_update ищет существующую запись
    # (пусто — всегда создавать новую)
    lookup_fields: tuple[str, ...] = ()

    @classmethod
    def get_filtered_objects(
            cls,
            search_fields: Optional[SearchFields] = None,
            limit: int = 10,
            offset: int = 0,
    ) -> Schema:
        """Фильтрует записи по всем заданным (не None) условиям, объединённым через OR.

        Ключ без `__` (`ip_source`) — поиск `<поле>__icontains=<значение>`;
        ключ с lookup (`attack_date__year`) используется как есть.

        limit=0 — вернуть все записи начиная с offset.
        """
        queryset = cls.model.objects.order_by(*cls.ordering)

        conditions = [
            models.Q(**{field if '__' in field else f"{field}__icontains": value})
            for field, value in (search_fields.model_dump(exclude_none=True) if search_fields else {}).items()
        ]
        if conditions:
            queryset = queryset.filter(reduce(operator.or_, conditions))

        total = queryset.count()
        results = queryset[offset:offset + limit] if limit else queryset[offset:]

        return cls.schema(total=total, result=list(results), limit=limit, offset=offset)

    @classmethod
    def create_or_update(cls, payload: Schema) -> tuple[models.Model, bool]:
        """Создаёт запись из входной схемы или обновляет существующую с теми же `lookup_fields`.

        Возвращает (запись, created). Данные проходят полную валидацию модели
        (валидаторы полей, max_length, формат IP и т.п.); при ошибке выбрасывается
        django.core.exceptions.ValidationError (в API превращается в 422).

        Поиск идёт по уже нормализованному значению (например, IPv6 в канонической форме).
        `created_date` при обновлении сохраняется, `updated_date` обновляется (auto_now).
        """
        fields = payload.model_dump()
        candidate = cls.model(**fields)
        # Уникальность не проверяем: совпадение по lookup_fields — это как раз случай обновления
        candidate.full_clean(validate_unique=False, validate_constraints=False)

        if not cls.lookup_fields:
            candidate.save()
            return candidate, True

        # None превращается в lookup `isnull` — совпадает с UniqueConstraint(nulls_distinct=False)
        lookup = {field: getattr(candidate, field) for field in cls.lookup_fields}
        with transaction.atomic():
            existing = cls.model.objects.select_for_update().filter(**lookup).first()
            if existing is None:
                try:
                    with transaction.atomic():
                        candidate.save()
                    return candidate, True
                except IntegrityError:
                    # Параллельный запрос успел создать запись с тем же значением — обновляем её
                    existing = cls.model.objects.select_for_update().get(**lookup)

            for field in fields:
                setattr(existing, field, getattr(candidate, field))
            existing.save()
            return existing, False
