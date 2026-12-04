
from django.urls import path
from . import views

urlpatterns = [

    # Home
    path('',views.index, name='home'),
    path('index/', views.index, name='index'),
    path('start/', views.start, name='start'),

    # Static pages
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('error/', views.error, name='error'),
    path('404/', views.page_404, name='page_404'),

    # Products
    path('product/', views.product, name='product_page'),
    path('product/<slug:slug>/', views.product_detail, name='product'),
    path('single-product/', views.single_product, name='single-product'),
    path('product-list/', views.product_list, name='product-list'),
    path('category/<slug:slug>/', views.category_products, name='category_products'),

    # Customer account
    path('register/', views.register, name='register'),
    path('login/', views.customer_login, name='login'),
    path('logout/', views.customer_logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('forgot-password/', views.forgot_password, name='forgot-password'),

    # Cart
    path('cart/', views.cart, name='cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart/<int:item_id>/', views.update_cart, name='update_cart'),
    path('remove-from-cart/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),

    # Wishlist
    path('wishlist/', views.wishlist, name='wishlist'),
    path('add-to-wishlist/<int:product_id>/', views.add_to_wishlist, name='add_to_wishlist'),
    path('remove-from-wishlist/<int:product_id>/', views.remove_from_wishlist, name='remove_from_wishlist'),

    # Checkout and orders
    path('checkout/', views.checkout, name='checkout'),
    path('order-complete/', views.order_complete, name='order_complete'),
    path('my-orders/', views.my_orders, name='my-orders'),
    path('order/<str:order_number>/', views.order_detail, name='order_detail'),
    path('cancel-order/<str:order_number>/', views.cancel_order, name='cancel_order'),
]
