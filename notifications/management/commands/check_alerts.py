from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'Check for system alerts'
    
    def handle(self, *args, **options):
        self.stdout.write('Checking for alerts...')
        
        try:
            from medicines.models import Medicine
            from notifications.models import Notification
            from django.contrib.auth import get_user_model
            
            User = get_user_model()
            admins = User.objects.filter(is_superuser=True)
            
            # Low stock alert
            low_stock = Medicine.objects.filter(quantity__lte=10)
            for medicine in low_stock:
                for admin in admins:
                    Notification.objects.create(
                        recipient=admin,
                        title='Low Stock Alert',
                        message=f'{medicine.name} is low on stock. Only {medicine.quantity} left!',
                        notification_type='stock',
                        action_url=f'/medicines/{medicine.id}'
                    )
                    self.stdout.write(f'Created low stock alert for {medicine.name}')
            
            self.stdout.write(self.style.SUCCESS('Alert check completed!'))
            
        except Exception as e:
            self.stdout.write(f'Error: {e}')
