from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from .models import StockTake, StockTakeItem
from .serializers import StockTakeSerializer, StockTakeItemSerializer
from medicines.models import Medicine

class StockTakeViewSet(viewsets.ModelViewSet):
    queryset = StockTake.objects.all()
    serializer_class = StockTakeSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['stock_take_number']
    ordering_fields = ['date']
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        stock_take = self.get_object()
        
        if stock_take.status == 'completed':
            return Response(
                {'error': 'Stock take already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            # Update product quantities based on stock take
            for item in stock_take.items.all():
                product = item.product
                product.quantity = item.actual_quantity
                product.save()
            
            stock_take.status = 'completed'
            stock_take.completed_at = timezone.now()
            stock_take.save()
        
        return Response({'status': 'completed'})
    
    @action(detail=True, methods=['post'])
    def add_items(self, request, pk=None):
        stock_take = self.get_object()
        
        for item_data in request.data:
            item_data['stock_take'] = stock_take.id
            serializer = StockTakeItemSerializer(data=item_data)
            if serializer.is_valid():
                serializer.save()
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({'status': 'items added'})
