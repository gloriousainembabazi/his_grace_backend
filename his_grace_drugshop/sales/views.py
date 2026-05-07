from rest_framework import generics, permissions, filters, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Count, F
from django.utils import timezone
from .models import Sale, SaleItem
from .serializers import SaleSerializer

# ========================
# VIEWSET for the router
# ========================

class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all().order_by('-sale_date')
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['payment_status', 'staff']
    search_fields = ['invoice_number', 'customer_name', 'customer_phone']
    ordering_fields = ['sale_date', 'total_price']
    
    @action(detail=False, methods=['get'])
    def daily(self, request):
        today = timezone.now().date()
        sales = Sale.objects.filter(sale_date__date=today)
        total = sales.aggregate(
            total=Sum('total_price'),
            count=Count('id')
        )
        serializer = self.get_serializer(sales, many=True)
        return Response({
            'date': today,
            'total_sales': float(total['total'] or 0),
            'total_transactions': total['count'] or 0,
            'sales': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def by_date(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = self.get_queryset()
        
        if start_date:
            queryset = queryset.filter(sale_date__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(sale_date__date__lte=end_date)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


# ========================
# KEEP YOUR EXISTING VIEWS (for backward compatibility)
# ========================

class SaleList(generics.ListCreateAPIView):
    queryset = Sale.objects.all().order_by('-sale_date')
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['payment_status', 'staff']
    search_fields = ['invoice_number', 'customer_name', 'customer_phone']
    ordering_fields = ['sale_date', 'total_price']

class SaleDetail(generics.RetrieveAPIView):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def daily_sales(request):
    today = timezone.now().date()
    sales = Sale.objects.filter(sale_date__date=today)
    total = sales.aggregate(
        total=Sum('total_price'),
        count=Count('id')
    )
    serializer = SaleSerializer(sales, many=True)
    return Response({
        'date': today,
        'total_sales': float(total['total'] or 0),
        'total_transactions': total['count'] or 0,
        'sales': serializer.data
    })