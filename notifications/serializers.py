from rest_framework import serializers

from .models import Notification
from config.utils.validators import NotificationValidators


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = (
            "id",
            "title",
            "message",
            "scheduled_time",
            "status",
            "retry_count",
            "error_detail",
            "celery_task_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "status",
            "retry_count",
            "error_detail",
            "celery_task_id",
            "created_at",
            "updated_at",
        )

    def validate_scheduled_time(self, value):
        return NotificationValidators.validate_scheduled_time(value)

    def validate_title(self, value):
        return NotificationValidators.validate_title(value)

    def validate_message(self, value):
        return NotificationValidators.validate_message(value)
