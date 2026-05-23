import logging
from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.tasks import send_notification
from config.utils.exceptions import (
    NotificationNotFoundError,
    NotificationAlreadyFailedError,
    CelerySchedulingError,
    UserUnauthorizedError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class NotificationService:
    # create a notification and schedule a celery task
    @staticmethod
    @transaction.atomic
    def create_notification(user, title: str, message: str, scheduled_time):
        try:
            notification = Notification.objects.create(
                user=user,
                title=title.strip(),
                message=message.strip(),
                scheduled_time=scheduled_time,
                status=Notification.Status.SCHEDULED,
            )

            # schedule Celery task
            try:
                task = send_notification.apply_async(
                    args=[notification.id],
                    eta=scheduled_time,
                )
                notification.celery_task_id = task.id
                notification.save(update_fields=["celery_task_id"])

                logger.info(
                    f"Notification {notification.id} created and scheduled for {scheduled_time} (task={task.id})"
                )
                return notification

            except Exception as celery_error:
                logger.error(f"Failed to schedule Celery task: {str(celery_error)}")
                # delete notification if task scheduling fails
                notification.delete()
                raise CelerySchedulingError(
                    notification_id=notification.id,
                    original_error=str(celery_error),
                )

        except CelerySchedulingError:
            raise
        except Exception as e:
            logger.error(f"Error creating notification: {str(e)}")
            raise

    # get notification by id
    @staticmethod
    def get_notification_by_id_and_user(notification_id: int, user):
        try:
            notification = Notification.objects.get(
                id=notification_id, user=user
            )
            return notification
        except Notification.DoesNotExist:
            raise NotificationNotFoundError(notification_id=notification_id)

    # get paginated notifications for user with optional status filter
    @staticmethod
    def get_user_notifications(user, status_filter=None, limit=20, offset=0):
        queryset = Notification.objects.filter(user=user)

        if status_filter:
            valid_statuses = [choice[0] for choice in Notification.Status.choices]
            if status_filter.upper() not in valid_statuses:
                raise ValidationError(
                    f"Invalid status filter. Valid values: {', '.join(valid_statuses)}"
                )
            queryset = queryset.filter(status=status_filter.upper())

        total_count = queryset.count()

        notifications = queryset[offset : offset + limit]

        return list(notifications), total_count

    @staticmethod
    @transaction.atomic
    def retry_notification(notification_id: int, user):
        notification = NotificationService.get_notification_by_id_and_user(
            notification_id, user
        )

        if not notification.can_retry:
            raise NotificationAlreadyFailedError(
                notification_id=notification_id,
                status=notification.status,
                retry_count=notification.retry_count,
                max_retries=Notification.MAX_RETRIES,
            )

        try:
            # update status to SCHEDULED
            notification.status = Notification.Status.SCHEDULED
            notification.error_detail = None
            notification.save(update_fields=["status", "error_detail", "updated_at"])

            # schedule new celery task
            try:
                task = send_notification.delay(notification.id)
                notification.celery_task_id = task.id
                notification.save(update_fields=["celery_task_id"])

                logger.info(f"Retry scheduled for notification {notification_id} (task={task.id})")
                return notification

            except Exception as celery_error:
                logger.error(
                    f"Failed to schedule retry task for notification {notification_id}: {str(celery_error)}"
                )
                raise CelerySchedulingError(
                    notification_id=notification_id,
                    original_error=str(celery_error),
                )

        except CelerySchedulingError:
            raise
        except Exception as e:
            logger.error(f"Error retrying notification {notification_id}: {str(e)}")
            raise
