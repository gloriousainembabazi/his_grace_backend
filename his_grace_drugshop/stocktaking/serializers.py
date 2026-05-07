from rest_framework import serializers
from .models import StockTake, StockTakeItem
from his_grace_drugshop.medicines.models import Medicine

class StockTakeItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    discrepancy_value = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = StockTakeItem
        fields = ['id', 'stock_take', 'product', 'product_name', 'system_quantity', 
                  'actual_quantity', 'difference', 'discrepancy_value', 'notes']

class StockTakeSerializer(serializers.ModelSerializer):
    items = StockTakeItemSerializer(many=True, read_only=True)
    total_discrepancy = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = StockTake
        fields = '__all__'
        read_only_fields = ['stock_take_number', 'created_at', 'completed_at']