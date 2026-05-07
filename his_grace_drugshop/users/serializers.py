# his_grace_drugshop/users/serializers.py

from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model - read-only fields for non-admins"""
    role_display = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 
            'role', 'role_display', 'phone', 'address', 'is_active',
            'date_joined', 'last_login', 'full_name'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']
    
    def get_role_display(self, obj):
        return obj.get_role_display()
    
    def get_full_name(self, obj):
        return obj.get_full_name()


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new users"""
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'password', 'password2', 'email', 
            'first_name', 'last_name', 'role', 'phone', 'address'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        
        # Check if username already exists
        if User.objects.filter(username=attrs['username']).exists():
            raise serializers.ValidationError({"username": "Username already exists."})
        
        # Check if email already exists
        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({"email": "Email already exists."})
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating users"""
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'phone', 'address', 
            'role', 'is_active'
        ]
    
    def validate_role(self, value):
        # Prevent non-admins from changing roles
        request = self.context.get('request')
        if request and request.user.role != 'admin':
            if value != request.user.role:
                raise serializers.ValidationError("You cannot change your own role")
        return value


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    username = serializers.CharField()
    password = serializers.CharField()
    
    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Invalid credentials or inactive account")


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing password"""
    old_password = serializers.CharField(required=False, write_only=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)
    
    def validate(self, data):
        request = self.context.get('request')
        user = request.user
        
        # If user is not admin, verify old password
        if user.role != 'admin':
            old_password = data.get('old_password')
            if not old_password:
                raise serializers.ValidationError({"old_password": "Old password is required"})
            if not user.check_password(old_password):
                raise serializers.ValidationError({"old_password": "Old password is incorrect"})
        
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "New passwords don't match."})
        
        return data