"""API autenticada de solo lectura; las escrituras se habilitarán mediante servicios transaccionales."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Banco, FormaPago, ValorUF, Pago, AplicacionPago, HistorialPago
from .serializers import BancoSerializer, FormaPagoSerializer, ValorUFSerializer, PagoSerializer, AplicacionPagoSerializer, HistorialPagoSerializer

class BancoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Banco.objects.all()
    serializer_class = BancoSerializer
    permission_classes = [IsAuthenticated]

class FormaPagoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FormaPago.objects.all()
    serializer_class = FormaPagoSerializer
    permission_classes = [IsAuthenticated]

class ValorUFViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ValorUF.objects.all()
    serializer_class = ValorUFSerializer
    permission_classes = [IsAuthenticated]

class PagoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Pago.objects.all()
    serializer_class = PagoSerializer
    permission_classes = [IsAuthenticated]

class AplicacionPagoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AplicacionPago.objects.all()
    serializer_class = AplicacionPagoSerializer
    permission_classes = [IsAuthenticated]

class HistorialPagoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialPago.objects.all()
    serializer_class = HistorialPagoSerializer
    permission_classes = [IsAuthenticated]

