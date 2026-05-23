from functools import wraps
from django.core.cache import cache
from rest_framework import status
from rest_framework.response import Response
from .response import APIResponse
import logging

logger = logging.getLogger(__name__)


def rate_limit(max_requests: int, time_window: int):
    """
        max_requests: Maximum number of requests allowed
        time_window: Time window in seconds
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(view_instance, request, *args, **kwargs):
            if request.user.is_authenticated:
                key = f"rate_limit:{request.user.id}:{request.path}"
            else:
                key = f"rate_limit:{get_client_ip(request)}:{request.path}"

            # current request count for this key
            current_count = cache.get(key, 0)

            if current_count >= max_requests:
                logger.warning(
                    f"Rate limit exceeded for {'user ' + str(request.user.id) if request.user.is_authenticated else 'IP ' + get_client_ip(request)}"
                )
                return APIResponse.error(
                    code="RATE_LIMIT_EXCEEDED",
                    message=f"Too many requests. Maximum {max_requests} requests per {time_window} seconds.",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            # increment counter
            cache.set(key, current_count + 1, time_window)

            return view_func(view_instance, request, *args, **kwargs)

        return wrapper

    return decorator


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0]
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip
