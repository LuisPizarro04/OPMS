from rest_framework import serializers
from .models import Condominio, Etapa, SubEtapa, Torre, Modelo, Departamento, Bodega, Estacionamiento, BloqueoUnidad, HistorialAsignacionUnidad

class CondominioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Condominio
        fields = "__all__"

class EtapaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Etapa
        fields = "__all__"

class SubEtapaSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubEtapa
        fields = "__all__"

class TorreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Torre
        fields = "__all__"

class ModeloSerializer(serializers.ModelSerializer):
    class Meta:
        model = Modelo
        fields = "__all__"

class DepartamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = "__all__"

class BodegaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bodega
        fields = "__all__"

class EstacionamientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Estacionamiento
        fields = "__all__"

class BloqueoUnidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = BloqueoUnidad
        fields = "__all__"

class HistorialAsignacionUnidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialAsignacionUnidad
        fields = "__all__"

