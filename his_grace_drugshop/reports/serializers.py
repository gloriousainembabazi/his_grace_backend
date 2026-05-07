from rest_framework import serializers
from his_grace_drugshop.medicines.models import Medicine
from his_grace_drugshop.sales.models import Sale
from his_grace_drugshop.prescription.models import Prescription
from his_grace_drugshop.credits.models import Credit
from his_grace_drugshop.expenses.models import Expense

class MedicineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medicine
        fields = ['id', 'name', 'quantity', 'price', 'min_stock_level', 'expiry_date']

class SaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sale
        fields = ['id', 'invoice_number', 'sale_date', 'total_price', 'payment_status']

class PrescriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prescription
        fields = ['id', 'prescription_number', 'patient_name', 'date', 'status']

class CreditSerializer(serializers.ModelSerializer):
    class Meta:
        model = Credit
        fields = ['id', 'credit_number', 'customer_name', 'amount', 'balance', 'due_date']

class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['id', 'expense_number', 'category', 'description', 'amount', 'expense_date']