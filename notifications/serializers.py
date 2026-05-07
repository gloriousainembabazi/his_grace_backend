from rest_framework import serializers
from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    time_ago = serializers.ReadOnlyField()
    color = serializers.ReadOnlyField()
    is_read = serializers.ReadOnlyField()
    
    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'notification_type', 'status',
                  'action_url', 'created_at', 'time_ago', 'color', 'is_read']


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ['email_notifications', 'push_notifications']
