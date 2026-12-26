"""Optional local-only integrated demo settings. Never deploy this module."""
from .settings import *
ROOT_URLCONF = "config.preview_urls"
ALLOWED_HOSTS = ["*"]
DEBUG = True
