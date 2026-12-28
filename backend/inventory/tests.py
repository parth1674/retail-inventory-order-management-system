from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from .models import Category, Product, Customer, Stock, Order, StockMovement

class RetailAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.manager = User.objects.create_user("manager", password="test-pass", is_staff=True)
        self.shopper = User.objects.create_user("shopper", password="test-pass")
        self.other = User.objects.create_user("other", password="test-pass")
        self.customer = Customer.objects.create(user=self.shopper, name="Shopper", email="shopper@example.test")
        self.other_customer = Customer.objects.create(user=self.other, name="Other", email="other@example.test")
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(category=self.category, name="Mouse", sku="M-1", price=Decimal("500.00"))
        self.stock = Stock.objects.create(product=self.product, quantity=5, reorder_level=2)
        self.client.force_authenticate(self.manager)
    def order(self, qty=2, customer=None):
        return self.client.post("/api/orders/", {"customer_id": (customer or self.customer).pk,
            "items": [{"product_id": self.product.pk, "quantity": qty}]}, format="json")
    def test_login(self):
        self.client.force_authenticate(None)
        r=self.client.post("/api/auth/login/",{"username":"manager","password":"test-pass"},format="json")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data["user"]["role"],"manager")
        self.assertTrue(Token.objects.filter(user=self.manager).exists())
    def test_unauthenticated(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/products/").status_code,401)
    def test_product_create_stock(self):
        r=self.client.post("/api/products/",{"sku":"K-1","name":"Keyboard","category":self.category.pk,
            "price":"1000.00","initial_stock":8},format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["quantity"],8)
        self.assertEqual(StockMovement.objects.get(stock__product__sku="K-1").delta,8)
    def test_duplicate_sku(self):
        r=self.client.post("/api/products/",{"sku":"m-1","name":"Duplicate","category":self.category.pk,"price":"100"},format="json")
        self.assertEqual(r.status_code,400)
    def test_duplicate_email(self):
        r=self.client.post("/api/customers/",{"name":"Duplicate","email":"SHOPPER@example.test"},format="json")
        self.assertEqual(r.status_code,400)
    def test_order_stock_total(self):
        r=self.order()
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["total"], "1000.00")
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity,3)
        self.assertEqual(StockMovement.objects.get().delta,-2)
    def test_insufficient_stock(self):
        self.assertEqual(self.order(6).status_code,400)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity,5)
        self.assertEqual(Order.objects.count(),0)
    def test_multi_line_rollback(self):
        p=Product.objects.create(category=self.category,name="Keyboard",sku="KEY",price=100)
        Stock.objects.create(product=p,quantity=1)
        r=self.client.post("/api/orders/",{"customer_id":self.customer.pk,"items":[
            {"product_id":self.product.pk,"quantity":2},{"product_id":p.pk,"quantity":2}]},format="json")
        self.assertEqual(r.status_code,400)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity,5)
        self.assertFalse(Order.objects.exists())
    def test_repeated_line(self):
        r=self.client.post("/api/orders/",{"customer_id":self.customer.pk,"items":[
            {"product_id":self.product.pk,"quantity":1},{"product_id":self.product.pk,"quantity":1}]},format="json")
        self.assertEqual(r.status_code,400)
    def test_cancel_restock_once(self):
        oid=self.order().data["id"]
        for _ in range(2):
            r=self.client.patch(f"/api/orders/{oid}/status/",{"status":"CANCELLED"},format="json")
            self.assertEqual(r.status_code,200)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity,5)
        self.assertEqual(StockMovement.objects.filter(kind="CANCEL").count(),1)
    def test_invalid_status(self):
        oid=self.order().data["id"]
        self.assertEqual(self.client.patch(f"/api/orders/{oid}/status/",{"status":"COMPLETED"},format="json").status_code,400)
    def test_adjust_validation(self):
        r=self.client.post(f"/api/stock/{self.stock.pk}/adjust/",{"delta":-6,"note":"Count"},format="json")
        self.assertEqual(r.status_code,400)
        r=self.client.post(f"/api/stock/{self.stock.pk}/adjust/",{"delta":3,"note":"Restock"},format="json")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data["quantity"],8)
    def test_customer_permission_and_own_orders(self):
        self.order(customer=self.other_customer)
        self.client.force_authenticate(self.shopper)
        self.assertEqual(self.client.get("/api/stock/").status_code,403)
        self.assertEqual(self.client.get("/api/customers/").status_code,403)
        self.assertEqual(self.client.get("/api/orders/").data,[])
        self.assertEqual(self.order(customer=self.other_customer).status_code,403)
        self.assertEqual(self.order().status_code,201)
        self.assertEqual(len(self.client.get("/api/orders/").data),1)
        self.assertEqual(self.client.post("/api/products/",{},format="json").status_code,403)
    def test_archive_keeps_history(self):
        self.order()
        self.assertEqual(self.client.delete(f"/api/products/{self.product.pk}/").status_code,204)
        self.product.refresh_from_db()
        self.assertFalse(self.product.active)
        self.assertEqual(Order.objects.get().items.count(),1)
        self.assertEqual(self.order().status_code,400)
    def test_dashboard(self):
        self.order()
        r=self.client.get("/api/dashboard/")
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.data["stock_units"],3)
        self.assertEqual(r.data["orders"],1)
        self.assertEqual(len(r.data["series"]),7)
    def test_search(self):
        self.assertEqual(len(self.client.get("/api/products/?search=mouse").data),1)
        self.assertEqual(len(self.client.get("/api/products/?search=keyboard").data),0)


class CustomerRegistrationTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = "/api/auth/register/"
        self.payload = {
            "name": "Demo Shopper",
            "username": "new-shopper",
            "email": "new-shopper@example.test",
            "password": "Demo-River!7392",
        }

    def register(self, **overrides):
        return self.client.post(self.url, {**self.payload, **overrides}, format="json")

    def test_registration_creates_linked_customer_with_hashed_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("password", response.data)
        user = get_user_model().objects.get(username="new-shopper")
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertNotEqual(user.password, self.payload["password"])
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(Customer.objects.get(user=user).email, self.payload["email"])

    def test_registration_then_login_and_order_isolation(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(username="second-shopper", email="second@example.test").status_code, 201)
        category = Category.objects.create(name="Test category")
        product = Product.objects.create(category=category, name="Test product", sku="REG-1", price=Decimal("25.00"))
        stock = Stock.objects.create(product=product, quantity=5, reorder_level=1)
        manager = get_user_model().objects.create_user("registration-manager", password="test-pass", is_staff=True)
        login = self.client.post("/api/auth/login/", {
            "username": self.payload["username"], "password": self.payload["password"],
        }, format="json")
        self.assertEqual(login.status_code, 200, login.data)
        self.assertEqual(login.data["user"]["role"], "customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + login.data["token"])
        self.assertEqual(self.client.get("/api/orders/").data, [])
        r = self.client.post("/api/orders/", {"items": [{"product_id": product.pk, "quantity": 2}]}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, 3)
        self.assertEqual(Order.objects.get(pk=r.data["id"]).customer.user.username, self.payload["username"])
        self.assertEqual(self.client.get("/api/stock/").status_code, 403)
        self.assertEqual(self.client.get("/api/customers/").status_code, 403)
        self.assertEqual(self.client.post("/api/products/", {}, format="json").status_code, 403)
        self.client.credentials()
        second = get_user_model().objects.get(username="second-shopper")
        self.client.force_authenticate(second)
        self.assertEqual(self.client.get("/api/orders/").data, [])
        self.assertEqual(self.client.get(f"/api/orders/{r.data['id']}/").status_code, 404)
        self.client.force_authenticate(manager)
        self.assertEqual(len(self.client.get("/api/orders/").data), 1)
        self.assertEqual(len(self.client.get("/api/customers/").data), 2)

    def test_duplicate_username_case_insensitive(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(username="NEW-SHOPPER", email="other@example.test").status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_existing_customer_email_cannot_be_claimed(self):
        Customer.objects.create(name="Existing", email="existing@example.test")
        self.assertEqual(self.register(email="EXISTING@example.test").status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_duplicate_registration_email(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(username="other-shopper", email="NEW-SHOPPER@example.test").status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(Customer.objects.count(), 1)

    def test_weak_password_and_invalid_email_rejected(self):
        self.assertEqual(self.register(password="123456789012").status_code, 400)
        self.assertEqual(self.register(email="not-an-email").status_code, 400)
        self.assertEqual(self.register(username="bad username").status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_registration_cannot_escalate_privileges(self):
        response = self.register(is_staff=True, is_superuser=True, role="manager")
        self.assertEqual(response.status_code, 201, response.data)
        user = get_user_model().objects.get(username=self.payload["username"])
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_atomic_rollback_if_customer_creation_fails(self):
        from django.db import IntegrityError
        from unittest.mock import patch
        with patch("inventory.serializers.Customer.objects.create", side_effect=IntegrityError("duplicate")):
            self.assertEqual(self.register().status_code, 400)
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(Customer.objects.exists())

    def test_registration_rate_limit(self):
        for _ in range(10):
            self.assertEqual(self.register(password="bad").status_code, 400)
        self.assertEqual(self.register().status_code, 429)
