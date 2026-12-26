import os
from django.conf import settings
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from inventory.models import Category, Product, Customer, Stock, Order, StockMovement
from inventory.services import record_movement, create_order, change_order_status

class Command(BaseCommand):
    help = "Create fictional demo data and two demonstration accounts in an empty database."

    @transaction.atomic
    def handle(self, *args, **options):
        if Product.objects.exists() or Order.objects.exists() or Customer.objects.exists():
            raise CommandError("Database already contains retail data. Seed only an empty database.")
        User = get_user_model()
        if User.objects.filter(username__in=["manager", "customer"]).exists():
            raise CommandError("Demo usernames already exist.")
        if settings.DEBUG:
            manager_password = "RetailDemo123!"
            customer_password = "RetailDemo123!"
        else:
            manager_password = os.getenv("DEMO_MANAGER_PASSWORD")
            customer_password = os.getenv("DEMO_CUSTOMER_PASSWORD")

            if (
                not manager_password
                or not customer_password
                or min(len(manager_password), len(customer_password)) < 16
                or manager_password == customer_password
                or "RetailDemo123!" in (
                    manager_password, customer_password
                )
            ):
                raise CommandError(
                    "Configure distinct strong production demo passwords."
                )

        User.objects.create_user(
            "manager",
            password=manager_password,
            first_name="Store",
            last_name="Manager",
            is_staff=True
        )

        shopper = User.objects.create_user(
            "customer",
            password=customer_password,
            first_name="Aarav",
            last_name="Sharma"
        )
        categories = {name: Category.objects.get_or_create(name=name)[0] for name in ["Electronics", "Accessories", "Home & Living", "Office", "Lifestyle"]}
        rows = [
            ("EL-1001", "Wireless Headphones", "Electronics", "2499", 43, 10),
            ("EL-1002", "Portable Bluetooth Speaker", "Electronics", "1899", 33, 10),
            ("EL-1003", "Smart Watch", "Electronics", "3999", 32, 10),
            ("AC-2001", "USB-C Charging Cable", "Accessories", "399", 98, 15),
            ("AC-2002", "Wireless Mouse", "Accessories", "899", 49, 10),
            ("AC-2003", "Laptop Stand", "Accessories", "1499", 8, 10),
            ("AC-2004", "Laptop Sleeve", "Accessories", "799", 22, 10),
            ("HO-3001", "Ceramic Coffee Mug", "Home & Living", "349", 70, 10),
            ("HO-3002", "Desk Lamp", "Home & Living", "1299", 6, 10),
            ("OF-4001", "A5 Notebook", "Office", "249", 80, 15),
            ("OF-4002", "Desk Organizer", "Office", "649", 18, 10),
            ("LI-5001", "Water Bottle", "Lifestyle", "599", 37, 10),
            ("LI-5002", "Canvas Tote Bag", "Lifestyle", "449", 0, 10),
        ]
        products = []
        for sku, name, category, price, qty, level in rows:
            p = Product.objects.create(sku=sku, name=name, category=categories[category], price=Decimal(price))
            s = Stock.objects.create(product=p, quantity=qty, reorder_level=level)
            record_movement(s, qty, StockMovement.Kind.INITIAL, "Demo opening balance")
            products.append(p)
        customers = [
            Customer.objects.create(user=shopper, name="Aarav Sharma", email="aarav@example.test", city="Hyderabad", phone="9000000001"),
            Customer.objects.create(name="Meera Iyer", email="meera@example.test", city="Bengaluru", phone="9000000002"),
            Customer.objects.create(name="Rohan Patel", email="rohan@example.test", city="Mumbai", phone="9000000003"),
            Customer.objects.create(name="Ananya Rao", email="ananya@example.test", city="Pune", phone="9000000004"),
            Customer.objects.create(name="Vikram Singh", email="vikram@example.test", city="Delhi", phone="9000000005"),
        ]
        examples = [
            (6, 0, [(0,2),(3,2)], "COMPLETED"), (6, 1, [(7,3)], "COMPLETED"),
            (5, 2, [(2,1),(4,2)], "COMPLETED"), (5, 1, [(1,1)], "CANCELLED"),
            (4, 3, [(11,3),(9,4)], "COMPLETED"), (4, 0, [(0,1)], "COMPLETED"),
            (3, 2, [(2,2),(3,3)], "COMPLETED"),
            (2, 4, [(4,2),(6,2)], "COMPLETED"), (2, 3, [(1,2)], "COMPLETED"),
            (1, 1, [(0,2),(5,1)], "CONFIRMED"), (1, 0, [(10,2)], "COMPLETED"),
            (0, 2, [(2,1),(11,2)], "PENDING"), (0, 3, [(8,1),(9,2)], "CONFIRMED"),
            (0, 4, [(0,1),(3,2)], "PENDING"),
        ]
        now = timezone.now()
        for day, customer, lines, state in examples:
            o = create_order(customers[customer], [{"product_id":products[i].id, "quantity":q} for i,q in lines])
            if state == "COMPLETED":
                change_order_status(o.pk, "CONFIRMED")
            if state != "PENDING":
                change_order_status(o.pk, state)
            date = now - timedelta(days=day, minutes=len(examples)-o.pk if o.pk <= len(examples) else 0)
            Order.objects.filter(pk=o.pk).update(created_at=date)
        self.stdout.write(self.style.SUCCESS("Demo accounts and data seeded successfully"))
