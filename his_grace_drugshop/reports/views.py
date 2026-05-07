from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Sum, Count, F
from django.utils import timezone
from datetime import timedelta
from his_grace_drugshop.medicines.models import Medicine
from his_grace_drugshop.sales.models import Sale
from his_grace_drugshop.prescription.models import Prescription
from his_grace_drugshop.credits.models import Credit
from his_grace_drugshop.expenses.models import Expense
from his_grace_drugshop.stocktaking.models import StockTake

class ReportViewSet(viewsets.ViewSet):
    
    @action(detail=False, methods=['get'])
    def sales(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = Sale.objects.all()
        if start_date:
            queryset = queryset.filter(sale_date__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(sale_date__date__lte=end_date)
        
        total_sales = queryset.aggregate(total=Sum('total_price'))['total'] or 0
        total_transactions = queryset.count()
        
        return Response({
            'total_sales': total_sales,
            'total_transactions': total_transactions,
            'sales': SaleSerializer(queryset, many=True).data
        })
    
    @action(detail=False, methods=['get'])
    def inventory(self, request):
        medicines = Medicine.objects.all()
        total_value = sum(m.price * m.quantity for m in medicines)
        
        return Response({
            'total_products': medicines.count(),
            'total_value': total_value,
            'low_stock': medicines.filter(quantity__lte=F('min_stock_level')).count(),
            'expiring_soon': medicines.filter(
                expiry_date__lte=timezone.now().date() + timedelta(days=30),
                expiry_date__gte=timezone.now().date()
            ).count(),
        })
    
    @action(detail=False, methods=['get'])
    def daily_sales(self, request):
        today = timezone.now().date()
        sales = Sale.objects.filter(sale_date__date=today)
        total = sales.aggregate(total=Sum('total_price'))['total'] or 0
        
        return Response({
            'date': today,
            'total': total,
            'count': sales.count(),
        })
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        medicines = Medicine.objects.filter(quantity__lte=F('min_stock_level'))
        return Response(MedicineSerializer(medicines, many=True).data)
    
    @action(detail=False, methods=['get'])
    def expired(self, request):
        medicines = Medicine.objects.filter(expiry_date__lt=timezone.now().date())
        return Response(MedicineSerializer(medicines, many=True).data)

class DashboardViewSet(viewsets.ViewSet):
    
    def list(self, request):
        from django.utils import timezone
        from datetime import timedelta
        from django.db.models import Sum, F
        
        today = timezone.now().date()
        
        # Medicine stats
        total_medicines = Medicine.objects.count()
        low_stock = Medicine.objects.filter(quantity__lte=F('min_stock_level')).count()
        expiring = Medicine.objects.filter(
            expiry_date__lte=today + timedelta(days=30),
            expiry_date__gte=today
        ).count()
        
        # Sales stats
        today_sales = Sale.objects.filter(sale_date__date=today).aggregate(total=Sum('total_price'))['total'] or 0
        total_sales = Sale.objects.aggregate(total=Sum('total_price'))['total'] or 0
        
        # Prescription stats
        total_prescriptions = Prescription.objects.count()
        pending_prescriptions = Prescription.objects.filter(status='pending').count()
        
        # Credit stats
        total_credits = Credit.objects.aggregate(total=Sum('amount'))['total'] or 0
        total_paid = Credit.objects.aggregate(total=Sum('paid_amount'))['total'] or 0
        total_outstanding = total_credits - total_paid
        overdue_credits = Credit.objects.filter(status='overdue').count()
        
        # Expense stats
        total_expenses = Expense.objects.aggregate(total=Sum('amount'))['total'] or 0
        today_expenses = Expense.objects.filter(expense_date=today).aggregate(total=Sum('amount'))['total'] or 0
        
        # Stock Take stats
        total_stock_takes = StockTake.objects.count()
        completed_stock_takes = StockTake.objects.filter(status='completed').count()
        in_progress_stock_takes = StockTake.objects.filter(status='in_progress').count()
        
        return Response({
            'medicines': {
                'total': total_medicines,
                'low_stock': low_stock,
                'expiring': expiring,
            },
            'sales': {
                'today': today_sales,
                'total': total_sales,
            },
            'prescriptions': {
                'total': total_prescriptions,
                'pending': pending_prescriptions,
            },
            'credits': {
                'total_outstanding': total_outstanding,
                'overdue': overdue_credits,
            },
            'expenses': {
                'total': total_expenses,
                'today': today_expenses,
            },
            'stock_takes': {
                'total': total_stock_takes,
                'completed': completed_stock_takes,
                'in_progress': in_progress_stock_takes,
            }
        })