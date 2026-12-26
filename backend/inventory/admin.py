from django.contrib import admin
from .models import Category, Product, Stock, Customer, Order, OrderItem, StockMovement
# Business operations intentionally go through the API/services; keep admin records read-only.
class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
for model in (Category, Product, Stock, Customer, Order, OrderItem, StockMovement):
    admin.site.register(model, ReadOnlyAdmin)
