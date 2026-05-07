from django.db import models
from django.utils import timezone
import random
from datetime import datetime

class Credit(models.Model):
    CREDIT_TYPE_CHOICES = [
        ('customer', 'Customer'),
        ('supplier', 'Supplier'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('partial', 'Partially Paid'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
    ]
    
    credit_number = models.CharField(max_length=50, unique=True, blank=True, null=False, default='')
    credit_type = models.CharField(max_length=20, choices=CREDIT_TYPE_CHOICES)
    customer_name = models.CharField(max_length=200, blank=True)
    supplier_name = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    due_date = models.DateField()
    invoice_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.credit_number} - {self.amount}"
    
    @property
    def balance(self):
        return self.amount - self.paid_amount
    
    def generate_credit_number(self):
        """Generate a unique credit number"""
        timestamp = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        return f"CR-{timestamp}-{random_num}"
    
    def save(self, *args, **kwargs):
        if not self.credit_number or self.credit_number == '':
            self.credit_number = self.generate_credit_number()
            # Ensure uniqueness - if duplicate, regenerate
            while Credit.objects.filter(credit_number=self.credit_number).exists():
                self.credit_number = self.generate_credit_number()
        
        # Check if overdue
        if self.due_date < timezone.now().date() and self.status != 'paid':
            self.status = 'overdue'
        
        super().save(*args, **kwargs)

class CreditPayment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('cheque', 'Cheque'),
        ('mobile', 'Mobile Money'),
        ('card', 'Card'),
    ]
    
    credit = models.ForeignKey(Credit, related_name='payments', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"{self.credit.credit_number} - {self.amount}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update credit status
        credit = self.credit
        from django.db.models import Sum
        credit.paid_amount = credit.payments.aggregate(total=Sum('amount'))['total'] or 0
        
        if credit.paid_amount >= credit.amount:
            credit.status = 'paid'
        elif credit.paid_amount > 0:
            credit.status = 'partial'
        else:
            credit.status = 'pending'
        
        if credit.due_date < timezone.now().date() and credit.status != 'paid':
            credit.status = 'overdue'
        
        credit.save(update_fields=['paid_amount', 'status'])