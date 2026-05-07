# urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'prescriptions', views.PrescriptionViewSet)
router.register(r'credits', views.CreditViewSet)
router.register(r'expenses', views.ExpenseViewSet)
router.register(r'stock-takes', views.StockTakeViewSet)
router.register(r'products', views.ProductViewSet)
router.register(r'dashboard', views.DashboardViewSet, basename='dashboard')

urlpatterns = [
    path('api/', include(router.urls)),
]