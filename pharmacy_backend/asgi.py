import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from django.urls import path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pharmacy_backend.settings')

# Import consumers (create these files if they don't exist)
from dashboard.consumers import DashboardConsumer, LiveDataConsumer

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter([
                path('ws/dashboard/', DashboardConsumer.as_asgi()),
                path('ws/live/', LiveDataConsumer.as_asgi()),
            ])
        )
    ),
})
