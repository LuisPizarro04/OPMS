"""API SARAMS 2.0. Escrituras de postventa restringidas hasta implementar servicios transaccionales."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Recinto, Lugar, Item, Problema, Especialidad, Causa, AlcanceResponsabilidad, SolicitudPostVenta, DetalleRequerimiento, GestionRequerimiento, HistorialRequerimiento, DocumentoPostVenta
from .serializers import RecintoSerializer, LugarSerializer, ItemSerializer, ProblemaSerializer, EspecialidadSerializer, CausaSerializer, AlcanceResponsabilidadSerializer, SolicitudPostVentaSerializer, DetalleRequerimientoSerializer, GestionRequerimientoSerializer, HistorialRequerimientoSerializer, DocumentoPostVentaSerializer

class RecintoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Recinto.objects.all()
    serializer_class = RecintoSerializer
    permission_classes = [IsAuthenticated]

class LugarViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Lugar.objects.all()
    serializer_class = LugarSerializer
    permission_classes = [IsAuthenticated]

class ItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated]

class ProblemaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Problema.objects.all()
    serializer_class = ProblemaSerializer
    permission_classes = [IsAuthenticated]

class EspecialidadViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Especialidad.objects.all()
    serializer_class = EspecialidadSerializer
    permission_classes = [IsAuthenticated]

class CausaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Causa.objects.all()
    serializer_class = CausaSerializer
    permission_classes = [IsAuthenticated]

class AlcanceResponsabilidadViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AlcanceResponsabilidad.objects.all()
    serializer_class = AlcanceResponsabilidadSerializer
    permission_classes = [IsAuthenticated]

class SolicitudPostVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SolicitudPostVenta.objects.all()
    serializer_class = SolicitudPostVentaSerializer
    permission_classes = [IsAuthenticated]

class DetalleRequerimientoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DetalleRequerimiento.objects.all()
    serializer_class = DetalleRequerimientoSerializer
    permission_classes = [IsAuthenticated]

class GestionRequerimientoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GestionRequerimiento.objects.all()
    serializer_class = GestionRequerimientoSerializer
    permission_classes = [IsAuthenticated]

class HistorialRequerimientoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialRequerimiento.objects.all()
    serializer_class = HistorialRequerimientoSerializer
    permission_classes = [IsAuthenticated]

class DocumentoPostVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentoPostVenta.objects.all()
    serializer_class = DocumentoPostVentaSerializer
    permission_classes = [IsAuthenticated]

