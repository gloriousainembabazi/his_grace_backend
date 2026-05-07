# his_grace_drugshop/users/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Authentication endpoints
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('register/', views.register, name='register'),
    path('verify-otp/', views.verify_otp, name='verify-otp'),
    path('forgot-password/', views.forgot_password, name='forgot-password'),
    path('reset-password/', views.reset_password, name='reset-password'),
    path('reset-password-otp/', views.reset_password_with_otp, name='reset-password-otp'),
    
    # User profile endpoints
    path('profile/', views.get_profile, name='get-profile'),
    path('profile/update/', views.update_profile, name='update-profile'),
    path('change-password/', views.change_password, name='change-password'),
    
    # User management endpoints (admin only for full list)
    path('users/', views.UserList.as_view(), name='user-list'),
    path('users/<int:pk>/', views.UserDetail.as_view(), name='user-detail'),
    path('users/<int:user_id>/change-password/', 
         views.admin_change_user_password, 
         name='admin-change-password'),
    
    # Bulk operations (admin only)
    path('users/bulk/delete/', views.bulk_delete_users, name='bulk-delete'),
    path('users/bulk/update-role/', views.bulk_update_role, name='bulk-update-role'),
    
    # Search and filter
    path('users/search/', views.search_users, name='search-users'),
    path('staff/', views.get_staff_only, name='staff-only'),
]