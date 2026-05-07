from rest_framework import serializers
from .models import Expense
import random
from datetime import datetime

def generate_expense_number():
    timestamp = datetime.now().strftime('%Y%m%d')
    random_num = random.randint(1000, 9999)
    return f"EXP-{timestamp}-{random_num}"

class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = '__all__'
        read_only_fields = ['expense_number', 'created_at']
    
    def create(self, validated_data):
        validated_data['expense_number'] = generate_expense_number()
        return super().create(validated_data)
