# his_grace_drugshop/users/views.py

from rest_framework import status, generics, permissions, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model, authenticate
from django.core.mail import send_mail
from django.utils.crypto import get_random_string
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.db.models import Q
from django.shortcuts import get_object_or_404
import random
from .models import User
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    LoginSerializer, ChangePasswordSerializer
)

User = get_user_model()

# ==================== AUTHENTICATION VIEWS ====================

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login(request):
    """Login user and return token"""
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'success': True,
            'token': token.key,
            'user': UserSerializer(user).data
        })
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout(request):
    """Logout user and delete token"""
    try:
        request.auth.delete()
        return Response({
            'success': True,
            'message': 'Successfully logged out'
        })
    except:
        return Response({
            'success': False,
            'error': 'Logout failed'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register(request):
    """Register a new user"""
    serializer = UserCreateSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        # Generate OTP for email verification
        otp = str(random.randint(100000, 999999))
        request.session['otp'] = otp
        request.session['otp_email'] = user.email
        
        # In production, send email here
        # send_otp_email(user.email, otp)
        
        return Response({
            'success': True,
            'message': 'User created successfully. Please verify your email.',
            'user': UserSerializer(user).data,
            'otp': otp  # Remove in production
        }, status=status.HTTP_201_CREATED)
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def verify_otp(request):
    """Verify OTP for email verification"""
    email = request.data.get('email')
    otp = request.data.get('otp')
    
    if otp == request.session.get('otp') and email == request.session.get('otp_email'):
        try:
            user = User.objects.get(email=email)
            user.is_active = True
            user.save()
            request.session.pop('otp', None)
            request.session.pop('otp_email', None)
            return Response({
                'success': True,
                'message': 'Email verified successfully'
            })
        except User.DoesNotExist:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    return Response({
        'success': False,
        'error': 'Invalid OTP'
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def forgot_password(request):
    """Send password reset email"""
    email = request.data.get('email')
    
    try:
        user = User.objects.get(email=email)
        # Generate password reset token
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        # Store OTP in session for verification
        otp = str(random.randint(100000, 999999))
        request.session['reset_otp'] = otp
        request.session['reset_email'] = email
        
        return Response({
            'success': True,
            'message': 'Password reset instructions sent to your email',
            'uid': uid,
            'token': token,
            'otp': otp  # Remove in production
        })
    except User.DoesNotExist:
        return Response({
            'success': False,
            'error': 'User with this email does not exist'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def reset_password(request):
    """Reset password with token"""
    uid = request.data.get('uid')
    token = request.data.get('token')
    new_password = request.data.get('new_password')
    
    try:
        uid = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=uid)
        
        if default_token_generator.check_token(user, token):
            user.set_password(new_password)
            user.save()
            return Response({
                'success': True,
                'message': 'Password reset successful'
            })
        else:
            return Response({
                'success': False,
                'error': 'Invalid or expired token'
            }, status=status.HTTP_400_BAD_REQUEST)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return Response({
            'success': False,
            'error': 'Invalid reset link'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def reset_password_with_otp(request):
    """Reset password using OTP"""
    email = request.data.get('email')
    otp = request.data.get('otp')
    new_password = request.data.get('new_password')
    
    if otp == request.session.get('reset_otp') and email == request.session.get('reset_email'):
        try:
            user = User.objects.get(email=email)
            user.set_password(new_password)
            user.save()
            request.session.pop('reset_otp', None)
            request.session.pop('reset_email', None)
            return Response({
                'success': True,
                'message': 'Password reset successful'
            })
        except User.DoesNotExist:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    return Response({
        'success': False,
        'error': 'Invalid OTP'
    }, status=status.HTTP_400_BAD_REQUEST)


# ==================== USER MANAGEMENT VIEWS ====================

class UserList(generics.ListCreateAPIView):
    """List all users or create a new user"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return User.objects.all().order_by('-date_joined')
        return User.objects.filter(id=user.id)
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'users': serializer.data,
            'count': queryset.count()
        })
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'success': True,
                'message': 'User created successfully',
                'user': UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class UserDetail(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a user"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return User.objects.all()
        return User.objects.filter(id=user.id)
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            return Response({
                'success': True,
                'user': serializer.data
            })
        except:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = UserUpdateSerializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'success': True,
                'message': 'User updated successfully',
                'user': UserSerializer(user).data
            })
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Prevent deleting yourself
        if instance.id == request.user.id:
            return Response({
                'success': False,
                'error': 'You cannot delete your own account'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        instance.delete()
        return Response({
            'success': True,
            'message': 'User deleted successfully'
        })


# ==================== EXTRA USER ACTIONS ====================

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_profile(request):
    """Get current user's profile"""
    serializer = UserSerializer(request.user)
    return Response({
        'success': True,
        'user': serializer.data
    })


@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_profile(request):
    """Update current user's profile"""
    serializer = UserUpdateSerializer(request.user, data=request.data, partial=request.method == 'PATCH')
    if serializer.is_valid():
        user = serializer.save()
        return Response({
            'success': True,
            'message': 'Profile updated successfully',
            'user': UserSerializer(user).data
        })
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def change_password(request):
    """Change user's password"""
    serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({
            'success': True,
            'message': 'Password changed successfully'
        })
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def admin_change_user_password(request, user_id):
    """Admin change another user's password"""
    current_user = request.user
    if current_user.role != 'admin':
        return Response({
            'success': False,
            'error': 'Only admins can change other users\' passwords'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        user = User.objects.get(id=user_id)
        new_password = request.data.get('new_password')
        
        if not new_password:
            return Response({
                'success': False,
                'error': 'New password is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        user.set_password(new_password)
        user.save()
        
        return Response({
            'success': True,
            'message': f'Password for {user.username} changed successfully'
        })
    except User.DoesNotExist:
        return Response({
            'success': False,
            'error': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)


# ==================== BULK OPERATIONS ====================

@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated])
def bulk_delete_users(request):
    """Delete multiple users at once"""
    current_user = request.user
    if current_user.role != 'admin':
        return Response({
            'success': False,
            'error': 'Only admins can perform bulk delete'
        }, status=status.HTTP_403_FORBIDDEN)
    
    user_ids = request.data.get('user_ids', [])
    
    if not user_ids:
        return Response({
            'success': False,
            'error': 'No user IDs provided'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Remove current user from deletion list
    if current_user.id in user_ids:
        user_ids.remove(current_user.id)
    
    deleted_count = User.objects.filter(id__in=user_ids).delete()[0]
    
    return Response({
        'success': True,
        'message': f'{deleted_count} users deleted successfully',
        'deleted_count': deleted_count
    })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bulk_update_role(request):
    """Update roles for multiple users"""
    current_user = request.user
    if current_user.role != 'admin':
        return Response({
            'success': False,
            'error': 'Only admins can update roles'
        }, status=status.HTTP_403_FORBIDDEN)
    
    user_ids = request.data.get('user_ids', [])
    new_role = request.data.get('role')
    
    if not user_ids or not new_role:
        return Response({
            'success': False,
            'error': 'User IDs and new role are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if new_role not in ['admin', 'staff']:
        return Response({
            'success': False,
            'error': 'Invalid role'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    updated_count = User.objects.filter(id__in=user_ids).update(role=new_role)
    
    return Response({
        'success': True,
        'message': f'{updated_count} users updated successfully',
        'updated_count': updated_count
    })


# ==================== SEARCH AND FILTER ====================

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def search_users(request):
    """Search users by username, email, or name"""
    query = request.query_params.get('q', '')
    role = request.query_params.get('role', '')
    
    users = User.objects.all()
    
    if request.user.role != 'admin':
        users = users.filter(id=request.user.id)
    
    if query:
        users = users.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
    
    if role:
        users = users.filter(role=role)
    
    serializer = UserSerializer(users, many=True)
    return Response({
        'success': True,
        'users': serializer.data,
        'count': users.count()
    })


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_staff_only(request):
    """Get only staff users (non-admin)"""
    user = request.user
    if user.role != 'admin':
        return Response({
            'success': False,
            'error': 'Only admins can view staff list'
        }, status=status.HTTP_403_FORBIDDEN)
    
    staff_users = User.objects.filter(role='staff').order_by('-date_joined')
    serializer = UserSerializer(staff_users, many=True)
    
    return Response({
        'success': True,
        'staff': serializer.data,
        'count': staff_users.count()
    })