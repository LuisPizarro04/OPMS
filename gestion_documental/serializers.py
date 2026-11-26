"""Serializadores de consulta para SARAMS 2.0."""
from rest_framework import serializers
from .models import ExpedienteVenta, Documento, VersionDocumento, DocumentoHito, DocumentoCampoHito, PlantillaDocumento, VersionPlantilla, DocumentoGenerado, HistorialEstadoExpediente

class ExpedienteVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpedienteVenta
        fields = "__all__"
        read_only_fields = [field.name for field in ExpedienteVenta._meta.fields]


class DocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Documento
        fields = "__all__"
        read_only_fields = [field.name for field in Documento._meta.fields]


class VersionDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = VersionDocumento
        fields = "__all__"
        read_only_fields = [field.name for field in VersionDocumento._meta.fields]


class DocumentoHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentoHito
        fields = "__all__"
        read_only_fields = [field.name for field in DocumentoHito._meta.fields]


class DocumentoCampoHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentoCampoHito
        fields = "__all__"
        read_only_fields = [field.name for field in DocumentoCampoHito._meta.fields]


class PlantillaDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlantillaDocumento
        fields = "__all__"
        read_only_fields = [field.name for field in PlantillaDocumento._meta.fields]


class VersionPlantillaSerializer(serializers.ModelSerializer):
    class Meta:
        model = VersionPlantilla
        fields = "__all__"
        read_only_fields = [field.name for field in VersionPlantilla._meta.fields]


class DocumentoGeneradoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentoGenerado
        fields = "__all__"
        read_only_fields = [field.name for field in DocumentoGenerado._meta.fields]


class HistorialEstadoExpedienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialEstadoExpediente
        fields = "__all__"
        read_only_fields = [field.name for field in HistorialEstadoExpediente._meta.fields]


