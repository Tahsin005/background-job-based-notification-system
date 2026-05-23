import logging
from rest_framework import status
from django.http import JsonResponse
from config.utils.response import APIResponse

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
            return response
        except Exception as e:
            return self.handle_exception(e, request)

    def handle_exception(self, exc, request):
        # log the exception
        logger.exception(f"Unhandled exception: {str(exc)}", extra={"request": request})

        # database connection errors
        if "connection refused" in str(exc).lower():
            return APIResponse.error(
                code="DATABASE_ERROR",
                message="Database connection failed. Please try again later.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # redis connection errors
        if "redis" in str(exc).lower() or "connection" in str(exc).lower():
            logger.error(f"Redis connection error: {str(exc)}")
            return APIResponse.error(
                code="SERVICE_ERROR",
                message="Service temporarily unavailable. Please try again later.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # generic 500 error
        return APIResponse.error(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred. Please try again later.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
