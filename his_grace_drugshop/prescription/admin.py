from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils import timezone
from .models import Patient, Prescription, PrescribedDrug


class PrescribedDrugInline(admin.TabularInline):
    """Inline form for prescription drugs"""
    model = PrescribedDrug
    extra = 1
    fields = ['drug_name', 'dosage', 'frequency', 'duration', 'quantity', 'notes']
    classes = ['collapse']


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    """Admin configuration for Patient model"""
    list_display = ['full_name', 'patient_id', 'phone', 'age', 'gender', 'prescription_count', 'created_at']
    list_filter = ['gender', 'created_at']
    search_fields = ['full_name', 'patient_id', 'phone']
    readonly_fields = ['patient_id', 'created_at']
    ordering = ['-created_at']
   
    fieldsets = (
        ('Personal Information', {
            'fields': ('full_name', 'patient_id', 'phone', 'age', 'gender')
        }),
        ('System Information', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
   
    def prescription_count(self, obj):
        """Display number of prescriptions for this patient"""
        count = obj.prescriptions.count()
        url = reverse('admin:prescription_prescription_changelist') + f'?patient__id={obj.id}'
        return format_html('<a href="{}">{} Prescriptions</a>', url, count)
    prescription_count.short_description = 'Prescriptions'
   
    actions = ['export_patients']
   
    def export_patients(self, request, queryset):
        """Export selected patients to CSV"""
        import csv
        from django.http import HttpResponse
       
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="patients.csv"'
       
        writer = csv.writer(response)
        writer.writerow(['Patient ID', 'Full Name', 'Phone', 'Age', 'Gender', 'Created At'])
       
        for patient in queryset:
            writer.writerow([
                patient.patient_id,
                patient.full_name,
                patient.phone,
                patient.age,
                patient.gender,
                patient.created_at.strftime('%Y-%m-%d %H:%M')
            ])
       
        return response
    export_patients.short_description = "Export selected patients to CSV"


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    """Admin configuration for Prescription model"""
    list_display = ['rx_number', 'patient_link', 'date_issued', 'status_badge', 'source_badge',
                    'drug_count', 'prescription_image_preview', 'created_at']
    list_filter = ['status', 'source', 'date_issued', 'created_at']
    search_fields = ['rx_number', 'patient__full_name', 'patient__patient_id',
                     'prescribing_doctor', 'drugs__drug_name']
    readonly_fields = ['rx_number', 'created_at', 'updated_at', 'prescription_image_preview_large']
    inlines = [PrescribedDrugInline]
    ordering = ['-created_at']
    date_hierarchy = 'date_issued'
   
    fieldsets = (
        ('Prescription Information', {
            'fields': ('rx_number', 'patient', 'prescribing_doctor', 'diagnosis_notes',
                      'date_issued', 'status', 'source')
        }),
        ('Dispensing Information', {
            'fields': ('date_dispensed', 'dispensed_by'),
            'classes': ('collapse',)
        }),
        ('Document Image', {
            'fields': ('prescription_image', 'prescription_image_preview_large'),
            'classes': ('wide',)
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
   
    def patient_link(self, obj):
        """Link to patient admin page"""
        url = reverse('admin:prescription_patient_change', args=[obj.patient.id])
        return format_html('<a href="{}">{}</a>', url, obj.patient.full_name)
    patient_link.short_description = 'Patient'
   
    def status_badge(self, obj):
        """Display status with colored badge"""
        colors = {
            'active': 'green',
            'pending': 'orange',
            'dispensed': 'blue',
            'expired': 'red',
        }
        color = colors.get(obj.status, 'gray')
        return format_html('<span style="background-color: {}; padding: 3px 8px; border-radius: 12px; color: white;">{}</span>',
                          color, obj.get_status_display())
    status_badge.short_description = 'Status'
   
    def source_badge(self, obj):
        """Display source with colored badge"""
        colors = {
            'manual': 'gray',
            'upload': 'green',
            'scan': 'blue',
        }
        color = colors.get(obj.source, 'gray')
        return format_html('<span style="background-color: {}; padding: 3px 8px; border-radius: 12px; color: white;">{}</span>',
                          color, obj.get_source_display())
    source_badge.short_description = 'Source'
   
    def drug_count(self, obj):
        """Count of drugs in prescription"""
        count = obj.drugs.count()
        return format_html('<b>{}</b> drugs', count)
    drug_count.short_description = 'Medications'
   
    def prescription_image_preview(self, obj):
        """Small image preview in list view"""
        if obj.prescription_image:
            return format_html('<img src="{}" width="50" height="50" style="border-radius: 5px; object-fit: cover;" />',
                             obj.prescription_image.url)
        return format_html('<span style="color: gray;">No image</span>')
    prescription_image_preview.short_description = 'Preview'
   
    def prescription_image_preview_large(self, obj):
        """Large image preview in detail view"""
        if obj.prescription_image:
            return format_html('<img src="{}" width="300" style="border-radius: 10px; border: 1px solid #ddd;" />',
                             obj.prescription_image.url)
        return "No image uploaded"
    prescription_image_preview_large.short_description = 'Image Preview'
   
    actions = ['mark_as_dispensed', 'mark_as_active', 'mark_as_expired', 'export_prescriptions']
   
    def mark_as_dispensed(self, request, queryset):
        """Bulk action to mark prescriptions as dispensed"""
        updated = queryset.update(status='dispensed', date_dispensed=timezone.now().date())
        self.message_user(request, f'{updated} prescriptions marked as dispensed.')
    mark_as_dispensed.short_description = "Mark selected as dispensed"
   
    def mark_as_active(self, request, queryset):
        """Bulk action to mark prescriptions as active"""
        updated = queryset.update(status='active')
        self.message_user(request, f'{updated} prescriptions marked as active.')
    mark_as_active.short_description = "Mark selected as active"
   
    def mark_as_expired(self, request, queryset):
        """Bulk action to mark prescriptions as expired"""
        updated = queryset.update(status='expired')
        self.message_user(request, f'{updated} prescriptions marked as expired.')
    mark_as_expired.short_description = "Mark selected as expired"
   
    def export_prescriptions(self, request, queryset):
        """Export selected prescriptions to CSV"""
        import csv
        from django.http import HttpResponse
       
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="prescriptions.csv"'
       
        writer = csv.writer(response)
        writer.writerow(['RX Number', 'Patient Name', 'Doctor', 'Date Issued', 'Status',
                        'Source', 'Drugs Count', 'Created At'])
       
        for prescription in queryset:
            writer.writerow([
                prescription.rx_number,
                prescription.patient.full_name,
                prescription.prescribing_doctor,
                prescription.date_issued.strftime('%Y-%m-%d'),
                prescription.get_status_display(),
                prescription.get_source_display(),
                prescription.drugs.count(),
                prescription.created_at.strftime('%Y-%m-%d %H:%M')
            ])
       
        return response
    export_prescriptions.short_description = "Export selected prescriptions to CSV"
   
    def save_model(self, request, obj, form, change):
        """Auto-fill dispensed_by when status changes to dispensed"""
        if obj.status == 'dispensed' and not obj.date_dispensed:
            obj.date_dispensed = timezone.now().date()
            obj.dispensed_by = request.user.get_full_name() or request.user.username
        super().save_model(request, obj, form, change)


@admin.register(PrescribedDrug)
class PrescribedDrugAdmin(admin.ModelAdmin):
    """Admin configuration for PrescribedDrug model"""
    list_display = ['drug_name', 'prescription_link', 'dosage', 'frequency', 'duration', 'quantity']
    list_filter = ['prescription__status']
    search_fields = ['drug_name', 'prescription__rx_number', 'prescription__patient__full_name']
   
    def prescription_link(self, obj):
        """Link to prescription admin page"""
        url = reverse('admin:prescription_prescription_change', args=[obj.prescription.id])
        return format_html('<a href="{}">{}</a>', url, obj.prescription.rx_number)
    prescription_link.short_description = 'Prescription'
