from django.contrib import admin
from .models import Expense

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['expense_number', 'category', 'description', 'amount', 'expense_date', 'payment_method', 'vendor_name']
    list_filter = ['category', 'payment_method', 'expense_date']
    search_fields = ['expense_number', 'description', 'vendor_name']
    readonly_fields = ['expense_number', 'created_at']
    exclude = ['expense_number']  # This removes the field from the add/edit form
    fieldsets = (
        ('Expense Information', {
            'fields': ('category', 'description', 'amount', 'expense_date', 'payment_method', 'receipt_number', 'vendor_name', 'notes')
        }),
        ('System Information', {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )