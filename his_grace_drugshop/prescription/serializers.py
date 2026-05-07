from rest_framework import serializers
from .models import Patient, Prescription, PrescribedDrug
from .utils import process_uploaded_image


class PrescribedDrugSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescribedDrug
        fields = ['id', 'drug_name', 'dosage', 'frequency', 'duration', 'quantity', 'notes']


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = ['id', 'full_name', 'patient_id', 'phone', 'age', 'gender', 'created_at']
        read_only_fields = ['patient_id', 'created_at']


class PrescriptionSerializer(serializers.ModelSerializer):
    drugs = PrescribedDrugSerializer(many=True)
    patient = PatientSerializer(read_only=True)
    patient_id = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(), source='patient', write_only=True
    )

    class Meta:
        model = Prescription
        fields = [
            'id', 'rx_number', 'patient', 'patient_id',
            'prescribing_doctor', 'diagnosis_notes',
            'date_issued', 'date_dispensed', 'dispensed_by',
            'status', 'source', 'prescription_image',
            'drugs', 'created_at', 'updated_at'
        ]
        read_only_fields = ['rx_number', 'created_at', 'updated_at']

    def create(self, validated_data):
        drugs_data = validated_data.pop('drugs', [])
        prescription = Prescription.objects.create(**validated_data)
        for drug_data in drugs_data:
            PrescribedDrug.objects.create(prescription=prescription, **drug_data)
        return prescription

    def update(self, instance, validated_data):
        drugs_data = validated_data.pop('drugs', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if drugs_data is not None:
            instance.drugs.all().delete()
            for drug_data in drugs_data:
                PrescribedDrug.objects.create(prescription=instance, **drug_data)
        return instance


class PrescriptionUploadSerializer(serializers.ModelSerializer):
    """Serializer specifically for image/document uploads."""
    patient_name = serializers.CharField(write_only=True)
    patient_phone = serializers.CharField(write_only=True, required=False, allow_blank=True)
    patient_age = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    patient_gender = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Prescription
        fields = ['id', 'rx_number', 'prescription_image', 'date_issued',
                  'source', 'status', 'patient_name', 'patient_phone',
                  'patient_age', 'patient_gender']
        read_only_fields = ['rx_number']

    def create(self, validated_data):
        patient_name = validated_data.pop('patient_name')
        patient_phone = validated_data.pop('patient_phone', '')
        patient_age = validated_data.pop('patient_age', None)
        patient_gender = validated_data.pop('patient_gender', '')
       
        # Process image if present
        if 'prescription_image' in validated_data:
            validated_data['prescription_image'] = process_uploaded_image(validated_data['prescription_image'])
       
        # Get or create patient
        patient, _ = Patient.objects.get_or_create(
            full_name=patient_name,
            defaults={
                'phone': patient_phone,
                'age': patient_age,
                'gender': patient_gender
            }
        )
       
        validated_data['patient'] = patient
        validated_data['source'] = 'upload'
        return Prescription.objects.create(**validated_data)