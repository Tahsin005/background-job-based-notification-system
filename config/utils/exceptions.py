class ServiceError(Exception):
    """base exception for service errors."""

    def __init__(self, message: str, code: str = "INTERNAL_ERROR", details: dict = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


class NotificationServiceError(ServiceError):
    pass


class InvalidScheduledTimeError(NotificationServiceError):
    def __init__(self, message: str = "Invalid scheduled time"):
        super().__init__(message, code="INVALID_SCHEDULED_TIME")


class NotificationNotFoundError(NotificationServiceError):
    def __init__(self, notification_id: int = None):
        message = f"Notification {notification_id} not found" if notification_id else "Notification not found"
        super().__init__(message, code="NOT_FOUND")


class NotificationAlreadyFailedError(NotificationServiceError):
    def __init__(self, notification_id: int, status: str, retry_count: int, max_retries: int):
        message = (
            f"Notification {notification_id} cannot be retried. "
            f"Status: {status}, Retries: {retry_count}/{max_retries}"
        )
        super().__init__(message, code="CANNOT_RETRY_NOTIFICATION")


class CelerySchedulingError(NotificationServiceError):
    def __init__(self, notification_id: int = None, original_error: str = None):
        message = "Failed to schedule notification task"
        if notification_id:
            message += f" for notification {notification_id}"
        if original_error:
            message += f": {original_error}"

        super().__init__(message, code="CELERY_SCHEDULING_ERROR")


class UserUnauthorizedError(NotificationServiceError):
    def __init__(self, notification_id: int = None):
        message = f"Unauthorized access to notification {notification_id}" if notification_id else "Unauthorized"
        super().__init__(message, code="UNAUTHORIZED")


class ValidationError(NotificationServiceError):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="VALIDATION_ERROR", details=details)
