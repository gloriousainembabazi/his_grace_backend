from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Credit, CreditPayment
from .serializers import CreditSerializer, CreditPaymentSerializer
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
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        from django.utils import timezone
        overdue_credits = Credit.objects.filter(
            due_date__lt=timezone.now().date(),
            status__in=['pending', 'partial']
        )
        serializer = self.get_serializer(overdue_credits, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_payment(self, request, pk=None):
        credit = self.get_object()
        serializer = CreditPaymentSerializer(data=request.data)
        
        if serializer.is_valid():
            serializer.save(credit=credit)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)