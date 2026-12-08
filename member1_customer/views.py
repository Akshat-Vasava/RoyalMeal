from decimal import Decimal
import uuid

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from member2_management.models import Category, FoodItem, RestaurantProfile
from .models import Cart, CartItem, CustomerProfile, Order, OrderItem


def home(request):
    food_items = (
        FoodItem.objects.filter(is_available=True, category__is_active=True)
        .select_related('category')
        .order_by('-id')[:6]
    )
    return render(
        request,
        'member1_customer/home.html',
        {'food_items': food_items},
    )


def menu(request):
    categories = Category.objects.filter(is_active=True).order_by('display_order', 'name')
    food_items = (
        FoodItem.objects.filter(is_available=True, category__is_active=True)
        .select_related('category')
        .order_by('name')
    )
    return render(
        request,
        'member1_customer/menu.html',
        {
            'categories': categories,
            'food_items': food_items,
        },
    )


def food_detalis(request):
    item = FoodItem.objects.select_related('category').filter(is_available=True).first()
    if item:
        return redirect('food_detail', item_id=item.id)
    return redirect('menu')


def food_detail(request, item_id):
    item = get_object_or_404(FoodItem.objects.select_related('category'), id=item_id)
    return render(
        request,
        'member1_customer/food_detail.html',
        {'item': item},
    )
    
def _get_cart_summary(user):
    """Return cart object, items with line_total, and delivery/total breakdown."""
    cart_obj, _ = Cart.objects.get_or_create(user=user)
    cart_items = list(
        cart_obj.items.select_related('food_item', 'food_item__category').all()
    )
    subtotal = Decimal('0.00')
    for item in cart_items:
        item.line_total = item.food_item.price * item.quantity
        subtotal += item.line_total

    profile = RestaurantProfile.objects.first()
    delivery_fee = profile.delivery_fee if profile else Decimal('30.00')
    free_threshold = profile.free_delivery_threshold if profile else Decimal('300.00')

    is_free_delivery = subtotal > 0 and subtotal >= free_threshold
    delivery_charge = Decimal('0.00') if (is_free_delivery or subtotal == 0) else delivery_fee
    grand_total = subtotal + delivery_charge
    amount_remaining = max(Decimal('0.00'), free_threshold - subtotal)

    return {
        'cart_obj': cart_obj,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'delivery_charge': delivery_charge,
        'free_threshold': free_threshold,
        'is_free_delivery': is_free_delivery,
        'amount_remaining': amount_remaining,
        'grand_total': grand_total,
    }


def cart(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to view your cart.')
        return redirect('login_view')

    summary = _get_cart_summary(request.user)
    return render(request, 'member1_customer/cart.html', summary)


def add_to_cart(request, item_id):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to add items to your cart.')
        return redirect('login_view')

    if request.method == 'POST':
        food_item = get_object_or_404(FoodItem, id=item_id, is_available=True)
        try:
            qty = max(1, int(request.POST.get('quantity', 1)))
        except (TypeError, ValueError):
            qty = 1
        cart_obj, _ = Cart.objects.get_or_create(user=request.user)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart_obj,
            food_item=food_item,
            defaults={'quantity': qty},
        )
        if not created:
            cart_item.quantity += qty
            cart_item.save()
        messages.success(request, f'{food_item.name} added to your cart.')

    return redirect('cart')


def update_cart_item(request, item_id):
    if not request.user.is_authenticated:
        return redirect('login_view')

    if request.method == 'POST':
        cart_item = get_object_or_404(
            CartItem,
            id=item_id,
            cart__user=request.user,
        )
        action = request.POST.get('action')
        if action == 'increase':
            cart_item.quantity += 1
            cart_item.save()
        elif action == 'decrease':
            if cart_item.quantity > 1:
                cart_item.quantity -= 1
                cart_item.save()
            else:
                cart_item.delete()
        elif action == 'remove':
            cart_item.delete()

    return redirect('cart')


def clear_cart(request):
    if not request.user.is_authenticated:
        return redirect('login_view')

    if request.method == 'POST':
        cart_obj = Cart.objects.filter(user=request.user).first()
        if cart_obj:
            cart_obj.items.all().delete()
        messages.info(request, 'Your cart has been cleared.')

    return redirect('cart')
    
def checkout(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to place your Cash on Delivery order.')
        return redirect('login_view')

    summary = _get_cart_summary(request.user)
    if not summary['cart_items']:
        messages.info(request, 'Your cart is empty. Add some dishes first!')
        return redirect('menu')

    customer_profile = getattr(request.user, 'profile', None)
    initial_name = request.user.get_full_name() or request.user.username
    initial_phone = customer_profile.phone if customer_profile else ''
    initial_address = customer_profile.address if customer_profile else ''
    initial_email = request.user.email or ''

    error = None
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        delivery_address = request.POST.get('delivery_address', '').strip()
        order_notes = request.POST.get('order_notes', '').strip()

        if not customer_name or not customer_phone or not delivery_address:
            error = 'Please fill in your full name, mobile number, and delivery address.'
        else:
            order_number = f"COD-{uuid.uuid4().hex[:6].upper()}"
            items_summary = ', '.join(
                f"{item.quantity}x {item.food_item.name}"
                for item in summary['cart_items']
            )
            order = Order.objects.create(
                order_number=order_number,
                user=request.user,
                customer_name=customer_name,
                customer_phone=customer_phone,
                delivery_address=delivery_address,
                order_notes=order_notes,
                payment_method='Cash on Delivery (COD)',
                payment_status='Pending',
                status='Placed',
                grand_total=summary['grand_total'],
                items_summary=items_summary,
            )
            for cart_item in summary['cart_items']:
                OrderItem.objects.create(
                    order=order,
                    food_item=cart_item.food_item,
                    food_name=cart_item.food_item.name,
                    price=cart_item.food_item.price,
                    quantity=cart_item.quantity,
                )
            summary['cart_obj'].items.all().delete()
            return redirect('order_confirmation', order_number=order_number)

        initial_name = customer_name
        initial_phone = customer_phone
        initial_address = delivery_address

    context = {
        **summary,
        'error': error,
        'initial_name': initial_name,
        'initial_phone': initial_phone,
        'initial_address': initial_address,
        'initial_email': initial_email,
    }
    return render(request, 'member1_customer/checkout.html', context)


def order_confirmation(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(
        request,
        'member1_customer/order_confirmation.html',
        {'order': order},
    )


TRACKING_STAGES = [
    ('Placed', 'Order Placed', 'fa-receipt'),
    ('Confirmed', 'Confirmed by Kitchen', 'fa-clipboard-check'),
    ('Preparing', 'Preparing Food', 'fa-fire-burner'),
    ('Out for Delivery', 'Out for Delivery', 'fa-motorcycle'),
    ('Delivered', 'Delivered', 'fa-house-circle-check'),
]


def track_order_lookup(request):
    order_number = request.GET.get('order_number', '').strip().upper()
    if order_number:
        if Order.objects.filter(order_number=order_number).exists():
            return redirect('track_order', order_number=order_number)
        messages.error(request, f'No order found with code "{order_number}".')

    recent_orders = []
    if request.user.is_authenticated:
        recent_orders = Order.objects.filter(user=request.user).order_by('-created_at', '-id')[:5]

    return render(
        request,
        'member1_customer/track_order.html',
        {
            'order': None,
            'recent_orders': recent_orders,
        },
    )


def track_order(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('order_items'),
        order_number=order_number.upper(),
    )
    stage_keys = [stage[0] for stage in TRACKING_STAGES]
    current_index = stage_keys.index(order.status) if order.status in stage_keys else -1

    steps = []
    for idx, (key, label, icon) in enumerate(TRACKING_STAGES):
        steps.append({
            'key': key,
            'label': label,
            'icon': icon,
            'is_done': current_index >= 0 and idx < current_index,
            'is_active': current_index == idx,
        })

    return render(
        request,
        'member1_customer/track_order.html',
        {
            'order': order,
            'steps': steps,
            'is_cancelled': order.status == 'Cancelled',
            'order_items': order.order_items.all(),
        },
    )


def track_order_status(request, order_number):
    order = get_object_or_404(Order, order_number=order_number.upper())
    return JsonResponse({
        'order_number': order.order_number,
        'status': order.status,
        'payment_status': order.payment_status,
    })
    
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(request.GET.get('next') or 'home')
        error = 'Invalid username or password.'

    return render(request, 'member1_customer/login.html', {'error': error})


def register(request):
    if request.user.is_authenticated:
        return redirect('home')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        mobile = request.POST.get('mobile', '').strip()
        city = request.POST.get('city', '').strip() or 'City Centre'
        address = request.POST.get('address', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        if not username or not password or not mobile or not address:
            error = 'Please fill in all required fields.'
        elif password != confirm_password:
            error = 'Password and Confirm Password do not match.'
        elif User.objects.filter(username=username).exists():
            error = 'Username already exists. Please choose another.'
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
            )
            CustomerProfile.objects.create(
                user=user,
                phone=mobile,
                address=address,
                city=city,
                pincode=pincode,
            )
            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login_view')

    return render(request, 'member1_customer/register.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('home')
    
def profile(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to view your profile.')
        return redirect('login_view')

    customer_profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('mobile', '').strip()
        city = request.POST.get('city', '').strip() or 'City Centre'
        address = request.POST.get('address', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        request.user.first_name = first_name
        request.user.email = email
        request.user.save()

        customer_profile.phone = phone
        customer_profile.city = city
        customer_profile.address = address
        customer_profile.pincode = pincode
        customer_profile.save()

        messages.success(request, 'Profile details saved successfully!')
        return redirect('profile')

    recent_orders = Order.objects.filter(user=request.user).order_by('-created_at', '-id')[:5]

    return render(
        request,
        'member1_customer/profile.html',
        {
            'customer_profile': customer_profile,
            'recent_orders': recent_orders,
        },
    )


def my_orders(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to view your orders.')
        return redirect('login_view')

    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related('order_items')
        .order_by('-created_at', '-id')
    )
    return render(
        request,
        'member1_customer/my_orders.html',
        {'orders': orders},
    )


