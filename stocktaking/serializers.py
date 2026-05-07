from rest_framework import serializers
from .models import StockTake, StockTakeItem
from medicines.models import Medicine
import random
from datetime import datetime

def generate_stock_take_number():
    timestamp = datetime.now().strftime('%Y%m%d')
    random_num = random.randint(1000, 9999)
    return f"ST-{timestamp}-{random_num}"

class StockTakeItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    discrepancy_value = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = StockTakeItem
        fields = ['id', 'product', 'product_name', 'system_quantity', 'actual_quantity', 
                  'difference', 'discrepancy_value', 'notes']

class StockTakeSerializer(serializers.ModelSerializer):
    items = StockTakeItemSerializer(many=True, read_only=True)
    total_discrepancy = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = StockTake
        fields = '__all__'
        read_only_fields = ['stock_take_number', 'created_at']
    
    def create(self, validated_data):
        validated_data['stock_take_number'] = generate_stock_take_number()
        return super().create(validated_data)
