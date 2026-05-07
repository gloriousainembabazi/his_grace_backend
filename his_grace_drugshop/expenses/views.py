from rest_framework import viewsets, filters
from .models import Expense
from .serializers import ExpenseSerializer
import random
from datetime import datetime

def generate_expense_number():
    timestamp = datetime.now().strftime('%Y%m%d')
    random_num = random.randint(1000, 9999)
    return f"EXP-{timestamp}-{random_num}"

class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['expense_number', 'description', 'vendor_name']
    ordering_fields = ['expense_date', 'amount']
    
    def perform_create(self, serializer):
        serializer.save(
            expense_number=generate_expense_number(),
            created_by=self.request.user
        )
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            queryset = queryset.filter(expense_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(expense_date__lte=end_date)
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category and category != 'all':
            queryset = queryset.filter(category=category)
        
        return queryset