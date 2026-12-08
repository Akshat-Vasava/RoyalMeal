from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/kot/', views.kot_print, name='kot_print'),
    path('orders/kot/<str:order_number>/', views.kot_print, name='kot_print_order'),
    path('menu/', views.menu_manage, name='menu_manage'),
    path('menu/food-item-form/', views.food_item_form, name='food_item_form'),
    path('menu/food-item-form/<int:pk>/', views.food_item_form, name='food_item_edit'),
    path('menu/toggle-stock/<int:pk>/', views.food_item_toggle_stock, name='food_item_toggle_stock'),
    path('menu/delete/<int:pk>/', views.food_item_delete, name='food_item_delete'),
    path('categories/', views.category_manage, name='category_manage'),
    path('categories/category-form/', views.category_form, name='category_form'),
    path('categories/category-form/<int:pk>/', views.category_form, name='category_edit'),
    path('categories/delete/<int:pk>/', views.category_delete, name='category_delete'),
    path('sales-report/', views.sales_report, name='sales_report'),
    path('settings/', views.restaurant_settings, name='restaurant_settings'),
]
