from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from .models import Category, Product, Stock, Customer, Order, OrderItem, StockMovement
from .services import record_movement
from decimal import Decimal

class CustomerRegistrationSerializer(serializers.Serializer):
    """Public signup always creates a non-privileged user and linked customer."""
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField(max_length=254)
    username = serializers.RegexField(
        regex=r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,149}$",
        max_length=150,
        error_messages={"invalid": "Use 3–150 letters, numbers, dots, underscores or hyphens, starting with a letter or number."},
    )
    password = serializers.CharField(
        write_only=True, min_length=12, max_length=128,
        trim_whitespace=False, style={"input_type": "password"},
    )

    def validate_username(self, value):
        username = value.lower()
        if get_user_model().objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError("This username is unavailable.")
        return username

    def validate_email(self, value):
        email = value.lower()
        if (Customer.objects.filter(email__iexact=email).exists()
                or get_user_model().objects.filter(email__iexact=email).exists()):
            raise serializers.ValidationError("This email is unavailable.")
        return email

    def validate(self, attrs):
        first_name, _, last_name = attrs["name"].partition(" ")
        candidate = get_user_model()(
            username=attrs["username"], email=attrs["email"],
            first_name=first_name, last_name=last_name,
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        first_name, _, last_name = validated_data["name"].partition(" ")
        user = get_user_model().objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=first_name,
            last_name=last_name,
            is_staff=False,
            is_superuser=False,
        )
        Customer.objects.create(
            user=user, name=validated_data["name"], email=validated_data["email"],
        )
        return user


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    quantity = serializers.IntegerField(source="stock.quantity", read_only=True)
    reorder_level = serializers.IntegerField(source="stock.reorder_level", read_only=True)
    stock_id = serializers.IntegerField(source="stock.id", read_only=True)
    initial_stock = serializers.IntegerField(write_only=True, required=False, min_value=0, max_value=1000000)
    initial_reorder_level = serializers.IntegerField(write_only=True, required=False, min_value=0, max_value=1000000)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.00"))
    class Meta:
        model = Product
        fields = ["id", "sku", "name", "category", "category_name", "price", "description",
                  "active", "quantity", "reorder_level", "stock_id", "initial_stock", "initial_reorder_level"]
    def validate_sku(self, value):
        value = value.strip().upper()
        qs = Product.objects.filter(sku=value)
        if self.instance: qs = qs.exclude(pk=self.instance.pk)
        if qs.exists(): raise serializers.ValidationError("This SKU already exists.")
        return value
    @transaction.atomic
    def create(self, validated_data):
        qty = validated_data.pop("initial_stock", 0)
        level = validated_data.pop("initial_reorder_level", 10)
        product = Product.objects.create(**validated_data)
        stock = Stock.objects.create(product=product, quantity=qty, reorder_level=level)
        record_movement(stock, qty, StockMovement.Kind.INITIAL, "Product created")
        return product
    def update(self, instance, validated_data):
        validated_data.pop("initial_stock", None)
        validated_data.pop("initial_reorder_level", None)
        return super().update(instance, validated_data)

class StockSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    sku = serializers.CharField(source="product.sku", read_only=True)
    category_name = serializers.CharField(source="product.category.name", read_only=True)
    price = serializers.DecimalField(source="product.price", max_digits=12, decimal_places=2, read_only=True)
    active = serializers.BooleanField(source="product.active", read_only=True)
    class Meta:
        model = Stock
        fields = ["id", "product", "product_name", "sku", "category_name", "price", "active",
                  "quantity", "reorder_level", "updated_at"]
        read_only_fields = fields

class StockAdjustSerializer(serializers.Serializer):
    delta = serializers.IntegerField(min_value=-1000000, max_value=1000000)
    note = serializers.CharField(max_length=200)
    def validate_delta(self, value):
        if value == 0: raise serializers.ValidationError("Enter a non-zero adjustment.")
        return value

class LevelSerializer(serializers.Serializer):
    reorder_level = serializers.IntegerField(min_value=0, max_value=1000000)

class CustomerSerializer(serializers.ModelSerializer):
    order_count = serializers.IntegerField(read_only=True, default=0)
    class Meta:
        model = Customer
        fields = ["id", "name", "email", "phone", "city", "order_count", "created_at"]
    def validate_email(self, value):
        value = value.lower()
        qs = Customer.objects.filter(email__iexact=value)
        if self.instance: qs = qs.exclude(pk=self.instance.pk)
        if qs.exists(): raise serializers.ValidationError("A customer already uses this email.")
        return value

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    sku = serializers.CharField(source="product.sku", read_only=True)
    subtotal = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "sku", "quantity", "unit_price", "subtotal"]

class OrderSerializer(serializers.ModelSerializer):
    number = serializers.CharField(read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_email = serializers.CharField(source="customer.email", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    class Meta:
        model = Order
        fields = ["id", "number", "customer", "customer_name", "customer_email", "status", "total", "items", "created_at", "updated_at"]

class OrderLineInput(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)

class OrderInput(serializers.Serializer):
    customer_id = serializers.IntegerField(min_value=1, required=False)
    items = OrderLineInput(many=True, allow_empty=False, max_length=50)

class StatusInput(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)

class MovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="stock.product.name", read_only=True)
    sku = serializers.CharField(source="stock.product.sku", read_only=True)
    class Meta:
        model = StockMovement
        fields = ["id", "stock", "product_name", "sku", "order", "delta", "balance", "kind", "note", "created_at"]
