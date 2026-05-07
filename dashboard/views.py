# dashboard/views.py

from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import viewsets, status
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

# Import models from your apps
from his_grace_drugshop.sales.models import Sale, SaleItem
from his_grace_drugshop.medicines.models import Medicine, Category
from his_grace_drugshop.expenses.models import Expense
from his_grace_drugshop.credits.models import Credit
from his_grace_drugshop.prescription.models import Prescription
from his_grace_drugshop.users.models import User


class DashboardViewSet(viewsets.GenericViewSet):
    """
    Dashboard Analytics ViewSet
    Provides all dashboard statistics and charts
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return None  # This viewset doesn't use a queryset
    
    @action(detail=False, methods=['get'], url_path='stats')
    def get_stats(self, request):
        """Get main dashboard statistics"""
        today = timezone.now().date()
        start_of_today = timezone.make_aware(datetime.combine(today, datetime.min.time()))
        
        # Sales Data
        today_sales = Sale.objects.filter(created_at__gte=start_of_today)
        today_revenue = today_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        total_revenue = Sale.objects.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        
        # Inventory Data
        total_products = Medicine.objects.filter(is_active=True).count()
        low_stock = Medicine.objects.filter(quantity__lte=10, is_active=True).count()
        expiring_soon = Medicine.objects.filter(
            expiry_date__lte=timezone.now() + timedelta(days=30),
            expiry_date__gte=timezone.now(),
            is_active=True
        ).count()
        out_of_stock = Medicine.objects.filter(quantity=0, is_active=True).count()
        
        # Expenses
        total_expenses = Expense.objects.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        today_expenses = Expense.objects.filter(created_at__gte=start_of_today).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        
        # Credits
        pending_credits = Credit.objects.filter(status='pending').aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        overdue_credits = Credit.objects.filter(status='overdue').aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        paid_credits = Credit.objects.filter(status='paid').aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        
        # Prescriptions
        pending_prescriptions = Prescription.objects.filter(status='pending').count()
        completed_prescriptions = Prescription.objects.filter(status='completed').count()
        
        # Calculate Profit Margin
        profit_margin = 0
        if total_revenue > 0:
            profit_margin = float(((total_revenue - total_expenses) / total_revenue) * 100)
        
        # Calculate Growth Rate (compare with previous week)
        last_week = timezone.now() - timedelta(days=7)
        previous_week = last_week - timedelta(days=7)
        current_week_revenue = Sale.objects.filter(created_at__gte=last_week).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        previous_week_revenue = Sale.objects.filter(created_at__range=[previous_week, last_week]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        
        growth_rate = 0
        if previous_week_revenue > 0:
            growth_rate = float((current_week_revenue - previous_week_revenue) / previous_week_revenue * 100)
        
        return Response({
            'success': True,
            'data': {
                'total_revenue': float(total_revenue),
                'today_revenue': float(today_revenue),
                'total_sales': Sale.objects.count(),
                'today_sales': today_sales.count(),
                'total_products': total_products,
                'low_stock_count': low_stock,
                'expiring_count': expiring_soon,
                'out_of_stock_count': out_of_stock,
                'total_expenses': float(total_expenses),
                'today_expenses': float(today_expenses),
                'pending_credits': float(pending_credits),
                'overdue_credits': float(overdue_credits),
                'paid_credits': float(paid_credits),
                'pending_prescriptions': pending_prescriptions,
                'completed_prescriptions': completed_prescriptions,
                'profit_margin': profit_margin,
                'growth_rate': growth_rate,
            }
        })
    
    @action(detail=False, methods=['get'], url_path='sales-chart')
    def sales_chart(self, request):
        """Get sales chart data for different periods"""
        period = request.query_params.get('period', 'weekly')
        
        labels = []
        sales_data = []
        profits = []
        
        try:
            if period == 'daily':
                # Last 7 days
                for i in range(6, -1, -1):
                    date = timezone.now() - timedelta(days=i)
                    labels.append(date.strftime('%a'))
                    
                    start = timezone.make_aware(datetime.combine(date.date(), datetime.min.time()))
                    end = start + timedelta(days=1)
                    
                    revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                    sales_data.append(float(revenue))
                    profits.append(float(revenue) * 0.25)
                    
            elif period == 'weekly':
                # Last 4 weeks
                for i in range(3, -1, -1):
                    labels.append(f'Week {4-i}')
                    end = timezone.now() - timedelta(weeks=i)
                    start = end - timedelta(weeks=1)
                    
                    revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                    sales_data.append(float(revenue))
                    profits.append(float(revenue) * 0.25)
                    
            elif period == 'monthly':
                # Last 12 months
                for i in range(11, -1, -1):
                    date = timezone.now().replace(day=1) - timedelta(days=30*i)
                    labels.append(date.strftime('%b'))
                    
                    start = timezone.make_aware(datetime(date.year, date.month, 1))
                    if date.month == 12:
                        end = timezone.make_aware(datetime(date.year+1, 1, 1)) - timedelta(days=1)
                    else:
                        end = timezone.make_aware(datetime(date.year, date.month+1, 1)) - timedelta(days=1)
                    
                    revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                    sales_data.append(float(revenue))
                    profits.append(float(revenue) * 0.25)
                    
            else:  # yearly
                current_year = timezone.now().year
                for year in range(current_year-4, current_year+1):
                    labels.append(str(year))
                    start = timezone.make_aware(datetime(year, 1, 1))
                    end = timezone.make_aware(datetime(year, 12, 31, 23, 59, 59))
                    
                    revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                    sales_data.append(float(revenue))
                    profits.append(float(revenue) * 0.25)
            
            total_revenue = sum(sales_data)
            average_sale = total_revenue / len(sales_data) if sales_data else 0
            
            return Response({
                'success': True,
                'data': {
                    'labels': labels,
                    'sales': sales_data,
                    'profits': profits,
                },
                'average_sale': average_sale,
                'total_revenue': total_revenue,
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='top-products')
    def top_products(self, request):
        """Get top 10 selling products"""
        try:
            top_items = SaleItem.objects.values(
                'medicine__id', 
                'medicine__name', 
                'medicine__price',
                'medicine__image'
            ).annotate(
                total_quantity=Sum('quantity'),
                total_revenue=Sum('subtotal')
            ).order_by('-total_quantity')[:10]
            
            products = []
            for item in top_items:
                products.append({
                    'id': item['medicine__id'],
                    'name': item['medicine__name'],
                    'quantity': item['total_quantity'],
                    'revenue': float(item['total_revenue']),
                    'price': float(item['medicine__price']) if item['medicine__price'] else 0,
                    'image': item['medicine__image'] or '',
                })
            
            return Response({
                'success': True,
                'products': products
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='category-sales')
    def category_sales(self, request):
        """Get sales breakdown by category"""
        try:
            category_sales = SaleItem.objects.values('medicine__category__name').annotate(
                total=Sum('subtotal'),
                quantity=Sum('quantity')
            ).order_by('-total')
            
            total_sales = sum(item['total'] for item in category_sales) if category_sales else 1
            categories = []
            
            for cat in category_sales[:8]:
                amount = float(cat['total']) if cat['total'] else 0
                percentage = int((amount / float(total_sales)) * 100) if total_sales > 0 else 0
                categories.append({
                    'category': cat['medicine__category__name'] or 'Uncategorized',
                    'amount': amount,
                    'percentage': percentage,
                    'quantity': cat['quantity'] or 0,
                })
            
            return Response({
                'success': True,
                'categories': categories,
                'total_sales': float(total_sales),
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='inventory-summary')
    def inventory_summary(self, request):
        """Get inventory summary by category"""
        try:
            category_counts = Medicine.objects.filter(is_active=True).values('category__name').annotate(
                count=Count('id'),
                total_value=Sum(F('price') * F('quantity'))
            ).order_by('-count')
            
            summary = []
            for cat in category_counts:
                summary.append({
                    'category': cat['category__name'] or 'Uncategorized',
                    'count': cat['count'],
                    'value': float(cat['total_value']) if cat['total_value'] else 0,
                })
            
            total_items = Medicine.objects.filter(is_active=True).count()
            total_value = Medicine.objects.filter(is_active=True).aggregate(
                total=Sum(F('price') * F('quantity'))
            )['total'] or Decimal('0')
            
            return Response({
                'success': True,
                'categories': summary,
                'total_items': total_items,
                'total_value': float(total_value),
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='low-stock')
    def low_stock(self, request):
        """Get low stock alerts"""
        try:
            low_stock_items = Medicine.objects.filter(
                Q(quantity__lte=10),
                is_active=True
            ).values(
                'id', 'name', 'quantity', 'price', 'category__name'
            ).order_by('quantity')
            
            items = []
            for item in low_stock_items:
                items.append({
                    'id': item['id'],
                    'name': item['name'],
                    'quantity': item['quantity'],
                    'price': float(item['price']) if item['price'] else 0,
                    'category': item['category__name'] or 'Uncategorized',
                    'status': 'critical' if item['quantity'] == 0 else 'warning' if item['quantity'] <= 5 else 'low',
                })
            
            return Response({
                'success': True,
                'low_stock_items': items,
                'count': len(items),
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='expiring')
    def expiring_products(self, request):
        """Get expiring products"""
        try:
            expiring_items = Medicine.objects.filter(
                expiry_date__lte=timezone.now() + timedelta(days=30),
                expiry_date__gte=timezone.now(),
                is_active=True
            ).values(
                'id', 'name', 'quantity', 'expiry_date', 'price', 'category__name'
            ).order_by('expiry_date')
            
            items = []
            for item in expiring_items:
                if item['expiry_date']:
                    days_until_expiry = (item['expiry_date'] - timezone.now().date()).days
                    items.append({
                        'id': item['id'],
                        'name': item['name'],
                        'quantity': item['quantity'],
                        'expiry_date': item['expiry_date'].isoformat(),
                        'days_until_expiry': days_until_expiry,
                        'price': float(item['price']) if item['price'] else 0,
                        'category': item['category__name'] or 'Uncategorized',
                        'status': 'critical' if days_until_expiry <= 7 else 'warning',
                    })
            
            return Response({
                'success': True,
                'expiring_items': items,
                'count': len(items),
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='financial')
    def financial_summary(self, request):
        """Get financial summary for last 6 months"""
        try:
            months = []
            revenue_data = []
            expense_data = []
            profit_data = []
            
            for i in range(5, -1, -1):
                date = timezone.now().replace(day=1) - timedelta(days=30*i)
                month_name = date.strftime('%b %Y')
                months.append(month_name)
                
                start = timezone.make_aware(datetime(date.year, date.month, 1))
                if date.month == 12:
                    end = timezone.make_aware(datetime(date.year+1, 1, 1)) - timedelta(days=1)
                else:
                    end = timezone.make_aware(datetime(date.year, date.month+1, 1)) - timedelta(days=1)
                
                monthly_revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                monthly_expenses = Expense.objects.filter(created_at__range=[start, end]).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                
                revenue_data.append(float(monthly_revenue))
                expense_data.append(float(monthly_expenses))
                profit_data.append(float(monthly_revenue - monthly_expenses))
            
            return Response({
                'success': True,
                'months': months,
                'revenue': revenue_data,
                'expenses': expense_data,
                'profit': profit_data,
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'], url_path='activities')
    def recent_activities(self, request):
        """Get recent activities"""
        try:
            activities = []
            
            # Recent sales (last 5)
            recent_sales = Sale.objects.order_by('-created_at')[:5]
            for sale in recent_sales:
                activities.append({
                    'type': 'sale',
                    'id': sale.id,
                    'title': f'New Sale #{sale.id}',
                    'description': f'Amount: UGX {sale.total_amount:,.0f}' if sale.total_amount else 'Amount: UGX 0',
                    'amount': float(sale.total_amount) if sale.total_amount else 0,
                    'created_at': sale.created_at.isoformat(),
                    'icon': 'shopping_cart',
                    'color': 'green',
                })
            
            # Low stock alerts
            low_stock_items = Medicine.objects.filter(quantity__lte=10, is_active=True)[:5]
            for item in low_stock_items:
                activities.append({
                    'type': 'alert',
                    'id': item.id,
                    'title': f'Low Stock Alert: {item.name}',
                    'description': f'Current stock: {item.quantity} units',
                    'quantity': item.quantity,
                    'created_at': timezone.now().isoformat(),
                    'icon': 'warning',
                    'color': 'orange',
                })
            
            # Recent expenses
            recent_expenses = Expense.objects.order_by('-created_at')[:5]
            for expense in recent_expenses:
                activities.append({
                    'type': 'expense',
                    'id': expense.id,
                    'title': f'Expense: {expense.category}',
                    'description': f'Amount: UGX {expense.amount:,.0f}' if expense.amount else 'Amount: UGX 0',
                    'amount': float(expense.amount) if expense.amount else 0,
                    'created_at': expense.created_at.isoformat(),
                    'icon': 'money_off',
                    'color': 'red',
                })
            
            # Sort by created_at (most recent first)
            activities.sort(key=lambda x: x['created_at'], reverse=True)
            
            return Response({
                'success': True,
                'activities': activities[:10]
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)