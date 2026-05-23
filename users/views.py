import logging
from rest_framework import generics, permissions, status
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError

from .serializers import CustomTokenObtainPairSerializer, RegisterSerializer
from .services.user_service import UserService
from config.utils.response import APIResponse
from config.utils.decorators import rate_limit
from config.utils.exceptions import ValidationError, ServiceError

logger = logging.getLogger(__name__)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)

    @rate_limit(max_requests=50, time_window=3600)
    def post(self, request, *args, **kwargs):
        """
        Register a new user.
        """
        try:
            # Validate request data
            serializer = self.get_serializer(data=request.data)
            if not serializer.is_valid():
                return APIResponse.error(
                    code="VALIDATION_ERROR",
                    message="Invalid input provided.",
                    details=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            # Register user via service
            user = UserService.register_user(
                email=serializer.validated_data["email"],
                username=serializer.validated_data["username"],
                password=serializer.validated_data["password"],
                first_name=serializer.validated_data.get("first_name", ""),
                last_name=serializer.validated_data.get("last_name", ""),
            )

            # Return success response
            return APIResponse.success(
                data=serializer.to_representation(user),
                status_code=status.HTTP_201_CREATED,
                message="User registered successfully.",
            )

        except ValidationError as e:
            return APIResponse.error(
                code=e.code,
                message=e.message,
                details=e.details,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except ServiceError as e:
            return APIResponse.error(
                code=e.code,
                message=e.message,
                details=e.details,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error registering user: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to register user.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = (permissions.AllowAny,)

    @rate_limit(max_requests=50, time_window=3600)
    def post(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)

            if not serializer.is_valid():
                return APIResponse.error(
                    code="AUTHENTICATION_FAILED",
                    message="Invalid email or password.",
                    details=serializer.errors,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )

            return APIResponse.success(
                data=serializer.validated_data,
                status_code=status.HTTP_200_OK,
                message="Login successful.",
            )

        except Exception as e:
            logger.error(f"Error during login: {str(e)}")
            return APIResponse.error(
                code="AUTHENTICATION_FAILED",
                message="Invalid email or password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)

            if not serializer.is_valid():
                return APIResponse.error(
                    code="TOKEN_REFRESH_FAILED",
                    message="Invalid or expired refresh token.",
                    details=serializer.errors,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )

            return APIResponse.success(
                data=serializer.validated_data,
                status_code=status.HTTP_200_OK,
                message="Token refreshed successfully.",
            )

        except TokenError as e:
            logger.warning(f"Token error during refresh: {str(e)}")
            return APIResponse.error(
                code="TOKEN_REFRESH_FAILED",
                message="Invalid or expired refresh token.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception as e:
            logger.error(f"Error during token refresh: {str(e)}")
            return APIResponse.error(
                code="INTERNAL_ERROR",
                message="Failed to refresh token.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
