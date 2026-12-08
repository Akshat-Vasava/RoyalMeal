from django.contrib import admin
from .models import Category, FoodItem, RestaurantProfile


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'display_order', 'is_active')
    list_editable = ('display_order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'spice_level', 'is_veg', 'is_available')
    list_filter = ('category', 'is_veg', 'is_available', 'spice_level')
    search_fields = ('name',)


@admin.register(RestaurantProfile)
class RestaurantProfileAdmin(admin.ModelAdmin):
    list_display = ('restaurant_name', 'contact_phone', 'delivery_fee', 'accepting_orders')
