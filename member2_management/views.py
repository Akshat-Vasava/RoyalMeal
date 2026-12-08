from decimal import Decimal, InvalidOperation
from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from member1_customer.models import Order, OrderItem
from .models import Category, FoodItem, RestaurantProfile


def _staff_required(view_func):
    """Ensure the user is authenticated and has staff/manager privileges."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_staff:
            messages.error(request, 'Access denied. Staff or manager account required.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped


def _parse_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_decimal(value, default):
    try:
        parsed = Decimal(str(value).strip())
        return parsed if parsed >= 0 else default
    except (InvalidOperation, TypeError, ValueError):
        return default


def login_view(request):
    """Authenticate staff or manager users against auth_user."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_staff:
                login(request, user)
                return redirect(request.GET.get('next') or 'dashboard')
            error = 'Access denied. Staff or manager credentials required.'
        else:
            error = 'Invalid username or password.'

    return render(request, 'member2_management/login.html', {'error': error})


def logout_view(request):
    """Log out the current staff user and redirect to login."""
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


@_staff_required
def dashboard(request):
    """Render the Kitchen & Admin dashboard with live order and inventory counts."""
    total_dishes = FoodItem.objects.count()
    available_dishes = FoodItem.objects.filter(is_available=True).count()
    out_of_stock_dishes = total_dishes - available_dishes
    total_categories = Category.objects.count()

    active_kitchen_count = Order.objects.filter(
        status__in=['Placed', 'Confirmed', 'Preparing']
    ).count()
    out_for_delivery_count = Order.objects.filter(status='Out for Delivery').count()
    delivered_orders = Order.objects.filter(status='Delivered')
    delivered_count = delivered_orders.count()
    total_orders_count = Order.objects.count()
    total_cod_revenue = delivered_orders.aggregate(total=Sum('grand_total'))['total'] or Decimal('0.00')
    today_cod_revenue = (
        delivered_orders.filter(created_at__date=timezone.localdate())
        .aggregate(total=Sum('grand_total'))['total']
        or Decimal('0.00')
    )
    recent_orders = Order.objects.exclude(
        status__in=['Delivered', 'Cancelled']
    ).order_by('-created_at', '-id')[:10]

    context = {
        'total_dishes': total_dishes,
        'available_dishes': available_dishes,
        'out_of_stock_dishes': out_of_stock_dishes,
        'total_categories': total_categories,
        'active_kitchen_count': active_kitchen_count,
        'out_for_delivery_count': out_for_delivery_count,
        'delivered_count': delivered_count,
        'total_orders_count': total_orders_count,
        'total_cod_revenue': total_cod_revenue,
        'today_cod_revenue': today_cod_revenue,
        'recent_orders': recent_orders,
    }
    return render(request, 'member2_management/dashboard.html', context)


@_staff_required
def order_list(request):
    """Render and update the live customer orders view."""
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('status')
        valid_statuses = {choice[0] for choice in Order.STATUS_CHOICES}
        if order_id and new_status in valid_statuses:
            order = get_object_or_404(Order, pk=order_id)
            order.status = new_status
            if new_status == 'Delivered':
                order.payment_status = 'Collected'
            order.save()
            messages.success(request, f'Order #{order.order_number} updated to {new_status}.')
        return redirect('order_list')

    orders = Order.objects.all().order_by('-created_at', '-id')

    query = request.GET.get('q', '').strip()
    if query:
        orders = orders.filter(
            Q(order_number__icontains=query)
            | Q(customer_name__icontains=query)
            | Q(customer_phone__icontains=query)
        )

    status_map = {
        'placed': 'Placed',
        'confirmed': 'Confirmed',
        'preparing': 'Preparing',
        'out_for_delivery': 'Out for Delivery',
        'delivered': 'Delivered',
        'cancelled': 'Cancelled',
    }
    status_param = request.GET.get('status', '').strip().lower()
    if status_param in status_map:
        orders = orders.filter(status=status_map[status_param])

    return render(request, 'member2_management/order_list.html', {'orders': orders})


@_staff_required
def kot_print(request, order_number='COD-SAMPLE01'):
    """Render a printable Kitchen Order Ticket (KOT) and COD Customer Bill."""
    profile, _ = RestaurantProfile.objects.get_or_create(pk=1)
    order = Order.objects.filter(order_number=order_number).first()

    kot_items = []
    if order is not None:
        db_items = list(order.order_items.all())
        if db_items:
            for item in db_items:
                kot_items.append({
                    'name': item.food_name,
                    'quantity': item.quantity,
                    'price': item.price,
                    'subtotal': item.price * item.quantity,
                })
        elif order.items_summary:
            for part in order.items_summary.split(','):
                part = part.strip()
                if 'x ' in part:
                    qty_str, dish_name = part.split('x ', 1)
                    qty = _parse_int(qty_str.strip(), 1)
                    dish_name = dish_name.strip()
                else:
                    qty = 1
                    dish_name = part
                food_obj = FoodItem.objects.filter(name=dish_name).first()
                unit_price = food_obj.price if food_obj else Decimal('0.00')
                kot_items.append({
                    'name': dish_name,
                    'quantity': qty,
                    'price': unit_price,
                    'subtotal': unit_price * qty,
                })

    items_subtotal = sum((item['subtotal'] for item in kot_items), Decimal('0.00'))
    if order is not None:
        grand_total = order.grand_total
        delivery_fee = max(Decimal('0.00'), grand_total - items_subtotal) if items_subtotal > 0 else Decimal('0.00')
    else:
        delivery_fee = profile.delivery_fee
        grand_total = delivery_fee

    context = {
        'profile': profile,
        'order_number': order_number,
        'order': order,
        'kot_items': kot_items,
        'items_subtotal': items_subtotal,
        'delivery_fee': delivery_fee,
        'grand_total': grand_total,
    }
    return render(request, 'member2_management/kot_print.html', context)


@_staff_required
def menu_manage(request):
    """List and filter dishes from the FoodItem table."""
    items = FoodItem.objects.select_related('category').all()
    categories = Category.objects.all()

    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()
    stock = request.GET.get('stock', '').strip()

    if query:
        items = items.filter(Q(name__icontains=query) | Q(category__name__icontains=query))
    if category_id.isdigit():
        items = items.filter(category_id=int(category_id))
    if stock == 'available':
        items = items.filter(is_available=True)
    elif stock == 'out_of_stock':
        items = items.filter(is_available=False)

    context = {
        'items': items,
        'categories': categories,
    }
    return render(request, 'member2_management/menu_manage.html', context)


@_staff_required
def food_item_form(request, pk=None):
    """Create or update a FoodItem."""
    item = get_object_or_404(FoodItem, pk=pk) if pk else None
    categories = Category.objects.all()

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category_id = request.POST.get('category', '').strip()
        if not name or not category_id.isdigit():
            messages.error(request, 'Dish name and category are required.')
            return render(request, 'member2_management/food_item_form.html', {
                'item': item,
                'categories': categories,
            })

        category = get_object_or_404(Category, pk=int(category_id))
        price = _parse_decimal(request.POST.get('price'), Decimal('0.00'))
        prep_time = _parse_int(request.POST.get('prep_time'), 20)
        spice_level = request.POST.get('spice_level', 'Medium')
        image_url = request.POST.get('image_url', '').strip()
        is_veg = request.POST.get('is_veg') == 'on'
        is_available = request.POST.get('in_stock') == 'on'

        if item:
            item.category = category
            item.name = name
            item.price = price
            item.preparation_time = prep_time
            item.spice_level = spice_level
            item.image_url = image_url
            item.is_veg = is_veg
            item.is_available = is_available
            item.save()
            messages.success(request, f'Dish "{item.name}" updated.')
        else:
            item = FoodItem.objects.create(
                category=category,
                name=name,
                price=price,
                preparation_time=prep_time,
                spice_level=spice_level,
                image_url=image_url,
                is_veg=is_veg,
                is_available=is_available,
            )
            messages.success(request, f'Dish "{item.name}" added to menu.')
        return redirect('menu_manage')

    return render(request, 'member2_management/food_item_form.html', {
        'item': item,
        'categories': categories,
    })


@_staff_required
def food_item_toggle_stock(request, pk):
    """Toggle availability of a FoodItem."""
    if request.method == 'POST':
        item = get_object_or_404(FoodItem, pk=pk)
        item.is_available = not item.is_available
        item.save(update_fields=['is_available'])
        status_label = 'In Stock' if item.is_available else 'Out of Stock'
        messages.success(request, f'"{item.name}" marked as {status_label}.')
    return redirect('menu_manage')


@_staff_required
def food_item_delete(request, pk):
    """Delete a FoodItem."""
    if request.method == 'POST':
        item = get_object_or_404(FoodItem, pk=pk)
        name = item.name
        item.delete()
        messages.success(request, f'Dish "{name}" deleted.')
    return redirect('menu_manage')


@_staff_required
def category_manage(request):
    """List all cuisine categories with dish counts."""
    categories = Category.objects.annotate(dishes_count=Count('food_items'))
    return render(request, 'member2_management/category_manage.html', {
        'categories': categories,
    })


@_staff_required
def category_form(request, pk=None):
    """Create or update a cuisine Category."""
    category = get_object_or_404(Category, pk=pk) if pk else None

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, 'Category name is required.')
            return render(request, 'member2_management/category_form.html', {'category': category})

        icon = request.POST.get('icon_class', '').strip() or 'fa-utensils'
        display_order = _parse_int(request.POST.get('display_order'), 1)
        is_active = request.POST.get('is_active') == 'on'

        try:
            if category:
                category.name = name
                category.icon = icon
                category.display_order = display_order
                category.is_active = is_active
                category.save()
                messages.success(request, f'Category "{category.name}" updated.')
            else:
                category = Category.objects.create(
                    name=name,
                    icon=icon,
                    display_order=display_order,
                    is_active=is_active,
                )
                messages.success(request, f'Category "{category.name}" created.')
            return redirect('category_manage')
        except IntegrityError:
            messages.error(request, f'A category named "{name}" already exists.')

    return render(request, 'member2_management/category_form.html', {'category': category})


@_staff_required
def category_delete(request, pk):
    """Delete a cuisine Category."""
    if request.method == 'POST':
        category = get_object_or_404(Category, pk=pk)
        name = category.name
        category.delete()
        messages.success(request, f'Category "{name}" deleted.')
    return redirect('category_manage')


@_staff_required
def sales_report(request):
    """Render the COD sales report with live revenue and top 10 dishes."""
    delivered_orders = Order.objects.filter(status='Delivered')
    all_time_revenue = delivered_orders.aggregate(total=Sum('grand_total'))['total'] or Decimal('0.00')
    today_collections = (
        delivered_orders.filter(created_at__date=timezone.localdate())
        .aggregate(total=Sum('grand_total'))['total']
        or Decimal('0.00')
    )
    delivered_count = delivered_orders.count()
    cancelled_count = Order.objects.filter(status='Cancelled').count()

    line_total_expr = ExpressionWrapper(
        F('price') * F('quantity'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    top_dishes = list(
        OrderItem.objects.filter(order__status='Delivered')
        .values('food_name')
        .annotate(
            total_qty=Sum('quantity'),
            total_revenue=Sum(line_total_expr),
        )
        .order_by('-total_qty', '-total_revenue')[:10]
    )

    context = {
        'all_time_revenue': all_time_revenue,
        'today_collections': today_collections,
        'delivered_count': delivered_count,
        'cancelled_count': cancelled_count,
        'top_dishes': top_dishes,
    }
    return render(request, 'member2_management/sales_report.html', context)


@_staff_required
def restaurant_settings(request):
    """Load and update the singleton RestaurantProfile configuration."""
    profile, _ = RestaurantProfile.objects.get_or_create(pk=1)

    if request.method == 'POST':
        profile.restaurant_name = request.POST.get('restaurant_name', '').strip() or profile.restaurant_name
        profile.contact_phone = request.POST.get('contact_phone', '').strip() or profile.contact_phone
        profile.tagline = request.POST.get('tagline', '').strip()
        profile.contact_email = request.POST.get('contact_email', '').strip()
        profile.opening_hours = request.POST.get('opening_hours', '').strip() or profile.opening_hours
        profile.address = request.POST.get('address', '').strip() or profile.address
        profile.delivery_fee = _parse_decimal(request.POST.get('delivery_fee'), profile.delivery_fee)
        profile.free_delivery_threshold = _parse_decimal(
            request.POST.get('free_delivery_threshold'),
            profile.free_delivery_threshold,
        )
        profile.cod_note = request.POST.get('cod_note', '').strip()
        profile.accepting_orders = request.POST.get('accepting_orders') == 'on'
        profile.save()
        messages.success(request, 'Restaurant configuration saved.')
        return redirect('restaurant_settings')

    return render(request, 'member2_management/restaurant_settings.html', {'profile': profile})
