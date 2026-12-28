from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
router = DefaultRouter()
router.register("categories", views.CategoryViewSet)
router.register("products", views.ProductViewSet, basename="products")
router.register("stock", views.StockViewSet, basename="stock")
router.register("customers", views.CustomerViewSet)
router.register("orders", views.OrderViewSet, basename="orders")
router.register("movements", views.MovementViewSet)
urlpatterns = [
    path("health/", views.health), path("auth/login/", views.login), path("auth/register/", views.register), path("auth/me/", views.me),
    path("auth/logout/", views.logout), path("dashboard/", views.dashboard), path("", include(router.urls)),
]
