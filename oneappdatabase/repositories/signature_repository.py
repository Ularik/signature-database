from typing import Optional

from ninja import Schema

from CTI_APP.models import CtiLog
from CTI_APP.schema import CtiOutDataSchema
from .base_repository import BaseRepository
from .schemas import CtiLogSearch


class CtiLogRepository(BaseRepository):
    model = CtiLog
    schema = CtiOutDataSchema
    # У одной CVE может быть несколько сигнатур — запись определяется парой
    lookup_fields = ('cve', 'signature')

    @classmethod
    def get_cve_filtered_objects(cls, search: Optional[str] = None, limit: int = 10, offset: int = 0) -> Schema:
        """Строка, начинающаяся с «cve», ищется по CVE, иначе — по сигнатуре."""
        search_fields = None
        if search:
            if search.lower().startswith('cve'):
                search_fields = CtiLogSearch(cve=search)
            else:
                search_fields = CtiLogSearch(signature=search)

        return cls.get_filtered_objects(search_fields, limit=limit, offset=offset)
