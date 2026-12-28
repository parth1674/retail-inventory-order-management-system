from datetime import datetime, time, timedelta
from decimal import Decimal
from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum, F, Q, DecimalField, ExpressionWrapper
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, mixins, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission, IsAuthenticated, AllowAny, SAFE_METHODS, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from .models import Category, Product, Stock, Customer, Order, OrderItem, StockMovement
from .serializers import *
from .services import adjust_stock, create_order, change_order_status

class ManagerOrRead(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.method in SAFE_METHODS or request.user.is_staff)

class LoginThrottle(AnonRateThrottle):
    scope = "login"
    rate = "20/min"


class RegistrationThrottle(AnonRateThrottle):
    scope = "registration"
    rate = "10/hour"

def profile(user):
    return {"username": user.username, "name": user.get_full_name() or user.username,
            "role": "manager" if user.is_staff else "customer"}

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login(request):
    user = authenticate(username=request.data.get("username"), password=request.data.get("password"))
    if user is None or not user.is_active:
        return Response({"detail": "Invalid username or password."}, status=400)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": profile(user)})

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([RegistrationThrottle])
def register(request):
    serializer = CustomerRegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        user = serializer.save()
    except IntegrityError as exc:
        # The serializer's atomic transaction has already rolled back.
        raise ValidationError({"detail": "Username or email is unavailable."}) from exc
    return Response({"message": "Account created. Sign in to continue.", "username": user.username},
                    status=status.HTTP_201_CREATED)


@api_view(["GET"])
def me(request):
    return Response(profile(request.user))

@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok", "service": "retail-inventory"})

class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    queryset = Category.objects.all()
    permission_classes = [ManagerOrRead]
    def destroy(self, request, *args, **kwargs):
        try: return super().destroy(request, *args, **kwargs)
        except ProtectedError: raise ValidationError({"detail": "Category has products and cannot be deleted."})

class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [ManagerOrRead]
    def get_queryset(self):
        qs = Product.objects.select_related("category", "stock")
        if not self.request.user.is_staff: qs = qs.filter(active=True)
        term = self.request.query_params.get("search", "").strip()
        if term: qs = qs.filter(Q(name__icontains=term) | Q(sku__icontains=term))
        category = self.request.query_params.get("category")
        if category and category.isdigit(): qs = qs.filter(category_id=category)
        return qs
    def perform_create(self, serializer):
        try:
            with transaction.atomic(): serializer.save()
        except IntegrityError: raise ValidationError({"sku": "SKU already exists or data violates a constraint."})
    def perform_update(self, serializer):
        try:
            with transaction.atomic(): serializer.save()
        except IntegrityError: raise ValidationError({"sku": "SKU already exists or data violates a constraint."})
    def destroy(self, request, *args, **kwargs):
        # Archive rather than physically removing product or historical order lines.
        product = self.get_object()
        product.active = False
        product.save(update_fields=["active", "updated_at"])
        return Response(status=204)

class StockViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StockSerializer
    permission_classes = [IsAdminUser]
    def get_queryset(self):
        qs = Stock.objects.select_related("product", "product__category").order_by("product__name")
        state = self.request.query_params.get("state")
        if state == "low": qs = qs.filter(quantity__lte=F("reorder_level"), quantity__gt=0, product__active=True)
        if state == "out": qs = qs.filter(quantity=0, product__active=True)
        return qs
    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        s = StockAdjustSerializer(data=request.data); s.is_valid(raise_exception=True)
        stock = adjust_stock(self.get_object().pk, **s.validated_data)
        return Response(StockSerializer(stock).data)
    @action(detail=True, methods=["patch"])
    def threshold(self, request, pk=None):
        s = LevelSerializer(data=request.data); s.is_valid(raise_exception=True)
        stock = self.get_object()
        stock.reorder_level = s.validated_data["reorder_level"]
        stock.save(update_fields=["reorder_level", "updated_at"])
        return Response(StockSerializer(stock).data)

class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAdminUser]
    queryset = Customer.objects.annotate(order_count=Count("orders"))
    def destroy(self, request, *args, **kwargs):
        try: return super().destroy(request, *args, **kwargs)
        except ProtectedError: raise ValidationError({"detail": "Customer has orders and cannot be deleted."})
    def perform_create(self, serializer):
        try:
            with transaction.atomic(): serializer.save()
        except IntegrityError: raise ValidationError({"email": "Email already exists."})
    def perform_update(self, serializer):
        try:
            with transaction.atomic(): serializer.save()
        except IntegrityError: raise ValidationError({"email": "Email already exists."})

class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    def get_queryset(self):
        qs = Order.objects.select_related("customer").prefetch_related("items__product")
        if not self.request.user.is_staff: qs = qs.filter(customer__user=self.request.user)
        state = self.request.query_params.get("status")
        if state: qs = qs.filter(status=state)
        return qs
    def create(self, request, *args, **kwargs):
        s = OrderInput(data=request.data); s.is_valid(raise_exception=True)
        data = s.validated_data
        if request.user.is_staff:
            if "customer_id" not in data: raise ValidationError({"customer_id": "Select a customer."})
            customer = get_object_or_404(Customer, pk=data["customer_id"])
        else:
            customer = get_object_or_404(Customer, user=request.user)
            if "customer_id" in data and data["customer_id"] != customer.id:
                raise PermissionDenied("You may only place your own orders.")
        order = create_order(customer, data["items"])
        return Response(OrderSerializer(order).data, status=201)
    @action(detail=True, methods=["patch"], permission_classes=[IsAdminUser])
    def status(self, request, pk=None):
        s = StatusInput(data=request.data); s.is_valid(raise_exception=True)
        order = change_order_status(self.get_object().pk, s.validated_data["status"])
        return Response(OrderSerializer(order).data)

class MovementViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = MovementSerializer
    queryset = StockMovement.objects.select_related("stock__product", "order")
    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        if request.query_params.get("stock", "").isdigit(): qs = qs.filter(stock_id=request.query_params["stock"])
        return Response(self.get_serializer(qs[:100], many=True).data)

@api_view(["GET"])
@permission_classes([IsAdminUser])
def dashboard(request):
    today = timezone.localdate()
    start = today - timedelta(days=6)
    stock = Stock.objects.filter(product__active=True)
    valid_orders = Order.objects.exclude(status=Order.Status.CANCELLED)
    revenue_expr = ExpressionWrapper(F("unit_price") * F("quantity"), output_field=DecimalField(max_digits=15, decimal_places=2))
    # Aggregate seven date buckets in one query using timezone-aware bounds.
    # Avoid database-specific timezone conversion tables.
    dates = [start + timedelta(days=i) for i in range(7)]
    bounds = [timezone.make_aware(datetime.combine(d, time.min)) for d in dates + [today + timedelta(days=1)]]
    series = valid_orders.filter(created_at__gte=bounds[0], created_at__lt=bounds[-1]).aggregate(**{
        f"d{i}": Sum("total", filter=Q(created_at__gte=bounds[i], created_at__lt=bounds[i+1]))
        for i in range(7)
    })
    top = OrderItem.objects.exclude(order__status=Order.Status.CANCELLED).values("product_id", "product__name", "product__sku").annotate(
        units=Sum("quantity"), sales=Sum(revenue_expr)).order_by("-units")[:5]
    states = {r["status"]: r["count"] for r in Order.objects.values("status").annotate(count=Count("id"))}
    return Response({
        "products": Product.objects.filter(active=True).count(),
        "stock_units": stock.aggregate(n=Sum("quantity"))["n"] or 0,
        "stock_value": stock.aggregate(n=Sum(ExpressionWrapper(F("quantity")*F("product__price"), output_field=DecimalField(max_digits=15,decimal_places=2))))["n"] or 0,
        "orders": Order.objects.count(),
        "sales": valid_orders.aggregate(n=Sum("total"))["n"] or 0,
        "low_stock": stock.filter(quantity__lte=F("reorder_level")).count(),
        "customers": Customer.objects.count(),
        "series": [{"date": (start+timedelta(days=i)).isoformat(), "sales": series.get(f"d{i}") or 0} for i in range(7)],
        "status_counts": states,
        "recent_orders": OrderSerializer(Order.objects.select_related("customer").prefetch_related("items__product")[:5], many=True).data,
        "alerts": StockSerializer(stock.filter(quantity__lte=F("reorder_level")).select_related("product__category").order_by("quantity")[:6], many=True).data,
        "top_products": list(top),
    })
