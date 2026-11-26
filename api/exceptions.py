import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def errores_api(exc, context):
    if isinstance(exc, ProtectedError):
        return Response({'detail': 'No se puede eliminar: existen registros relacionados.'}, status=409)
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)
    response = exception_handler(exc, context)
    if response is None:
        logger.error('Error no controlado en API', exc_info=(type(exc), exc, exc.__traceback__))
        return Response({'detail': 'No fue posible completar la solicitud.'}, status=500)
    return response
