from django.contrib import admin
from .models import StockTake, StockTakeItem

class StockTakeItemInline(admin.TabularInline):
    model = StockTakeItem
    extra = 1
    fields = ['product', 'system_quantity', 'actual_quantity', 'difference', 'notes']
    readonly_fields = ['difference']

@admin.register(StockTake)
class StockTakeAdmin(admin.ModelAdmin):
    list_display = ['stock_take_number', 'date', 'status', 'created_at', 'completed_at']
    list_filter = ['status', 'date']
    search_fields = ['stock_take_number']
    readonly_fields = ['stock_take_number', 'created_at', 'completed_at']
    exclude = ['stock_take_number']  # This removes the field from the add/edit form
    inlines = [StockTakeItemInline]
    fieldsets = (
        ('Stock Take Information', {
            'fields': ('date', 'status', 'notes')
        }),
        ('System Information', {
            'fields': ('created_by', 'created_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )