from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Cuisine category for organizing menu items."""

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=50, default='fa-utensils')
    is_active = models.BooleanField(default=True)
    display_order = models.IntegerField(default=1)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class FoodItem(models.Model):
    """Menu dish belonging to a cuisine category."""

    SPICE_LEVEL_CHOICES = [
        ('Mild', 'Mild'),
        ('Medium', 'Medium'),
        ('Spicy', 'Spicy'),
        ('Extra Spicy', 'Extra Spicy'),
    ]

    id = models.BigAutoField(primary_key=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='food_items',
    )
    name = models.CharField(max_length=150)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    is_veg = models.BooleanField(default=True)
    is_available = models.BooleanField(default=True)
    preparation_time = models.IntegerField(default=20)
    spice_level = models.CharField(
        max_length=20,
        choices=SPICE_LEVEL_CHOICES,
        default='Medium',
    )
    image_url = models.URLField(max_length=500, blank=True, default='')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class RestaurantProfile(models.Model):
    """Restaurant contact details, delivery configuration, and COD messaging."""

    id = models.BigAutoField(primary_key=True)
    restaurant_name = models.CharField(max_length=150, default='The Royal Meal')
    contact_phone = models.CharField(max_length=20, default='+91 7016403826')
    tagline = models.CharField(
        max_length=255,
        blank=True,
        default='Handcrafted Recipes & Authentic Dining Delivered Hot to Your Door',
    )
    contact_email = models.EmailField(blank=True, default='contact@royalMeal.com')
    opening_hours = models.CharField(
        max_length=120,
        default='11:00 AM - 11:00 PM (Monday - Sunday)',
    )
    address = models.TextField(
        default='102 Gourmet Boulevard, Food Street, City Centre',
    )
    delivery_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=30.00,
        validators=[MinValueValidator(0)],
    )
    free_delivery_threshold = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=300.00,
        validators=[MinValueValidator(0)],
    )
    cod_note = models.CharField(
        max_length=255,
        blank=True,
        default='Pay with Cash or UPI QR Code directly to our delivery executive when food arrives at your door!',
    )
    accepting_orders = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Restaurant Profile'

    def __str__(self):
        return self.restaurant_name
