from django.contrib import admin
from .models import Credit, CreditPayment

class CreditPaymentInline(admin.TabularInline):
    model = CreditPayment
    extra = 1
    fields = ['amount', 'payment_date', 'payment_method', 'reference_number', 'notes']

@admin.register(Credit)
class CreditAdmin(admin.ModelAdmin):
    list_display = ['credit_number', 'credit_type', 'customer_name', 'supplier_name', 'amount', 'balance', 'due_date', 'status']
    list_filter = ['credit_type', 'status', 'due_date']
    search_fields = ['credit_number', 'customer_name', 'supplier_name']
    readonly_fields = ['credit_number', 'created_at', 'updated_at']
    exclude = ['credit_number']  # This removes the field from the form
    inlines = [CreditPaymentInline]
    fieldsets = (
        ('Credit Information', {
            'fields': ('credit_type', 'customer_name', 'supplier_name', 'amount', 'paid_amount', 'due_date', 'invoice_number', 'notes', 'status')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )