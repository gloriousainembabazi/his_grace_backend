# pharmacy_backend/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter

# Import views from all apps
from his_grace_drugshop.medicines.views import CategoryViewSet, SupplierViewSet, MedicineViewSet
from his_grace_drugshop.sales.views import SaleViewSet
from his_grace_drugshop.prescription.views import PrescriptionViewSet
from his_grace_drugshop.credits.views import CreditViewSet
from his_grace_drugshop.expenses.views import ExpenseViewSet
from his_grace_drugshop.stocktaking.views import StockTakeViewSet
from his_grace_drugshop.reports.views import ReportViewSet
from dashboard.views import DashboardViewSet
from notifications.views import NotificationViewSet  # ADD THIS


# Create a router and register our viewsets
router = DefaultRouter()
router.register(r'medicines/categories', CategoryViewSet)
router.register(r'medicines/suppliers', SupplierViewSet)
router.register(r'medicines', MedicineViewSet)
router.register(r'sales', SaleViewSet)
router.register(r'prescriptions', PrescriptionViewSet)
router.register(r'credits', CreditViewSet)
router.register(r'expenses', ExpenseViewSet)
router.register(r'stock-takes', StockTakeViewSet)
router.register(r'reports', ReportViewSet, basename='reports')
router.register(r'dashboard', DashboardViewSet, basename='dashboard')
router.register(r'notifications', NotificationViewSet, basename='notifications')  # ADD THIS


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/auth/', include('his_grace_drugshop.users.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)