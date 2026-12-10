"""Pydantic-схемы условий поиска для репозиториев.

Каждое поле — условие фильтра; поля со значением None не участвуют в поиске.
Имя поля без `__` (`ip_source`) ищется как `<поле>__icontains`,
имя с lookup (`attack_date__year`) используется как есть.
"""
import datetime
from typing import Optional

from ninja import Schema


class SearchFields(Schema):
    """Базовая схема условий поиска (без условий — все записи)."""


class AttackDateSearch(SearchFields):
    """Поиск по дате атаки: полная дата (`__date`) или год (`__year`), по TIME_ZONE."""
    attack_date__date: Optional[datetime.date] = None
    attack_date__year: Optional[int] = None


class BlackListIpSearch(AttackDateSearch):
    ip_source: Optional[str] = None
    country_source: Optional[str] = None


class BlackListUrlSearch(AttackDateSearch):
    url_source: Optional[str] = None


class CtiLogSearch(SearchFields):
    cve: Optional[str] = None
    signature: Optional[str] = None
