from rest_framework import serializers
from datetime import date
from .models import Sale, SaleItem
from his_grace_drugshop.medicines.models import Medicine

class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = SaleItem
        fields = ['id', 'product', 'product_name', 'quantity', 'unit_price', 'total_price']

class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    staff_name = serializers.CharField(source='staff.get_full_name', read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = Sale
        fields = [
            'id', 'invoice_number', 'sale_date', 'customer_name', 'customer_phone',
            'total_price', 'payment_status', 'staff', 'staff_name', 'notes', 
            'created_at', 'items'
        ]
        read_only_fields = ['id', 'invoice_number', 'sale_date', 'total_price', 'created_at']