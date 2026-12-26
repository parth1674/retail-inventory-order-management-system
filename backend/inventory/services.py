"""Transactional business logic. Views validate and delegate here."""
from decimal import Decimal
from django.db import transaction
from rest_framework.exceptions import ValidationError
from .models import Product, Stock, Order, OrderItem, StockMovement

def record_movement(stock, delta, kind, note="", order=None):
    StockMovement.objects.create(stock=stock, delta=delta, balance=stock.quantity,
                                 kind=kind, note=note, order=order)

@transaction.atomic
def adjust_stock(stock_id, delta, note):
    stock = Stock.objects.select_for_update().get(pk=stock_id)
    if stock.quantity + delta < 0:
        raise ValidationError({"delta": "Adjustment cannot make stock negative."})
    stock.quantity += delta
    stock.save(update_fields=["quantity", "updated_at"])
    record_movement(stock, delta, StockMovement.Kind.ADJUST, note)
    return stock

@transaction.atomic
def create_order(customer, lines):
    product_ids = [line["product_id"] for line in lines]
    if len(set(product_ids)) != len(product_ids):
        raise ValidationError({"items": "Each product must appear only once."})
    if not lines:
        raise ValidationError({"items": "Add at least one product."})
    # Lock only stock rows, in stable primary-key order, to serialize concurrent stock changes.
    stocks = {s.product_id: s for s in Stock.objects.select_for_update().filter(
        product_id__in=product_ids).order_by("pk")}
    products = Product.objects.in_bulk(product_ids)
    total = Decimal("0.00")
    for line in lines:
        pid, qty = line["product_id"], line["quantity"]
        product, stock = products.get(pid), stocks.get(pid)
        if not product or not stock or not product.active:
            raise ValidationError({"items": f"Product {pid} is unavailable."})
        if qty <= 0 or qty > stock.quantity:
            raise ValidationError({"items": f"Only {stock.quantity} units of {product.name} available."})
        total += product.price * qty
    if total > Decimal("9999999999999.99"):
        raise ValidationError({"items": "Order total exceeds the supported limit."})
    order = Order.objects.create(customer=customer, total=total)
    for line in lines:
        pid, qty = line["product_id"], line["quantity"]
        product, stock = products[pid], stocks[pid]
        OrderItem.objects.create(order=order, product=product, quantity=qty, unit_price=product.price)
        stock.quantity -= qty
        stock.save(update_fields=["quantity", "updated_at"])
        record_movement(stock, -qty, StockMovement.Kind.ORDER, order.number, order)
    return order

@transaction.atomic
def change_order_status(order_id, status):
    order = Order.objects.select_for_update().get(pk=order_id)
    allowed = {
        Order.Status.PENDING: [Order.Status.CONFIRMED, Order.Status.CANCELLED],
        Order.Status.CONFIRMED: [Order.Status.COMPLETED, Order.Status.CANCELLED],
        Order.Status.COMPLETED: [],
        Order.Status.CANCELLED: [],
    }
    if status == order.status:
        return order
    if status not in allowed[order.status]:
        raise ValidationError({"status": "This status transition is not allowed."})
    if status == Order.Status.CANCELLED:
        lines = list(order.items.all())
        ids = [line.product_id for line in lines]
        stocks = {s.product_id: s for s in Stock.objects.select_for_update().filter(
            product_id__in=ids).order_by("pk")}
        for line in lines:
            stock = stocks[line.product_id]
            stock.quantity += line.quantity
            stock.save(update_fields=["quantity", "updated_at"])
            record_movement(stock, line.quantity, StockMovement.Kind.CANCEL, order.number, order)
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    return order
