from rest_framework import serializers
from .models import VentaCabecera, VentaDetalle, CompromisoUnidad, HistorialEstadoVenta, HistorialModificacionVenta

class VentaCabeceraSerializer(serializers.ModelSerializer):
    class Meta:
        model = VentaCabecera
        fields = "__all__"

class VentaDetalleSerializer(serializers.ModelSerializer):
    class Meta:
        model = VentaDetalle
        fields = "__all__"

class CompromisoUnidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompromisoUnidad
        fields = "__all__"

class HistorialEstadoVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialEstadoVenta
        fields = "__all__"

class HistorialModificacionVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialModificacionVenta
        fields = "__all__"

