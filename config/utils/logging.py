import uuid
import logging
from contextvars import ContextVar

logger = logging.getLogger(__name__)

# Context variable to store request ID across async boundaries
request_id_context: ContextVar[str] = ContextVar('request_id', default='')

# logging filter to add request ID to log records
class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = get_request_id() or 'no-request'
        return True


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = f"req-{uuid.uuid4().hex[:12]}"
        
        request_id_context.set(request_id)
        
        # store in request object for access in views
        request.request_id = request_id
        
        logger.info(
            f"{request.method} {request.path}",
            extra={'request_id': request_id}
        )

        try:
            response = self.get_response(request)
        except Exception as e:
            logger.error(
                f"Exception: {str(e)}",
                extra={'request_id': request_id},
                exc_info=True
            )
            raise

        # add request ID to response headers
        response['X-Request-ID'] = request_id
        
        # log outgoing response
        logger.info(
            f"{request.method} {request.path} -> {response.status_code}",
            extra={'request_id': request_id}
        )

        return response


def get_request_id() -> str:
    return request_id_context.get()
