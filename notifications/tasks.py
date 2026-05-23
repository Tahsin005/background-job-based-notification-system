import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_notification(self, notification_id: int):
    from .models import Notification

    try:
        notification = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        logger.error(f"Notification {notification_id} not found.")
        return

    if notification.status in (
        Notification.Status.SENT,
        Notification.Status.PERM_FAILED,
    ):
        logger.warning(
            f"Notification {notification_id} already in terminal state: {notification.status}"
        )
        return

    notification.status = Notification.Status.PROCESSING
    notification.save(update_fields=["status", "updated_at"])

    try:
        # ── actual delivery logic ──
        # send email, push notification, SMS etc.
        logger.info(
            f'Sending notification {notification_id} — "{notification.title}" to {notification.user.email}'
        )

        notification.status = Notification.Status.SENT
        notification.error_detail = None
        notification.save(update_fields=["status", "error_detail", "updated_at"])
        logger.info(f"Notification {notification_id} sent successfully.")

    except Exception as exc:
        notification.retry_count += 1
        notification.error_detail = str(exc)

        if notification.retry_count >= Notification.MAX_RETRIES:
            notification.status = Notification.Status.PERM_FAILED
            notification.save(
                update_fields=["status", "retry_count", "error_detail", "updated_at"]
            )
            logger.error(
                f"Notification {notification_id} permanently failed after {notification.retry_count} attempts."
            )
            return

        notification.status = Notification.Status.FAILED
        notification.save(
            update_fields=["status", "retry_count", "error_detail", "updated_at"]
        )
        logger.warning(
            f"Notification {notification_id} failed. Attempt {notification.retry_count}/3. Retrying..."
        )
        raise self.retry(exc=exc, countdown=60 * notification.retry_count)
