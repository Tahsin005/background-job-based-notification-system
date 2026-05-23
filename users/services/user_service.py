import logging
from django.contrib.auth import get_user_model
from django.db import transaction

from config.utils.exceptions import ValidationError

User = get_user_model()
logger = logging.getLogger(__name__)


class UserService:
    @staticmethod
    @transaction.atomic
    def register_user(email: str, username: str, password: str, first_name: str = "", last_name: str = ""):
        # normalize email
        email = email.lower().strip()

        if User.objects.filter(email=email).exists():
            raise ValidationError(
                "An account with this email already exists.",
                details={"email": ["This email is already registered."]},
            )

        if User.objects.filter(username=username).exists():
            raise ValidationError(
                "Username already taken.",
                details={"username": ["This username is already in use."]},
            )

        try:
            user = User.objects.create_user(
                email=email,
                username=username,
                password=password,
                first_name=first_name.strip(),
                last_name=last_name.strip(),
            )

            logger.info(f"New user registered: {email}")
            return user

        except Exception as e:
            logger.error(f"Error registering user: {str(e)}")
            raise ValidationError(
                "Failed to register user. Please try again.",
                details={"error": [str(e)]},
            )

    @staticmethod
    def get_user_by_email(email: str):
        return User.objects.filter(email=email.lower().strip()).first()
