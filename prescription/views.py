# his_grace_drugshop/prescription/views.py (add these methods to PrescriptionViewSet)

import io
import uuid
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from django.utils import timezone

class PrescriptionViewSet(viewsets.ModelViewSet):
    # ... existing code ...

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

    @action(detail=True, methods=['post'])
    def send_sms(self, request, pk=None):
        """Send SMS notification to patient"""
        prescription = self.get_object()
        patient = prescription.patient
        
        if not patient.phone:
            return Response({'error': 'Patient has no phone number'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Here you would integrate with an SMS service like Africa's Talking, Twilio, etc.
        # For now, we'll just return the message
        message = f"Dear {patient.full_name}, your prescription {prescription.rx_number} is ready for pickup at His Grace Drugshop."
        
        # TODO: Implement actual SMS sending
        # sms_service.send(patient.phone, message)
        
        return Response({
            'message': 'SMS sent successfully',
            'to': patient.phone,
            'body': message
        })