from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('menu/', views.menu, name='menu'),
    path('food_detalis/', views.food_detalis, name='food_detalis'),
    path('food/<int:item_id>/', views.food_detail, name='food_detail'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-confirmation/<str:order_number>/', views.order_confirmation, name='order_confirmation'),
    path('track/', views.track_order_lookup, name='track_order_lookup'),
    path('track/<str:order_number>/', views.track_order, name='track_order'),
    path('track/<str:order_number>/status/', views.track_order_status, name='track_order_status'),
    path('login/', views.login_view, name='login_view'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='customer_logout'),
    path('profile/', views.profile, name='profile'),
    path('orders/', views.my_orders, name='my_orders'),
]