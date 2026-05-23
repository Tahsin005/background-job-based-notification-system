# Background Job-Based Notification System

A Django REST Framework application that provides a scalable notification system using Celery for background job processing. This system enables asynchronous delivery of notifications with retry logic, status tracking, and scheduling capabilities.

## Features

- **Asynchronous Notifications**: Process notifications in the background using Celery workers
- **Scheduled Delivery**: Schedule notifications for specific times
- **Status Tracking**: Track notification status through multiple states (PENDING, SCHEDULED, PROCESSING, SENT, FAILED, PERM_FAILED)
- **Automatic Retry Logic**: Automatically retry failed notifications up to 3 times with error tracking
- **User Authentication**: JWT-based authentication for secure API access
- **REST API**: Comprehensive REST API for notification management
- **Rate Limiting**: Built-in rate limiting for API endpoints
- **Pagination**: Paginated responses for notification lists
- **Docker Support**: Fully containerized with Docker Compose for easy deployment

## Technology Stack

- **Django 6.0.5**: Web framework
- **Django REST Framework 3.17.1**: REST API framework
- **Celery 5.6.3**: Distributed task queue
- **Redis 7**: Message broker and caching
- **PostgreSQL 17**: Database
- **docker-compose**: Container orchestration
- **djangorestframework-simplejwt**: JWT authentication

## Project Structure

```
├── config/                    # Django configuration
│   ├── settings.py           # Project settings
│   ├── celery.py            # Celery configuration
│   ├── urls.py              # URL routing
│   ├── asgi.py              # ASGI configuration
│   └── utils/               # Utility modules
│       ├── decorators.py    # Custom decorators (rate limiting, etc.)
│       ├── exceptions.py    # Custom exceptions
│       ├── response.py      # API response formatting
│       ├── validators.py    # Input validators
│       └── middleware.py    # Custom middleware
├── notifications/            # Notification app
│   ├── models.py            # Notification model
│   ├── tasks.py             # Celery tasks
│   ├── views.py             # API views
│   ├── serializers.py       # DRF serializers
│   ├── services/
│   │   └── notification_service.py  # Business logic
│   └── migrations/          # Database migrations
├── users/                    # User management app
│   ├── models.py            # Custom User model
│   ├── views.py             # User API views
│   ├── services/
│   │   └── user_service.py  # User business logic
│   └── migrations/          # Database migrations
├── docker-compose.yml        # Docker compose configuration
├── Dockerfile               # Container image definition
├── manage.py                # Django CLI
├── requirements.txt         # Python dependencies
└── logs/                    # Application logs
```

## Setup and Installation

### Prerequisites

- Python 3.9+
- Docker and Docker Compose (for containerized setup)
- PostgreSQL 17 (or use Docker)
- Redis 7 (or use Docker)

### Using Docker Compose (Recommended)

1. **Clone the repository**:
   ```bash
   git clone git@github.com:Tahsin005/background-job-based-notification-system.git
   cd background-job-based-notification-system
   ```

2. **Create a `.env` file** with the following variables:
   ```env
   DEBUG=True
   SECRET_KEY=your-secret-key-here
   ALLOWED_HOSTS=localhost,127.0.0.1
   
   # Database
   POSTGRES_DB=notif_db
   POSTGRES_USER=notif_user
   POSTGRES_PASSWORD=notif_pass
   DATABASE_URL=postgresql://notif_user:notif_pass@db:5432/notif_db
   
   # Redis
   REDIS_URL=redis://redis:6379/0
   
   # Celery
   CELERY_BROKER_URL=redis://redis:6379/0
   CELERY_RESULT_BACKEND=redis://redis:6379/0
   ```

3. **Build and start the containers**:
   ```bash
   docker-compose up -d
   ```

4. **Create a superuser** (for admin access):
   ```bash
   docker-compose exec api python manage.py createsuperuser
   ```

5. **Access the application**:
   - API: http://localhost:8000
   - Admin: http://localhost:8000/admin

## API Endpoints

### Authentication

- `POST /api/users/login/` - Obtain JWT tokens
- `POST /api/users/refresh/` - Refresh access token
- `POST /api/users/register/` - Register new user

### Notifications

- `GET /api/notifications/` - List user notifications
  - Query parameters: `limit`, `offset`, `status`
  - Example: `/api/notifications/?limit=20&offset=0&status=SENT`

- `POST /api/notifications/` - Create a new notification
  - Request body:
    ```json
    {
      "title": "Notification Title",
      "message": "Notification message content",
      "scheduled_time": "2026-05-24T10:00:00Z"
    }
    ```

- `GET /api/notifications/{id}/` - Get notification details
- `PATCH /api/notifications/{id}/` - Update notification
- `DELETE /api/notifications/{id}/` - Delete notification

## Notification States

Notifications go through the following states:

- **PENDING**: Notification created but not yet scheduled
- **SCHEDULED**: Notification scheduled for future delivery
- **PROCESSING**: Currently being processed by Celery worker
- **SENT**: Successfully delivered
- **FAILED**: Delivery failed but can be retried
- **PERM_FAILED**: Permanently failed after max retries exceeded

## Background Tasks

### send_notification

Celery task that handles notification delivery.

**Features**:
- Automatic retry on failure (max 3 times)
- Error detail tracking
- Status state machine management
- Prevents duplicate processing

**Triggered by**:
- Scheduled notifications reaching their scheduled time
- Manual retry of failed notifications

## Configuration

### Celery Settings

The Celery configuration is defined in `config/settings.py`:

```python
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
CELERY_ACCEPT_CONTENT = ['application/json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
```

### Database

Uses PostgreSQL for persistence. Connection string configured via `DATABASE_URL` environment variable.

### Redis

Used as Celery broker and for caching. Configure via `REDIS_URL` environment variable.

## Development

### Running Tests

```bash
python manage.py test
```

### Code Quality

This project uses Django's built-in tools for code quality:

```bash
python manage.py check  # Check project configuration
```

### Logging

Logs are stored in the `logs/` directory. Configure logging in `config/settings.py` and `config/utils/logging.py`.

## Error Handling

The application includes custom exception handling:

- `NotificationServiceError`: Service-level errors
- `UserUnauthorizedError`: Authentication/authorization errors
- `ValidationError`: Request validation errors

All errors are formatted consistently in API responses with appropriate HTTP status codes.

## Rate Limiting

API endpoints are protected with rate limiting via the `@rate_limit` decorator. Configure rate limits in `config/utils/decorators.py`.

## Security Features

- JWT-based authentication
- CORS support configured via `django-cors-headers`
- CSRF protection
- SQL injection prevention (via Django ORM)
- Environment variable-based secret management

### Database Connection Issues

1. Verify PostgreSQL is running and accessible
2. Check `DATABASE_URL` environment variable
3. Run migrations: `python manage.py migrate`

### Redis Connection Issues

1. Verify Redis is running on the configured host/port
2. Check `REDIS_URL` environment variable
3. Test connection: `redis-cli ping`

## Performance Optimization

- Use pagination for large result sets
- Index frequently filtered fields (status, scheduled_time)
- Monitor Celery worker concurrency
- Configure Redis persistence based on requirements
