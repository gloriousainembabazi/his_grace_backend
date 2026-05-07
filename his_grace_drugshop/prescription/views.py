from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Q, Count
from django.utils import timezone
from django.http import HttpResponse
import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from .models import Patient, Prescription, PrescribedDrug
from .serializers import (
    PatientSerializer, PrescriptionSerializer,
    PrescribedDrugSerializer, PrescriptionUploadSerializer
)


class PatientViewSet(viewsets.ModelViewSet):
    queryset = Patient.objects.all().order_by('-created_at')
    serializer_class = PatientSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['full_name', 'patient_id', 'phone']

    @action(detail=True, methods=['get'])
    def prescriptions(self, request, pk=None):
        """Get all prescriptions for a specific patient."""
        patient = self.get_object()
        prescriptions = patient.prescriptions.all()
        serializer = PrescriptionSerializer(prescriptions, many=True, context={'request': request})
        return Response(serializer.data)


class PrescriptionViewSet(viewsets.ModelViewSet):
    queryset = Prescription.objects.select_related('patient').prefetch_related('drugs').all()
    serializer_class = PrescriptionSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['rx_number', 'patient__full_name', 'patient__patient_id',
                     'prescribing_doctor', 'drugs__drug_name']
    ordering_fields = ['created_at', 'date_issued', 'status']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        source_filter = self.request.query_params.get('source')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if source_filter:
            queryset = queryset.filter(source=source_filter)
        return queryset

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request):
        """Upload a scanned or photographed prescription document."""
        serializer = PrescriptionUploadSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            prescription = serializer.save()
            return Response(
                PrescriptionSerializer(prescription, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['patch'])
    def dispense(self, request, pk=None):
        """Mark a prescription as dispensed."""
        prescription = self.get_object()
        prescription.status = 'dispensed'
        prescription.dispensed_by = request.data.get('dispensed_by', '')
        prescription.date_dispensed = timezone.now().date()
        prescription.save()
        serializer = PrescriptionSerializer(prescription, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Dashboard statistics for prescriptions."""
        total = Prescription.objects.count()
        active = Prescription.objects.filter(status='active').count()
        pending = Prescription.objects.filter(status='pending').count()
        dispensed = Prescription.objects.filter(status='dispensed').count()
        expired = Prescription.objects.filter(status='expired').count()
        return Response({
            'total': total,
            'active': active,
            'pending': pending,
            'dispensed': dispensed,
            'expired': expired,
        })

    @action(detail=False, methods=['get'])
    def scan_barcode(self, request):
        """Scan barcode to find prescription or medicine"""
        barcode = request.query_params.get('barcode')
        if not barcode:
            return Response({'error': 'Barcode required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Try to find prescription by RX number
        try:
            prescription = Prescription.objects.get(rx_number=barcode)
            serializer = PrescriptionSerializer(prescription, context={'request': request})
            return Response({
                'found': True,
                'type': 'prescription',
                'data': serializer.data
            })
        except Prescription.DoesNotExist:
            pass
        
        # Try to find patient by patient ID
        try:
            patient = Patient.objects.get(patient_id=barcode)
            serializer = PatientSerializer(patient)
            return Response({
                'found': True,
                'type': 'patient',
                'data': serializer.data
            })
        except Patient.DoesNotExist:
            pass
        
        return Response({'found': False, 'error': 'No matching record found'})

    @action(detail=True, methods=['get'])
    def print_prescription(self, request, pk=None):
        """Generate PDF for prescription printing"""
        prescription = self.get_object()
        
        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.green,
            alignment=1,
            spaceAfter=30
        )
        
        # Header
        elements.append(Paragraph("HIS GRACE DRUGSHOP", title_style))
        elements.append(Paragraph("Prescription", styles['Heading2']))
        elements.append(Spacer(1, 12))
        
        # Prescription Details
        data = [
            ['RX Number:', prescription.rx_number],
            ['Patient Name:', prescription.patient.full_name],
            ['Patient ID:', prescription.patient.patient_id],
            ['Phone:', prescription.patient.phone or 'N/A'],
            ['Doctor:', prescription.prescribing_doctor or 'N/A'],
            ['Date Issued:', prescription.date_issued.strftime('%Y-%m-%d')],
            ['Status:', prescription.status.upper()],
            ['Source:', prescription.get_source_display()],
        ]
        
        table = Table(data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 12))
        
        # Medications
        elements.append(Paragraph("Medications:", styles['Heading3']))
        elements.append(Spacer(1, 6))
        
        drug_data = [['Drug Name', 'Dosage', 'Frequency', 'Duration', 'Quantity']]
        for drug in prescription.drugs.all():
            drug_data.append([
                drug.drug_name,
                drug.dosage or 'N/A',
                drug.frequency or 'N/A',
                drug.duration or 'N/A',
                str(drug.quantity) if drug.quantity else 'N/A'
            ])
        
        drug_table = Table(drug_data, colWidths=[2.2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 0.8*inch])
        drug_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ]))
        elements.append(drug_table)
        
        # Notes
        if prescription.diagnosis_notes:
            elements.append(Spacer(1, 12))
            elements.append(Paragraph("Notes:", styles['Heading3']))
            elements.append(Paragraph(prescription.diagnosis_notes, styles['Normal']))
        
        # Footer
        elements.append(Spacer(1, 30))
        elements.append(Paragraph("Thank you for choosing His Grace Drugshop", styles['Normal']))
        elements.append(Paragraph("Your Health is Our Priority", styles['Normal']))
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        # Return PDF response
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="prescription_{prescription.rx_number}.pdf"'
        return response

    @action(detail=False, methods=['get'])
    def report(self, request):
        """Generate prescription report"""
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = self.get_queryset()
        
        if start_date:
            queryset = queryset.filter(date_issued__gte=start_date)
        if end_date:
            queryset = queryset.filter(date_issued__lte=end_date)
        
        total = queryset.count()
        by_status = {}
        by_source = {}
        top_drugs = {}
        
        # Group by status
        for status_choice in ['active', 'pending', 'dispensed', 'expired']:
            by_status[status_choice] = queryset.filter(status=status_choice).count()
        
        # Group by source
        for source_choice in ['manual', 'upload', 'scan']:
            by_source[source_choice] = queryset.filter(source=source_choice).count()
        
        # Get top prescribed drugs
        top_drug_queryset = PrescribedDrug.objects.filter(
            prescription__in=queryset
        ).values('drug_name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        for drug in top_drug_queryset:
            top_drugs[drug['drug_name']] = drug['count']
        
        return Response({
            'total': total,
            'by_status': by_status,
            'by_source': by_source,
            'top_drugs': top_drugs,
            'period': {
                'start_date': start_date,
                'end_date': end_date
            }
        })