from django.db import models
from django.contrib.auth import get_user_model
from his_grace_drugshop.medicines.models import Medicine
import random
from datetime import datetime

User = get_user_model()

class Sale(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    invoice_number = models.CharField(max_length=50, unique=True, blank=True)
    sale_date = models.DateTimeField(auto_now_add=True)
    customer_name = models.CharField(max_length=200, blank=True)
    customer_phone = models.CharField(max_length=20, blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='completed')
    staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-sale_date']
    
    def __str__(self):
        return f"{self.invoice_number} - {self.total_price}"
    
    def generate_invoice_number(self):
        """Generate a unique invoice number"""
        timestamp = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        return f"INV-{timestamp}-{random_num}"
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self.generate_invoice_number()
        super().save(*args, **kwargs)
    
    def calculate_total(self):
        """Calculate total from all sale items without triggering save loop"""
        total = sum(item.total_price for item in self.items.all())
        if self.total_price != total:
            self.total_price = total
            # Use update to avoid triggering save again
            Sale.objects.filter(pk=self.pk).update(total_price=total)
        return total

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"{self.sale.invoice_number} - {self.product.name}"
    
    @property
    def total_price(self):
        return self.quantity * self.unit_price
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update the sale total after saving the item
        self.sale.calculate_total()
    
    def delete(self, *args, **kwargs):
        sale = self.sale
        super().delete(*args, **kwargs)
        sale.calculate_total()