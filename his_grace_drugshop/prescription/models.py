from django.db import models
import uuid


class Patient(models.Model):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')]

    full_name = models.CharField(max_length=200)
    patient_id = models.CharField(max_length=100, unique=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = 'PT-' + str(uuid.uuid4())[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} ({self.patient_id})"


class Prescription(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('pending', 'Pending'),
        ('expired', 'Expired'),
        ('dispensed', 'Dispensed'),
    ]
    SOURCE_CHOICES = [
        ('manual', 'Manual Entry'),
        ('upload', 'Uploaded Document'),
        ('scan', 'Scanned'),
    ]

    rx_number = models.CharField(max_length=20, unique=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='prescriptions')
    prescribing_doctor = models.CharField(max_length=200, blank=True)
    diagnosis_notes = models.TextField(blank=True)
    date_issued = models.DateField()
    date_dispensed = models.DateField(null=True, blank=True)
    dispensed_by = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='manual')
    prescription_image = models.ImageField(upload_to='prescriptions/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.rx_number:
            count = Prescription.objects.count() + 1
            self.rx_number = f'RX-{count:04d}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.rx_number} - {self.patient.full_name}"

    class Meta:
        ordering = ['-created_at']


class PrescribedDrug(models.Model):
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='drugs')
    drug_name = models.CharField(max_length=200)
    dosage = models.CharField(max_length=100, blank=True)
    frequency = models.CharField(max_length=100, blank=True)
    duration = models.CharField(max_length=100, blank=True)
    quantity = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.drug_name} - {self.prescription.rx_number}"