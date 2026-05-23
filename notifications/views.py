import logging

from rest_framework import permissions, status
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer
from .services.notification_service import NotificationService
from config.utils.response import APIResponse
from config.utils.decorators import rate_limit
from config.utils.exceptions import (
    NotificationServiceError,
    UserUnauthorizedError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class NotificationListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            # pagination parameters
            limit = int(request.query_params.get("limit", 20))
            offset = int(request.query_params.get("offset", 0))

            if limit < 1 or limit > 100:
                limit = 20
            if offset < 0:
                offset = 0

            status_filter = request.query_params.get("status")

            notifications, total_count = NotificationService.get_user_notifications(
                user=request.user,
                status_filter=status_filter,
                limit=limit,
                offset=offset,
            )

            serializer = NotificationSerializer(notifications, many=True)

            return APIResponse.paginated(
                data=serializer.data,
                total=total_count,
                limit=limit,
                offset=offset,
            )

        except ValidationError as e:
            return APIResponse.error(
                code=e.code,
                message=e.message,
                details=e.details,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error fetching notifications: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to fetch notifications.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @rate_limit(max_requests=100, time_window=3600)
    def post(self, request):
        try:
            serializer = NotificationSerializer(data=request.data)
            if not serializer.is_valid():
                return APIResponse.error(
                    code="VALIDATION_ERROR",
                    message="Invalid input provided.",
                    details=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            notification = NotificationService.create_notification(
                user=request.user,
                title=serializer.validated_data["title"],
                message=serializer.validated_data["message"],
                scheduled_time=serializer.validated_data["scheduled_time"],
            )

            response_serializer = NotificationSerializer(notification)
            return APIResponse.success(
                data=response_serializer.data,
                status_code=status.HTTP_201_CREATED,
                message="Notification created and scheduled successfully.",
            )

        except NotificationServiceError as e:
            return APIResponse.error(
                code=e.code,
                message=e.message,
                details=e.details,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error creating notification: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to create notification.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class NotificationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            notification = NotificationService.get_notification_by_id_and_user(
                notification_id=pk,
                user=request.user,
            )

            serializer = NotificationSerializer(notification)
            return APIResponse.success(data=serializer.data)

        except NotificationServiceError as e:
            status_code = status.HTTP_404_NOT_FOUND if "not found" in e.code.lower() else status.HTTP_400_BAD_REQUEST
            return APIResponse.error(
                code=e.code,
                message=e.message,
                status_code=status_code,
            )
        except Exception as e:
            logger.error(f"Error fetching notification {pk}: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to fetch notification.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class NotificationRetryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @rate_limit(max_requests=10, time_window=3600)
    def post(self, request, pk):
        try:
            notification = NotificationService.retry_notification(
                notification_id=pk,
                user=request.user,
            )

            serializer = NotificationSerializer(notification)
            return APIResponse.success(
                data=serializer.data,
                status_code=status.HTTP_202_ACCEPTED,
                message="Notification retry scheduled successfully.",
            )

        except NotificationServiceError as e:
            status_code = status.HTTP_404_NOT_FOUND if "not found" in e.code.lower() else status.HTTP_400_BAD_REQUEST
            return APIResponse.error(
                code=e.code,
                message=e.message,
                details=e.details,
                status_code=status_code,
            )
        except Exception as e:
            logger.error(f"Error retrying notification {pk}: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to retry notification.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
