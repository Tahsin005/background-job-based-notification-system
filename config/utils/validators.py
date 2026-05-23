from django.utils import timezone
from rest_framework import serializers
from datetime import timedelta


# validators for notification fields.
class NotificationValidators:
    MIN_TITLE_LENGTH = 1
    MAX_TITLE_LENGTH = 255
    MIN_MESSAGE_LENGTH = 1
    MAX_MESSAGE_LENGTH = 5000
    MAX_SCHEDULED_DAYS_AHEAD = 365  # deny scheduling more than 1 year ahead

    @staticmethod
    def validate_scheduled_time(value):
        now = timezone.now()

        if value <= now:
            raise serializers.ValidationError(
                "Scheduled time must be in the future."
            )

        max_allowed_time = now + timedelta(days=NotificationValidators.MAX_SCHEDULED_DAYS_AHEAD)
        if value > max_allowed_time:
            raise serializers.ValidationError(
                f"Scheduled time cannot be more than {NotificationValidators.MAX_SCHEDULED_DAYS_AHEAD} days in the future."
            )

        return value

    @staticmethod
    def validate_title(value):
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")

        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError("Title cannot contain only whitespace.")

        if len(stripped) < NotificationValidators.MIN_TITLE_LENGTH:
            raise serializers.ValidationError("Title is too short.")

        if len(stripped) > NotificationValidators.MAX_TITLE_LENGTH:
            raise serializers.ValidationError(
                f"Title cannot exceed {NotificationValidators.MAX_TITLE_LENGTH} characters."
            )

        return stripped

    @staticmethod
    def validate_message(value):
        if not value:
            raise serializers.ValidationError("Message cannot be empty.")

        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError("Message cannot contain only whitespace.")

        if len(stripped) < NotificationValidators.MIN_MESSAGE_LENGTH:
            raise serializers.ValidationError("Message is too short.")

        if len(stripped) > NotificationValidators.MAX_MESSAGE_LENGTH:
            raise serializers.ValidationError(
                f"Message cannot exceed {NotificationValidators.MAX_MESSAGE_LENGTH} characters."
            )

        return stripped
