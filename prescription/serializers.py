from rest_framework import serializers
from .models import Prescription, PrescriptionItem
from medicines.models import Medicine

class PrescriptionItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = PrescriptionItem
        fields = ['id', 'product', 'product_name', 'quantity', 'dosage', 
                  'frequency', 'duration', 'unit_price', 'total_price']

class PrescriptionSerializer(serializers.ModelSerializer):
    items = PrescriptionItemSerializer(many=True, read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = Prescription
        fields = '__all__'
        read_only_fields = ['prescription_number', 'created_at', 'updated_at']
