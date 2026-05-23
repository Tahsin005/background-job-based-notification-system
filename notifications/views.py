import logging

from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer
from .tasks import send_notification

logger = logging.getLogger(__name__)


# Create your views here.
class NotificationListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(user=request.user)
        status_filter = request.query_params.get("status")
        if status_filter:
            notifications = notifications.filter(status=status_filter.upper())
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = NotificationSerializer(data=request.data)
        if serializer.is_valid():
            notification = serializer.save(
                user=request.user,
                status=Notification.Status.SCHEDULED,
            )
            # celery task to send notification
            task = send_notification.apply_async(
                args=[notification.id],
                eta=notification.scheduled_time,
            )
            notification.celery_task_id = task.id
            notification.save(update_fields=["celery_task_id"])
            logger.info(
                f"Notification {notification.id} scheduled at {notification.scheduled_time} (task={task.id})"
            )
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class NotificationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk, user):
        try:
            return Notification.objects.get(pk=pk, user=user)
        except Notification.DoesNotExist:
            return None

    def get(self, request, pk):
        notification = self.get_object(pk, request.user)
        if not notification:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = NotificationSerializer(notification)
        return Response(serializer.data)


class NotificationRetryView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            notification = Notification.objects.get(pk=pk, user=request.user)
        except Notification.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if not notification.can_retry:
            return Response(
                {
                    "detail": f"Cannot retry. Status: {notification.status}, retries: {notification.retry_count}/{Notification.MAX_RETRIES}."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        notification.status = Notification.Status.SCHEDULED
        notification.save(update_fields=["status", "updated_at"])

        # celery task to retrt send notification
        task = send_notification.delay(notification.id)
        notification.celery_task_id = task.id
        notification.save(update_fields=["celery_task_id"])

        logger.info(f"Retry triggered for notification {notification.id}")
        return Response(
            NotificationSerializer(notification).data, status=status.HTTP_202_ACCEPTED
        )
