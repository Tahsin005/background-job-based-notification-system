from django.utils import timezone
from rest_framework import serializers

from .models import Notification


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
        if value <= timezone.now():
            raise serializers.ValidationError("scheduled_time must be in the future.")
        return value
