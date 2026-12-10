from typing import Optional

from ninja import Schema

from CTI_APP.models import BlackListURL
from CTI_APP.schema import BlackListUrlData
from .base_repository import BaseRepository, attack_date_conditions
from .schemas import BlackListUrlSearch


class BlackListUrlRepository(BaseRepository):
    model = BlackListURL
    lookup_fields = ('url_source',)
    schema = BlackListUrlData

    @classmethod
    def get_url_filtered_objects(cls, search: Optional[str] = None, limit: int = 10, offset: int = 0) -> Schema:
        """Полная дата (15.06.2023 / 2023-06-15) или год ищутся по дате появления, иначе — по URL."""
        search_fields = None
        if search:
            search_fields = BlackListUrlSearch(**(attack_date_conditions(search) or {'url_source': search}))

        return cls.get_filtered_objects(search_fields, limit=limit, offset=offset)
