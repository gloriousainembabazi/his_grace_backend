from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('info', 'Information'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('sale', 'Sale'),
        ('stock', 'Stock Alert'),
        ('prescription', 'Prescription'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Unread'),
        ('read', 'Read'),
        ('archived', 'Archived'),
    )
    
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES, default='info')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    
    action_url = models.CharField(max_length=500, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"
    
    def mark_as_read(self):
        self.status = 'read'
        self.read_at = timezone.now()
        self.save()
    
    @property
    def is_read(self):
        return self.status == 'read'
    
    @property
    def time_ago(self):
        now = timezone.now()
        diff = now - self.created_at
        
        if diff.days > 0:
            return f"{diff.days}d ago"
        elif diff.seconds > 3600:
            return f"{diff.seconds // 3600}h ago"
        elif diff.seconds > 60:
            return f"{diff.seconds // 60}m ago"
        else:
            return "Just now"
    
    @property
    def color(self):
        colors = {
            'success': '#2ECC71',
            'warning': '#F39C12',
            'error': '#E74C3C',
            'info': '#3498DB',
            'sale': '#27AE60',
            'stock': '#E67E22',
            'prescription': '#9B59B6',
        }
        return colors.get(self.notification_type, '#3498DB')


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Preferences for {self.user.username}"
