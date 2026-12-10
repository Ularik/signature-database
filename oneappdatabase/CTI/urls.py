import logging
import traceback

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from ninja_extra import NinjaExtraAPI
from ninja_jwt.controller import NinjaJWTDefaultController

from CTI_APP.api import router as cti_router

logger = logging.getLogger('API')

api = NinjaExtraAPI(
    title="API",
    description="Документация API",
    version="1.0",
)

api.register_controllers(NinjaJWTDefaultController)
api.add_router("/cti/", cti_router)


@api.exception_handler(ValidationError)
def model_validation_handler(request, exc):
    """Ошибки full_clean() модели (например, дата атаки в будущем) — 422, как и ошибки схемы."""
    detail = exc.message_dict if hasattr(exc, 'error_dict') else {'__all__': exc.messages}
    return JsonResponse({"detail": detail}, status=422)


@api.exception_handler(Exception)
def custom_500_handler(request, exc):
    logger.exception(request.build_absolute_uri())
    error_details = {"message": "Internal Server Error"}
    # Подробности ошибки отдаём клиенту только в режиме отладки
    if settings.DEBUG:
        error_details["details"] = str(exc)
        error_details["traceback"] = traceback.format_exc()
    return JsonResponse(error_details, status=500)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', api.urls),
]

# В DEBUG Django сам отдаёт статику (через staticfiles) и медиа; в проде это делает Nginx
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
