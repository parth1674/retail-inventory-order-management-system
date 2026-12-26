from pathlib import Path
from django.urls import path, re_path
from django.views.static import serve
from .urls import urlpatterns as base_patterns
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
urlpatterns = [
    *base_patterns,
    path("", serve, {"path": "index.html", "document_root": DIST}),
    re_path(r"^assets/(?P<path>.*)$", serve, {"document_root": DIST / "assets"}),
]
