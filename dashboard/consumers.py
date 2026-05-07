import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal


class DashboardConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'dashboard_updates'
        
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        await self.send_initial_data()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'refresh':
                await self.send_initial_data()
            elif action == 'get_chart_data':
                period = data.get('period', 'weekly')
                await self.send_chart_data(period)
        except Exception as e:
            await self.send(text_data=json.dumps({'error': str(e)}))

    async def send_initial_data(self):
        data = await self.get_dashboard_data()
        await self.send(text_data=json.dumps({
            'type': 'initial',
            'data': data
        }))

    async def send_chart_data(self, period='weekly'):
        chart_data = await self.get_chart_data(period)
        await self.send(text_data=json.dumps({
            'type': 'chart_update',
            'period': period,
            'data': chart_data
        }))

    @database_sync_to_async
    def get_dashboard_data(self):
        from sales.models import Sale
        from expenses.models import Expense
        
        today = timezone.now().date()
        start_of_today = timezone.make_aware(
            timezone.datetime.combine(today, timezone.datetime.min.time())
        )
        start_of_week = timezone.now() - timedelta(days=timezone.now().weekday())
        start_of_month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        today_sales = Sale.objects.filter(created_at__gte=start_of_today)
        week_sales = Sale.objects.filter(created_at__gte=start_of_week)
        month_sales = Sale.objects.filter(created_at__gte=start_of_month)
        total_sales = Sale.objects.all()
        
        today_revenue = today_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        week_revenue = week_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        month_revenue = month_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        total_revenue = total_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
        
        today_expenses = Expense.objects.filter(created_at__gte=start_of_today)
        week_expenses = Expense.objects.filter(created_at__gte=start_of_week)
        month_expenses = Expense.objects.filter(created_at__gte=start_of_month)
        total_expenses = Expense.objects.all()
        
        today_expense_total = today_expenses.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        week_expense_total = week_expenses.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        month_expense_total = month_expenses.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        total_expense_total = total_expenses.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
        
        return {
            'revenue': {
                'today': float(today_revenue),
                'week': float(week_revenue),
                'month': float(month_revenue),
                'total': float(total_revenue),
            },
            'expenses': {
                'today': float(today_expense_total),
                'week': float(week_expense_total),
                'month': float(month_expense_total),
                'total': float(total_expense_total),
            },
            'profit': {
                'today': float(today_revenue - today_expense_total),
                'week': float(week_revenue - week_expense_total),
                'month': float(month_revenue - month_expense_total),
                'total': float(total_revenue - total_expense_total),
            },
            'counts': {
                'sales': total_sales.count(),
                'expenses': total_expenses.count(),
            },
            'timestamp': timezone.now().isoformat(),
        }

    @database_sync_to_async
    def get_chart_data(self, period='weekly'):
        from sales.models import Sale
        from expenses.models import Expense
        
        labels = []
        sales_data = []
        expenses_data = []
        profits_data = []
        
        if period == 'daily':
            for i in range(6, -1, -1):
                date = timezone.now() - timedelta(days=i)
                labels.append(date.strftime('%a'))
                start = timezone.make_aware(timezone.datetime.combine(date.date(), timezone.datetime.min.time()))
                end = start + timedelta(days=1)
                revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                expense = Expense.objects.filter(created_at__range=[start, end]).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                sales_data.append(float(revenue))
                expenses_data.append(float(expense))
                profits_data.append(float(revenue - expense))
                
        elif period == 'weekly':
            for i in range(3, -1, -1):
                labels.append(f'Week {4-i}')
                end = timezone.now() - timedelta(weeks=i)
                start = end - timedelta(weeks=1)
                revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                expense = Expense.objects.filter(created_at__range=[start, end]).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                sales_data.append(float(revenue))
                expenses_data.append(float(expense))
                profits_data.append(float(revenue - expense))
                
        elif period == 'monthly':
            for i in range(11, -1, -1):
                date = timezone.now().replace(day=1) - timedelta(days=30*i)
                labels.append(date.strftime('%b'))
                start = timezone.make_aware(timezone.datetime(date.year, date.month, 1))
                if date.month == 12:
                    end = timezone.make_aware(timezone.datetime(date.year+1, 1, 1)) - timedelta(days=1)
                else:
                    end = timezone.make_aware(timezone.datetime(date.year, date.month+1, 1)) - timedelta(days=1)
                revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                expense = Expense.objects.filter(created_at__range=[start, end]).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                sales_data.append(float(revenue))
                expenses_data.append(float(expense))
                profits_data.append(float(revenue - expense))
                
        else:
            current_year = timezone.now().year
            for year in range(current_year-4, current_year+1):
                labels.append(str(year))
                start = timezone.make_aware(timezone.datetime(year, 1, 1))
                end = timezone.make_aware(timezone.datetime(year, 12, 31, 23, 59, 59))
                revenue = Sale.objects.filter(created_at__range=[start, end]).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
                expense = Expense.objects.filter(created_at__range=[start, end]).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                sales_data.append(float(revenue))
                expenses_data.append(float(expense))
                profits_data.append(float(revenue - expense))
        
        return {
            'labels': labels,
            'sales': sales_data,
            'expenses': expenses_data,
            'profits': profits_data,
        }


class LiveDataConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'live_data'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        import asyncio
        asyncio.create_task(self.send_live_updates())
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
    
    async def send_live_updates(self):
        import asyncio
        while True:
            try:
                data = await self.get_live_data()
                await self.send(text_data=json.dumps({
                    'type': 'live_update',
                    'data': data
                }))
                await asyncio.sleep(5)
            except Exception as e:
                await asyncio.sleep(5)
    
    @database_sync_to_async
    def get_live_data(self):
        from sales.models import Sale
        from expenses.models import Expense
        from datetime import timedelta
        
        last_hour = timezone.now() - timedelta(hours=1)
        
        recent_sales = Sale.objects.filter(created_at__gte=last_hour)
        recent_expenses = Expense.objects.filter(created_at__gte=last_hour)
        
        return {
            'last_hour_revenue': float(recent_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or 0),
            'last_hour_expenses': float(recent_expenses.aggregate(Sum('amount'))['amount__sum'] or 0),
            'recent_sales_count': recent_sales.count(),
            'recent_expenses_count': recent_expenses.count(),
            'timestamp': timezone.now().isoformat(),
        }
