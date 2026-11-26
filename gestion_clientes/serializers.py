from rest_framework import serializers
from .models import Nacionalidad, AreaProfesion, Profesion, Cliente

class NacionalidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Nacionalidad
        fields = "__all__"


class AreaProfesionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AreaProfesion
        fields = "__all__"


class ProfesionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profesion
        fields = "__all__"


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = "__all__"


