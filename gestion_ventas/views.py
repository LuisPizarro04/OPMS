# Las altas y transiciones de ventas se implementarán en servicios transaccionales.
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import VentaCabecera, VentaDetalle, CompromisoUnidad, HistorialEstadoVenta, HistorialModificacionVenta
from .serializers import VentaCabeceraSerializer, VentaDetalleSerializer, CompromisoUnidadSerializer, HistorialEstadoVentaSerializer, HistorialModificacionVentaSerializer

class VentaCabeceraViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VentaCabecera.objects.all()
    serializer_class = VentaCabeceraSerializer
    permission_classes = [IsAuthenticated]

class VentaDetalleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VentaDetalle.objects.all()
    serializer_class = VentaDetalleSerializer
    permission_classes = [IsAuthenticated]

class CompromisoUnidadViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CompromisoUnidad.objects.all()
    serializer_class = CompromisoUnidadSerializer
    permission_classes = [IsAuthenticated]

class HistorialEstadoVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialEstadoVenta.objects.all()
    serializer_class = HistorialEstadoVentaSerializer
    permission_classes = [IsAuthenticated]

class HistorialModificacionVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialModificacionVenta.objects.all()
    serializer_class = HistorialModificacionVentaSerializer
    permission_classes = [IsAuthenticated]

