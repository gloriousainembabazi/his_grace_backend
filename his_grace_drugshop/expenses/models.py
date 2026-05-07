from django.db import models
from django.contrib.auth import get_user_model
import random
from datetime import datetime

User = get_user_model()

class Expense(models.Model):
    EXPENSE_CATEGORIES = [
        ('rent', 'Rent'),
        ('utilities', 'Utilities'),
        ('salary', 'Salary'),
        ('maintenance', 'Maintenance'),
        ('supplies', 'Supplies'),
        ('transport', 'Transport'),
        ('marketing', 'Marketing'),
        ('other', 'Other'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('cheque', 'Cheque'),
        ('mobile', 'Mobile Money'),
        ('card', 'Card'),
    ]
    
    expense_number = models.CharField(max_length=50, unique=True, blank=True, default='')
    category = models.CharField(max_length=50, choices=EXPENSE_CATEGORIES)
    description = models.TextField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    expense_date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    receipt_number = models.CharField(max_length=100, blank=True)
    vendor_name = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='expenses')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-expense_date']
    
    def __str__(self):
        return f"{self.expense_number} - {self.category} - {self.amount}"
    
    def generate_expense_number(self):
        """Generate a unique expense number"""
        timestamp = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        return f"EXP-{timestamp}-{random_num}"
    
    def save(self, *args, **kwargs):
        if not self.expense_number or self.expense_number == '':
            self.expense_number = self.generate_expense_number()
            # Ensure uniqueness - if duplicate, regenerate
            while Expense.objects.filter(expense_number=self.expense_number).exists():
                self.expense_number = self.generate_expense_number()
        
        super().save(*args, **kwargs)