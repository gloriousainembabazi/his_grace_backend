from django.db import models
from django.contrib.auth import get_user_model
from his_grace_drugshop.medicines.models import Medicine
import random
from datetime import datetime

User = get_user_model()

class StockTake(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    stock_take_number = models.CharField(max_length=50, unique=True, blank=True, default='')
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='stock_takes')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.stock_take_number} - {self.date}"
    
    def generate_stock_take_number(self):
        """Generate a unique stock take number"""
        timestamp = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        return f"ST-{timestamp}-{random_num}"
    
    def save(self, *args, **kwargs):
        if not self.stock_take_number or self.stock_take_number == '':
            self.stock_take_number = self.generate_stock_take_number()
            # Ensure uniqueness - if duplicate, regenerate
            while StockTake.objects.filter(stock_take_number=self.stock_take_number).exists():
                self.stock_take_number = self.generate_stock_take_number()
        
        super().save(*args, **kwargs)
    
    @property
    def total_discrepancy(self):
        return sum(item.discrepancy_value for item in self.items.all())

class StockTakeItem(models.Model):
    stock_take = models.ForeignKey(StockTake, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    system_quantity = models.IntegerField()
    actual_quantity = models.IntegerField()
    difference = models.IntegerField(default=0)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"{self.stock_take.stock_take_number} - {self.product.name}"
    
    def save(self, *args, **kwargs):
        self.difference = self.actual_quantity - self.system_quantity
        super().save(*args, **kwargs)
    
    @property
    def discrepancy_value(self):
        return self.difference * self.product.price