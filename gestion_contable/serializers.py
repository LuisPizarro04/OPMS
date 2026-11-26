"""Serializadores de consulta para SARAMS 2.0."""
from rest_framework import serializers
from .models import Banco, FormaPago, ValorUF, Pago, AplicacionPago, HistorialPago

class BancoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banco
        fields = "__all__"
        read_only_fields = [field.name for field in Banco._meta.fields]


class FormaPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormaPago
        fields = "__all__"
        read_only_fields = [field.name for field in FormaPago._meta.fields]


class ValorUFSerializer(serializers.ModelSerializer):
    class Meta:
        model = ValorUF
        fields = "__all__"
        read_only_fields = [field.name for field in ValorUF._meta.fields]


class PagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pago
        fields = "__all__"
        read_only_fields = [field.name for field in Pago._meta.fields]


class AplicacionPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AplicacionPago
        fields = "__all__"
        read_only_fields = [field.name for field in AplicacionPago._meta.fields]


class HistorialPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialPago
        fields = "__all__"
        read_only_fields = [field.name for field in HistorialPago._meta.fields]


