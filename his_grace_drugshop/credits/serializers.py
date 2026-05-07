from rest_framework import serializers
from .models import Credit, CreditPayment

class CreditPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditPayment
        fields = '__all__'
        read_only_fields = ['created_at']

class CreditSerializer(serializers.ModelSerializer):
    payments = CreditPaymentSerializer(many=True, read_only=True)
    balance = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = Credit
        fields = '__all__'
        read_only_fields = ['credit_number', 'created_at', 'updated_at']