from typing import Optional

from ninja import Schema

from CTI_APP.models import BlackListIP
from CTI_APP.schema import BlackListIpData
from .base_repository import BaseRepository, attack_date_conditions
from .schemas import BlackListIpSearch


class BlackListIpRepository(BaseRepository):
    model = BlackListIP
    lookup_fields = ('ip_source',)
    schema = BlackListIpData

    @classmethod
    def get_ip_filtered_objects(cls, search: Optional[str] = None, limit: int = 10, offset: int = 0) -> Schema:
        """Строка, начинающаяся с цифры, ищется по IP и по дате атаки (полная дата или год), иначе — по стране."""
        search_fields = None
        if search:
            if search[0].isdigit():
                search_fields = BlackListIpSearch(ip_source=search, **attack_date_conditions(search))
            else:
                search_fields = BlackListIpSearch(country_source=search)

        return cls.get_filtered_objects(search_fields, limit=limit, offset=offset)
