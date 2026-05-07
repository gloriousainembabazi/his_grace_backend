from rest_framework import viewsets, filters
from .models import Credit
from .serializers import CreditSerializer
import random
from datetime import datetime

def generate_credit_number():
    timestamp = datetime.now().strftime('%Y%m%d')
    random_num = random.randint(1000, 9999)
    return f"CR-{timestamp}-{random_num}"

class CreditViewSet(viewsets.ModelViewSet):
    queryset = Credit.objects.all()
    serializer_class = CreditSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['credit_number', 'customer_name', 'supplier_name']
    ordering_fields = ['due_date', 'amount']
    
    def perform_create(self, serializer):
        serializer.save(credit_number=generate_credit_number())
