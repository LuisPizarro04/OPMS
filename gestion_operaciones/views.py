"""API autenticada de solo lectura; las escrituras se habilitarán mediante servicios transaccionales."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import TipoProceso, PlantillaProceso, HitoPlantilla, CampoHitoPlantilla, OpcionCampoHito, ProcesoVenta, VentaHito, ValorHito, HistorialHito, CompromisoPago
from .serializers import TipoProcesoSerializer, PlantillaProcesoSerializer, HitoPlantillaSerializer, CampoHitoPlantillaSerializer, OpcionCampoHitoSerializer, ProcesoVentaSerializer, VentaHitoSerializer, ValorHitoSerializer, HistorialHitoSerializer, CompromisoPagoSerializer

class TipoProcesoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TipoProceso.objects.all()
    serializer_class = TipoProcesoSerializer
    permission_classes = [IsAuthenticated]

class PlantillaProcesoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PlantillaProceso.objects.all()
    serializer_class = PlantillaProcesoSerializer
    permission_classes = [IsAuthenticated]

class HitoPlantillaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HitoPlantilla.objects.all()
    serializer_class = HitoPlantillaSerializer
    permission_classes = [IsAuthenticated]

class CampoHitoPlantillaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CampoHitoPlantilla.objects.all()
    serializer_class = CampoHitoPlantillaSerializer
    permission_classes = [IsAuthenticated]

class OpcionCampoHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = OpcionCampoHito.objects.all()
    serializer_class = OpcionCampoHitoSerializer
    permission_classes = [IsAuthenticated]

class ProcesoVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProcesoVenta.objects.all()
    serializer_class = ProcesoVentaSerializer
    permission_classes = [IsAuthenticated]

class VentaHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VentaHito.objects.all()
    serializer_class = VentaHitoSerializer
    permission_classes = [IsAuthenticated]

class ValorHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ValorHito.objects.all()
    serializer_class = ValorHitoSerializer
    permission_classes = [IsAuthenticated]

class HistorialHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialHito.objects.all()
    serializer_class = HistorialHitoSerializer
    permission_classes = [IsAuthenticated]

class CompromisoPagoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CompromisoPago.objects.all()
    serializer_class = CompromisoPagoSerializer
    permission_classes = [IsAuthenticated]

