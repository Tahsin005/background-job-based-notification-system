from typing import Any, Dict, Optional, List
from rest_framework.response import Response
from rest_framework import status

class APIResponse:
    @staticmethod
    def success(
        data: Any = None,
        status_code: int = status.HTTP_200_OK,
        message: Optional[str] = None,
    ) -> Response:
        response_data = {
            "success": True,
            "data": data,
        }
        if message:
            response_data["message"] = message

        return Response(response_data, status=status_code)

    @staticmethod
    def paginated(
        data: List[Any],
        total: int,
        limit: int,
        offset: int,
        status_code: int = status.HTTP_200_OK,
    ) -> Response:
        pages = (total + limit - 1) // limit if limit > 0 else 1

        response_data = {
            "success": True,
            "data": data,
            "meta": {
                "pagination": {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "pages": pages,
                }
            },
        }

        return Response(response_data, status=status_code)

    @staticmethod
    def error(
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Optional[Dict[str, Any]] = None,
    ) -> Response:
        response_data = {
            "success": False,
            "error": {
                "code": code,
                "message": message,
            },
        }

        if details:
            response_data["error"]["details"] = details

        return Response(response_data, status=status_code)
