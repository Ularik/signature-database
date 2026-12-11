from typing import Optional, Union

from django.contrib.auth.models import AnonymousUser

from ninja import Query, Router, Schema
from ninja_jwt.authentication import JWTAuth

from repositories import BlackListIpRepository, BlackListUrlRepository, CtiLogRepository
from .schema import (
    BlackListIPIn, BlackListIPOut, BlackListIpData, BlackListIpPublicData,
    BlackListURLIn, BlackListURLOut, BlackListUrlData, BlackListUrlPublicData,
    CtiLogIn, CtiOutDataSchema, CtiOutSchema,
)
from .utils import get_file

router = Router()

# limit=0 — без ограничения (все записи)
LIMIT = Query(10, ge=0, description="Размер страницы, 0 — все записи")
CSV_LIMIT = Query(0, ge=0, description="Количество строк, 0 — все записи")
OFFSET = Query(0, ge=0, description="Смещение")


def anonymous(request):
    """Пропускает запрос без токена как анонимный. Неверный/истёкший токен JWTAuth отклоняет (401) раньше."""
    return AnonymousUser()


# Эндпоинт открыт всем, но при переданном токене пользователь аутентифицируется
OPTIONAL_JWT = [JWTAuth(), anonymous]


def for_viewer(request, data: Schema, public_schema: type[Schema]) -> Schema:
    """Неавторизованным — данные без даты и времени создания/обновления записей."""
    if request.auth.is_authenticated:
        return data
    return public_schema.model_validate(data, from_attributes=True)


# Полная схема первой: Union выбирает её для авторизованных, публичную — для остальных
@router.get("/black-list-url", response=Union[BlackListUrlData, BlackListUrlPublicData], auth=OPTIONAL_JWT)
def get_black_list_url(request, search: Optional[str] = None, limit: int = LIMIT, offset: int = OFFSET):
    """`created_date` и `updated_date` возвращаются только авторизованным."""
    data = BlackListUrlRepository.get_url_filtered_objects(search=search, limit=limit, offset=offset)
    return for_viewer(request, data, BlackListUrlPublicData)


@router.post("/black-list-url", response={200: BlackListURLOut, 201: BlackListURLOut}, auth=JWTAuth())
def create_black_list_url(request, payload: BlackListURLIn):
    """Создаёт запись (201) или обновляет существующую с тем же URL (200)."""
    obj, created = BlackListUrlRepository.create_or_update(payload)
    return (201 if created else 200), obj


@router.get("/black-list-ip", response=Union[BlackListIpData, BlackListIpPublicData], auth=OPTIONAL_JWT)
def get_black_list_ip(request, search: Optional[str] = None, limit: int = LIMIT, offset: int = OFFSET):
    """`created_date` и `updated_date` возвращаются только авторизованным."""
    data = BlackListIpRepository.get_ip_filtered_objects(search=search, limit=limit, offset=offset)
    return for_viewer(request, data, BlackListIpPublicData)


@router.post("/black-list-ip", response={200: BlackListIPOut, 201: BlackListIPOut}, auth=JWTAuth())
def create_black_list_ip(request, payload: BlackListIPIn):
    """Создаёт запись (201) или обновляет существующую с тем же IP (200)."""
    obj, created = BlackListIpRepository.create_or_update(payload)
    return (201 if created else 200), obj


@router.get("/threat-list", response=CtiOutDataSchema, auth=JWTAuth())
def get_cti_list(request, search: Optional[str] = None, limit: int = LIMIT, offset: int = OFFSET):
    return CtiLogRepository.get_cve_filtered_objects(search=search, limit=limit, offset=offset)


@router.post("/threat-list", response={200: CtiOutSchema, 201: CtiOutSchema}, auth=JWTAuth())
def create_cti(request, payload: CtiLogIn):
    """Создаёт запись (201) или обновляет существующую с той же парой CVE + сигнатура (200)."""
    obj, created = CtiLogRepository.create_or_update(payload)
    return (201 if created else 200), obj


@router.get("/black-list-ip-csv")
def get_ip_list_csv(request, search: Optional[str] = None, limit: int = CSV_LIMIT, offset: int = OFFSET):
    data = BlackListIpRepository.get_ip_filtered_objects(search=search, limit=limit, offset=offset)
    return get_file('black_ip_list', 'IP', [item.ip_source for item in data.result])


@router.get("/black-list-url-csv")
def get_url_list_csv(request, search: Optional[str] = None, limit: int = CSV_LIMIT, offset: int = OFFSET):
    data = BlackListUrlRepository.get_url_filtered_objects(search=search, limit=limit, offset=offset)
    return get_file('black_url_list', 'URL', [item.url_source for item in data.result])


@router.get("/threat-list-csv", auth=JWTAuth())
def get_signature_list_csv(request, search: Optional[str] = None, limit: int = CSV_LIMIT, offset: int = OFFSET):
    data = CtiLogRepository.get_cve_filtered_objects(search=search, limit=limit, offset=offset)
    # Записи без сигнатуры в выгрузку не попадают
    return get_file('threat_list', 'signature', [item.signature for item in data.result if item.signature])
