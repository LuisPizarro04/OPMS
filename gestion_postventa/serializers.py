from rest_framework import serializers
from .models import Recinto, Lugar, Item, Problema, Especialidad, Causa, AlcanceResponsabilidad, SolicitudPostVenta, DetalleRequerimiento, GestionRequerimiento, HistorialRequerimiento, DocumentoPostVenta

class RecintoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recinto
        fields = "__all__"


class LugarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lugar
        fields = "__all__"


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = "__all__"


class ProblemaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Problema
        fields = "__all__"


class EspecialidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Especialidad
        fields = "__all__"


class CausaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Causa
        fields = "__all__"


class AlcanceResponsabilidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlcanceResponsabilidad
        fields = "__all__"


class SolicitudPostVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudPostVenta
        fields = "__all__"


class DetalleRequerimientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleRequerimiento
        fields = "__all__"


class GestionRequerimientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = GestionRequerimiento
        fields = "__all__"


class HistorialRequerimientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialRequerimiento
        fields = "__all__"


class DocumentoPostVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentoPostVenta
        fields = "__all__"


