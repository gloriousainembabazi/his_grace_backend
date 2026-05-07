from django.contrib import admin
from .models import Sale, SaleItem

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 1
    fields = ['product', 'quantity', 'unit_price']

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'sale_date', 'customer_name', 'total_price', 'payment_status', 'staff']
    list_filter = ['payment_status', 'sale_date', 'staff']
    search_fields = ['invoice_number', 'customer_name', 'customer_phone']
    readonly_fields = ['sale_date', 'total_price', 'created_at']  # Add sale_date to readonly_fields
    inlines = [SaleItemInline]
    fieldsets = (
        ('Sale Information', {
            'fields': ('invoice_number', 'customer_name', 'customer_phone', 'payment_status', 'staff', 'notes')
        }),
        ('Dates', {
            'fields': ('sale_date', 'created_at'),
            'classes': ('collapse',)
        }),
        ('Totals', {
            'fields': ('total_price',),
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not obj.invoice_number:
            # Generate invoice number if not provided
            from datetime import datetime
            obj.invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{obj.pk or 'NEW'}"
        super().save_model(request, obj, form, change)

@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ['sale', 'product', 'quantity', 'unit_price']
    list_filter = ['sale__sale_date']
    search_fields = ['sale__invoice_number', 'product__name']