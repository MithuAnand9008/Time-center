import logging
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import (
    Category,
    Product,
    CustomerProfile,
    Cart,
    CartItem,
    Wishlist,
    Order,
    OrderItem,
    Payment,
    Address,
)

logger = logging.getLogger(__name__)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_user_cart(user):
    cart, created = Cart.objects.get_or_create(user=user)
    return cart


def get_user_wishlist(user):
    wishlist, created = Wishlist.objects.get_or_create(user=user)
    return wishlist


COUNTRIES = {
    'IN': 'India',
    'GB': 'United Kingdom',
    'US': 'United States',
    'AE': 'United Arab Emirates',
    'SG': 'Singapore',
    'CH': 'Switzerland',
    'AU': 'Australia',
}

STATES = {
    'MH': 'Maharashtra',
    'DL': 'Delhi',
    'KA': 'Karnataka',
    'LDN': 'Greater London',
    'NY': 'New York',
    'DU': 'Dubai',
}


# ==========================================
# HOME PAGE
# ==========================================

def start(request):
    return render(request, 'index.html')


def index(request):
    featured_products = Product.objects.filter(
        is_available=True,
        is_featured=True
    ).order_by('-created_at')[:8]

    latest_products = Product.objects.filter(
        is_available=True
    ).order_by('-created_at')[:8]

    categories = Category.objects.filter(is_active=True)

    return render(request, 'index.html', {
        'featured_products': featured_products,
        'latest_products': latest_products,
        'categories': categories,
    })


# ==========================================
# STATIC PAGES
# ==========================================

def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if not all([name, email, message]):
            messages.error(request, 'Please fill in all required fields.')
        else:
            try:
                send_mail(
                    subject or f'Contact message from {name}',
                    f'Name: {name}\nEmail: {email}\n\n{message}',
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.CONTACT_EMAIL],
                    fail_silently=False,
                )
                messages.success(request, 'Your message has been sent.')
                return redirect('contact')
            except Exception:
                logger.exception('Contact form email failed')
                messages.error(request, 'Unable to send your message.')

    return render(request, 'contact.html')


def error(request):
    return render(request, 'error.html')


def page_404(request):
    return render(request, '404.html', status=404)


# ==========================================
# PRODUCTS
# ==========================================

def product_list(request):
    products = Product.objects.filter(
        is_available=True
    ).select_related('category')

    # Category filter
    category = request.GET.get('category')

    if category:
        products = products.filter(
            category__name__iexact=category
        )

    # Search filter
    search = request.GET.get('search', '').strip()

    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(brand__icontains=search) |
            Q(description__icontains=search)
        )

    # Sorting
    sort = request.GET.get('sort')

    if sort == 'name_asc':
        products = products.order_by('name')
    elif sort == 'name_desc':
        products = products.order_by('-name')
    elif sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    return render(request, 'product-list.html', {
        'products': products
    })


def product_detail(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_available=True
    )

    related_products = Product.objects.filter(
        category=product.category,
        is_available=True
    ).exclude(id=product.id)[:4]

    return render(request, 'product.html', {
        'product': product,
        'related_products': related_products,
    })


def product(request):
    return render(request, 'product.html')


def single_product(request):
    product = Product.objects.filter(is_available=True).first()

    if not product:
        messages.error(request, "No products are available yet.")
        return redirect('product-list')

    related_products = Product.objects.filter(
        is_available=True
    ).exclude(id=product.id)[:4]

    return render(request, 'single-product.html', {
        'product': product,
        'related_products': related_products,
    })


def category_products(request, slug):
    category = get_object_or_404(
        Category,
        slug=slug,
        is_active=True
    )

    products = Product.objects.filter(
        category=category,
        is_available=True
    )

    return render(request, 'product-list.html', {
        'category': category,
        'products': products,
    })


# ==========================================
# REGISTRATION
# ==========================================

def register(request):
    if request.user.is_authenticated:
        return redirect('index')

    if request.method == 'POST':
        firstname = request.POST.get('firstname', '').strip()
        lastname = request.POST.get('lastname', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('telephone', '').strip()
        fax = request.POST.get('fax', '').strip()

        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm', '')

        company = request.POST.get('company', '').strip()
        address_1 = request.POST.get('address_1', '').strip()
        address_2 = request.POST.get('address_2', '').strip()
        city = request.POST.get('city', '').strip()
        postcode = request.POST.get('postcode', '').strip()
        country_id = request.POST.get('country_id', '')
        zone_id = request.POST.get('zone_id', '')

        newsletter = request.POST.get('newsletter', '0') == '1'

        if not all([firstname, lastname, email, password, confirm]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('register')

        if password != confirm:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        try:
            validate_password(password)
        except ValidationError as password_errors:
            for password_error in password_errors.messages:
                messages.error(request, password_error)
            return redirect('register')

        if request.POST.get('agree') != '1':
            messages.error(request, 'Please accept the Privacy Policy.')
            return redirect('register')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'This email is already registered.')
            return redirect('register')

        country = COUNTRIES.get(country_id, country_id)
        state = STATES.get(zone_id, zone_id)

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=firstname,
                    last_name=lastname,
                )

                CustomerProfile.objects.create(
                    user=user,
                    full_name=f'{firstname} {lastname}',
                    firstname=firstname,
                    lastname=lastname,
                    email=email,
                    phone=phone,
                    telephone=phone,
                    fax=fax,
                    company=company,
                    address_1=address_1,
                    address_2=address_2,
                    city=city,
                    postcode=postcode,
                    country=country,
                    state=state,
                    newsletter=newsletter,
                )

                # get_or_create avoids a crash if a signal already made them.
                Cart.objects.get_or_create(user=user)
                Wishlist.objects.get_or_create(user=user)

            messages.success(request, 'Registration successful. Please log in.')
            return redirect('login')

        except Exception as register_error:
            # The full error goes to the terminal where runserver is running.
            logger.exception('Registration failed')

            if settings.DEBUG:
                messages.error(
                    request,
                    f'Registration failed: {register_error}'
                )
            else:
                messages.error(
                    request,
                    'Registration failed. Please try again.'
                )
            return redirect('register')

    return render(request, 'register.html')


# ==========================================
# LOGIN AND LOGOUT
# ==========================================

def customer_login(request):
    if request.user.is_authenticated:
        return redirect('index')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        try:
            user_obj = User.objects.get(email__iexact=email)
            user = authenticate(
                request,
                username=user_obj.username,
                password=password
            )
        except User.DoesNotExist:
            user = None
        except User.MultipleObjectsReturned:
            user = None

        if user is not None and user.is_active:
            auth_login(request, user)
            messages.success(request, 'Welcome back!')

            next_url = request.GET.get('next')

            if next_url and next_url.startswith('/'):
                return redirect(next_url)

            return redirect('index')

        messages.error(request, 'Invalid email or password.')

    return render(request, 'login.html')


@login_required(login_url='login')
def customer_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have logged out successfully.')
        return redirect('index')

    return redirect('index')


# Keep this view name if your URL uses user_login.
def user_login(request):
    return customer_login(request)


# ==========================================
# CUSTOMER PROFILE
# ==========================================

@login_required(login_url='login')
def profile(request):
    customer_profile, created = CustomerProfile.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': request.user.get_full_name() or request.user.username
        }
    )

    if request.method == 'POST':
        customer_profile.full_name = request.POST.get(
            'full_name',
            customer_profile.full_name
        )
        customer_profile.phone = request.POST.get(
            'phone',
            customer_profile.phone
        )

        if request.FILES.get('profile_image'):
            customer_profile.profile_image = request.FILES['profile_image']

        customer_profile.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect('profile')

    return render(request, 'profile.html', {
        'profile': customer_profile
    })


# ==========================================
# CART
# ==========================================

@login_required(login_url='login')
def cart(request):
    user_cart = get_user_cart(request.user)
    cart_items = user_cart.items.select_related('product').all()

    return render(request, 'cart.html', {
        'cart': user_cart,
        'cart_items': cart_items,
        'total_price': user_cart.total_price,
        'total_items': user_cart.total_items,
    })


@login_required(login_url='login')
@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    if product.stock < quantity:
        messages.error(request, 'Not enough stock available.')
        return redirect('product', slug=product.slug)

    user_cart = get_user_cart(request.user)

    cart_item, created = CartItem.objects.get_or_create(
        cart=user_cart,
        product=product,
        defaults={'quantity': quantity}
    )

    if not created:
        new_quantity = cart_item.quantity + quantity

        if new_quantity > product.stock:
            messages.error(request, 'Not enough stock available.')
            return redirect('cart')

        cart_item.quantity = new_quantity
        cart_item.save()

    messages.success(request, 'Product added to your bag successfully!')
    return redirect('cart')


@login_required(login_url='login')
@require_POST
def update_cart(request, item_id):
    user_cart = get_user_cart(request.user)

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=user_cart
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        cart_item.delete()
        messages.success(request, 'Product removed from cart.')
    elif quantity > cart_item.product.stock:
        messages.error(request, 'Not enough stock available.')
    else:
        cart_item.quantity = quantity
        cart_item.save()
        messages.success(request, 'Cart updated.')

    return redirect('cart')


@login_required(login_url='login')
@require_POST
def remove_from_cart(request, item_id):
    user_cart = get_user_cart(request.user)

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=user_cart
    )

    cart_item.delete()
    messages.success(request, 'Product removed from cart.')
    return redirect('cart')


# ==========================================
# WISHLIST
# ==========================================

@login_required(login_url='login')
def wishlist(request):
    user_wishlist = get_user_wishlist(request.user)

    products = user_wishlist.products.filter(is_available=True)

    return render(request, 'wishlist.html', {
        'wishlist': user_wishlist,
        'products': products,
    })


@login_required(login_url='login')
@require_POST
def add_to_wishlist(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True
    )

    user_wishlist = get_user_wishlist(request.user)
    user_wishlist.products.add(product)

    messages.success(request, 'Product added to wishlist.')
    return redirect('wishlist')


@login_required(login_url='login')
@require_POST
def remove_from_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    user_wishlist = get_user_wishlist(request.user)
    user_wishlist.products.remove(product)

    messages.success(request, 'Product removed from wishlist.')
    return redirect('wishlist')


# ==========================================
# CHECKOUT
# ==========================================

@login_required(login_url='login')
def checkout(request):

    user_cart = get_user_cart(request.user)

    cart_items = list(
        user_cart.items.select_related('product').all()
    )

    if not cart_items:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')

    if request.method == 'POST':

        firstname = request.POST.get('firstname', '').strip()
        lastname = request.POST.get('lastname', '').strip()
        full_name = f'{firstname} {lastname}'.strip()

        email = request.POST.get('email', '').strip()
        phone = request.POST.get('telephone', '').strip()

        address_text = request.POST.get('address_1', '').strip()
        city = request.POST.get('city', '').strip()
        postal_code = request.POST.get('postcode', '').strip()

        country = COUNTRIES.get(request.POST.get('country_id', ''), '')
        state = STATES.get(request.POST.get('zone_id', ''), '')

        selected_payment = request.POST.get('payment_method', 'cod')

        if selected_payment == 'cod':
            payment_method = Order.PaymentMethod.COD
        elif selected_payment in ['card', 'upi']:
            payment_method = Order.PaymentMethod.ONLINE
        else:
            messages.error(
                request,
                'Please select a valid payment method.'
            )
            return redirect('checkout')

        if not all([
            firstname,
            lastname,
            email,
            phone,
            address_text,
            city,
            postal_code,
            country,
            state,
        ]):
            messages.error(
                request,
                'Please complete all required billing details.'
            )
            return redirect('checkout')

        if request.POST.get('agree') != '1':
            messages.error(
                request,
                'Please accept the Terms and Conditions.'
            )
            return redirect('checkout')

        shipping_method = request.POST.get('shipping_method', 'flat.flat')

        shipping_charge = (
            Decimal('18.00')
            if shipping_method == 'express'
            else Decimal('8.00')
        )

        try:
            with transaction.atomic():

                # Lock products and check stock.
                locked_items = []

                for item in cart_items:

                    product = Product.objects.select_for_update().get(
                        id=item.product_id
                    )

                    if not product.is_available:
                        raise ValueError(
                            f'{product.name} is not available.'
                        )

                    if product.stock < item.quantity:
                        raise ValueError(
                            f'Not enough stock for {product.name}.'
                        )

                    locked_items.append((item, product))

                # Calculate actual cart subtotal.
                subtotal = sum(
                    (
                        product.final_price * item.quantity
                        for item, product in locked_items
                    ),
                    Decimal('0.00')
                )

                # No tax until tax rules are configured.
                tax = Decimal('0.00')

                total_amount = subtotal + shipping_charge + tax

                # Create order.
                order = Order.objects.create(
                    user=request.user,
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    address=address_text,
                    city=city,
                    state=state,
                    postal_code=postal_code,
                    country=country,
                    subtotal=subtotal,
                    shipping_charge=shipping_charge,
                    tax=tax,
                    total_amount=total_amount,
                    payment_method=payment_method,
                    order_status=Order.OrderStatus.PENDING,
                )

                # Save order items and reduce stock.
                for item, product in locked_items:

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        quantity=item.quantity,
                        price=product.final_price,
                    )

                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])

                # Save delivery address (skip if the same one already exists).
                Address.objects.get_or_create(
                    user=request.user,
                    full_name=full_name,
                    address_line=address_text,
                    postal_code=postal_code,
                    defaults={
                        'phone': phone,
                        'city': city,
                        'state': state,
                        'country': country,
                    },
                )

                # Save payment record.
                Payment.objects.create(
                    order=order,
                    payment_method=payment_method,
                    amount=total_amount,
                    status='Pending',
                )

                # Empty cart after successful order creation.
                user_cart.items.all().delete()

            # Send order confirmation email.
            subject = (
                f'Timecenter - Order Confirmation '
                f'#{order.order_number}'
            )

            product_details = ""

            for order_item in order.items.all():
                product_details += (
                    f"\n{order_item.product_name}"
                    f" - Quantity: {order_item.quantity}"
                    f" - Price: Rs. {order_item.price}"
                )

            email_message = f"""
Dear {order.full_name},

Thank you for shopping with Timecenter!

Your order has been placed successfully.

ORDER DETAILS
-------------------------
Order Number: {order.order_number}
Order Status: {order.order_status}

PRODUCTS:
{product_details}

Subtotal: Rs. {order.subtotal}
Shipping: Rs. {order.shipping_charge}
Tax: Rs. {order.tax}
Total Amount: Rs. {order.total_amount}

Thank you for choosing Timecenter!

Timecenter Team
"""

            # Email failure should not cancel the order.
            try:
                send_mail(
                    subject,
                    email_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [order.email],
                    fail_silently=False,
                )
            except Exception:
                logger.exception('Order confirmation email failed')

                messages.warning(
                    request,
                    'Your order was placed, but the confirmation '
                    'email could not be sent.'
                )

            messages.success(
                request,
                'Your order has been placed successfully!'
            )

            return redirect(
                'order_detail',
                order_number=order.order_number
            )

        except Product.DoesNotExist:
            messages.error(
                request,
                'A product in your cart is no longer available.'
            )
            return redirect('cart')

        except ValueError as value_error:
            messages.error(request, str(value_error))
            return redirect('cart')

        except Exception:
            logger.exception('Order placement failed')

            messages.error(
                request,
                'Something went wrong while placing your order.'
            )
            return redirect('checkout')

    # GET request: show checkout page.
    subtotal = user_cart.total_price
    shipping_charge = Decimal('8.00')
    tax = Decimal('0.00')
    total_amount = subtotal + shipping_charge + tax

    return render(request, 'checkout.html', {
        'cart': user_cart,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping_charge': shipping_charge,
        'tax': tax,
        'total_amount': total_amount,
    })


# ==========================================
# ORDER HISTORY AND DETAILS
# ==========================================

@login_required(login_url='login')
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'my-orders.html', {
        'orders': orders
    })


@login_required(login_url='login')
def order_detail(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user
    )

    order_items = order.items.select_related('product').all()

    return render(request, 'order-detail.html', {
        'order': order,
        'order_items': order_items,
    })


@login_required(login_url='login')
@require_POST
def cancel_order(request, order_number):
    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            order_number=order_number,
            user=request.user
        )

        if order.order_status not in [
            Order.OrderStatus.PENDING,
            Order.OrderStatus.CONFIRMED,
        ]:
            messages.error(request, 'This order cannot be cancelled.')
            return redirect(
                'order_detail',
                order_number=order.order_number
            )

        for item in order.items.select_related('product'):
            if item.product_id is None:
                continue

            product = Product.objects.select_for_update().get(
                id=item.product_id
            )
            product.stock += item.quantity
            product.save(update_fields=['stock'])

        order.order_status = Order.OrderStatus.CANCELLED
        order.save(update_fields=['order_status', 'updated_at'])

    messages.success(request, 'Your order has been cancelled.')
    return redirect('my-orders')


def order_complete(request):
    return render(request, 'order-complete.html')


# ==========================================
# FORGOT PASSWORD
# ==========================================

def forgot_password(request):
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)

        if form.is_valid():
            form.save(
                request=request,
                use_https=request.is_secure(),
                email_template_name='registration/password_reset_email.html',
                subject_template_name='registration/password_reset_subject.txt',
            )

            messages.success(
                request,
                'If an account exists for that email, reset instructions will be sent.'
            )
            return redirect('forgot-password')
    else:
        form = PasswordResetForm()

    return render(request, 'forgot-password.html', {
        'form': form
    })
