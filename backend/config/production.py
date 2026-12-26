import os
from django.core.exceptions import ImproperlyConfigured
from .settings import *

DEBUG = False

required_variables = [
    "DJANGO_SECRET_KEY",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_HOST",
    "DB_PORT",
]

missing = [
    key for key in required_variables
    if not os.getenv(key)
]

if missing:
    raise ImproperlyConfigured(
        "Missing environment variables: " + ", ".join(missing)
    )

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# Database
if DATABASES["default"]["ENGINE"] != "django.db.backends.mysql":
    raise ImproperlyConfigured("Production requires MySQL.")

DATABASES["default"]["CONN_MAX_AGE"] = 0

# Allowed hosts
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]

railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN")

if railway_domain:
    ALLOWED_HOSTS.append(railway_domain)

ALLOWED_HOSTS.append("healthcheck.railway.app")

# CORS configuration
CORS_ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

# Static files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MIDDLEWARE = [
    MIDDLEWARE[0],
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:]
]

# Security configuration
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https"
)

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]

CSRF_TRUSTED_ORIGINS = (
    [f"https://{railway_domain}"]
    if railway_domain else []
)

# Production API renderer
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer"
    ],
}