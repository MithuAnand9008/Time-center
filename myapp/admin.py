from django.contrib import admin
from .models import (
    Category, Product, CustomerProfile, Cart, CartItem,
    Wishlist, Order, OrderItem, Payment, Address
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_available', 'is_featured')
    list_filter = ('category', 'is_available', 'is_featured')
    search_fields = ('name', 'sku', 'brand')
    prepopulated_fields = {'slug': ('name',)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'full_name', 'total_amount', 'order_status', 'created_at')
    list_filter = ('order_status', 'payment_method')
    search_fields = ('order_number', 'full_name', 'email')
    inlines = [OrderItemInline]


admin.site.register(CustomerProfile)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Wishlist)
admin.site.register(Payment)
admin.site.register(Address)