"""Custom exception handling for consistent REST API error responses."""

from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wrap DRF validation and HTTP exceptions in a consistent JSON envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, dict) and "detail" in data and len(data) == 1:
        message = str(data["detail"])
        errors = None
    elif isinstance(data, dict):
        message = "Validation failed. Please check the submitted fields."
        errors = data
    elif isinstance(data, list):
        message = " ".join(str(item) for item in data)
        errors = data
    else:
        message = str(data)
        errors = None

    payload = {
        "status_code": response.status_code,
        "message": message,
    }
    if errors is not None:
        payload["errors"] = errors

    response.data = payload
    return response
