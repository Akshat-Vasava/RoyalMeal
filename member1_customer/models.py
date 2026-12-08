from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class CustomerProfile(models.Model):
    """Extended customer profile storing delivery contact and address details."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, default='City Centre')
    pincode = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Cart(models.Model):
    """Shopping cart associated with a customer (or guest)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='carts',
    )

    def __str__(self):
        owner = self.user.username if self.user else 'Guest'
        return f"Cart #{self.pk} ({owner})"


class CartItem(models.Model):
    """Line item inside a shopping cart referencing a menu food item."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items',
    )
    food_item = models.ForeignKey(
        'member2_management.FoodItem',
        on_delete=models.CASCADE,
        related_name='cart_items',
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    def __str__(self):
        return f"{self.quantity} x {self.food_item}"


class Order(models.Model):
    """Cash on Delivery (COD) customer order with live kitchen tracking status."""

    STATUS_CHOICES = [
        ('Placed', 'Placed'),
        ('Confirmed', 'Confirmed'),
        ('Preparing', 'Preparing'),
        ('Out for Delivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Collected', 'Collected'),
    ]

    order_number = models.CharField(max_length=30, unique=True)
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=15)
    delivery_address = models.TextField()
    order_notes = models.TextField(blank=True)
    payment_method = models.CharField(
        max_length=50,
        default='Cash on Delivery (COD)',
    )
    payment_status = models.CharField(
        max_length=30,
        choices=PAYMENT_STATUS_CHOICES,
        default='Pending',
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='Placed',
    )
    grand_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    items_summary = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.order_number} ({self.status})"


class OrderItem(models.Model):
    """Individual dish line item belonging to a placed Order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_items',
    )
    food_item = models.ForeignKey(
        'member2_management.FoodItem',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    food_name = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    def __str__(self):
        return f"{self.quantity}x {self.food_name} ({self.order.order_number})"
