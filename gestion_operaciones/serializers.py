"""Serializadores de consulta para SARAMS 2.0."""
from rest_framework import serializers
from .models import TipoProceso, PlantillaProceso, HitoPlantilla, CampoHitoPlantilla, OpcionCampoHito, ProcesoVenta, VentaHito, ValorHito, HistorialHito, CompromisoPago

class TipoProcesoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoProceso
        fields = "__all__"
        read_only_fields = [field.name for field in TipoProceso._meta.fields]


class PlantillaProcesoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlantillaProceso
        fields = "__all__"
        read_only_fields = [field.name for field in PlantillaProceso._meta.fields]


class HitoPlantillaSerializer(serializers.ModelSerializer):
    class Meta:
        model = HitoPlantilla
        fields = "__all__"
        read_only_fields = [field.name for field in HitoPlantilla._meta.fields]


class CampoHitoPlantillaSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampoHitoPlantilla
        fields = "__all__"
        read_only_fields = [field.name for field in CampoHitoPlantilla._meta.fields]


class OpcionCampoHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = OpcionCampoHito
        fields = "__all__"
        read_only_fields = [field.name for field in OpcionCampoHito._meta.fields]


class ProcesoVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcesoVenta
        fields = "__all__"
        read_only_fields = [field.name for field in ProcesoVenta._meta.fields]


class VentaHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = VentaHito
        fields = "__all__"
        read_only_fields = [field.name for field in VentaHito._meta.fields]


class ValorHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ValorHito
        fields = "__all__"
        read_only_fields = [field.name for field in ValorHito._meta.fields]


class HistorialHitoSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialHito
        fields = "__all__"
        read_only_fields = [field.name for field in HistorialHito._meta.fields]


class CompromisoPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompromisoPago
        fields = "__all__"
        read_only_fields = [field.name for field in CompromisoPago._meta.fields]


