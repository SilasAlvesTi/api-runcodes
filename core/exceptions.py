from rest_framework.exceptions import APIException, Throttled
from rest_framework.views import exception_handler


class ExternalIdConflict(APIException):
    status_code = 409
    default_detail = "external_id is already associated with different data."
    default_code = "external_id_conflict"


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None and isinstance(exc, Throttled):
        wait = int(exc.wait) if exc.wait is not None else None
        response.data = {
            "detail": "Rate limit exceeded.",
            "retry_after_seconds": wait,
        }

    return response
