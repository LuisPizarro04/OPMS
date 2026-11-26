"""API autenticada de solo lectura; las escrituras se habilitarán mediante servicios transaccionales."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import ExpedienteVenta, Documento, VersionDocumento, DocumentoHito, DocumentoCampoHito, PlantillaDocumento, VersionPlantilla, DocumentoGenerado, HistorialEstadoExpediente
from .serializers import ExpedienteVentaSerializer, DocumentoSerializer, VersionDocumentoSerializer, DocumentoHitoSerializer, DocumentoCampoHitoSerializer, PlantillaDocumentoSerializer, VersionPlantillaSerializer, DocumentoGeneradoSerializer, HistorialEstadoExpedienteSerializer

class ExpedienteVentaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ExpedienteVenta.objects.all()
    serializer_class = ExpedienteVentaSerializer
    permission_classes = [IsAuthenticated]

class DocumentoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Documento.objects.all()
    serializer_class = DocumentoSerializer
    permission_classes = [IsAuthenticated]

class VersionDocumentoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VersionDocumento.objects.all()
    serializer_class = VersionDocumentoSerializer
    permission_classes = [IsAuthenticated]

class DocumentoHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentoHito.objects.all()
    serializer_class = DocumentoHitoSerializer
    permission_classes = [IsAuthenticated]

class DocumentoCampoHitoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentoCampoHito.objects.all()
    serializer_class = DocumentoCampoHitoSerializer
    permission_classes = [IsAuthenticated]

class PlantillaDocumentoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PlantillaDocumento.objects.all()
    serializer_class = PlantillaDocumentoSerializer
    permission_classes = [IsAuthenticated]

class VersionPlantillaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VersionPlantilla.objects.all()
    serializer_class = VersionPlantillaSerializer
    permission_classes = [IsAuthenticated]

class DocumentoGeneradoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentoGenerado.objects.all()
    serializer_class = DocumentoGeneradoSerializer
    permission_classes = [IsAuthenticated]

class HistorialEstadoExpedienteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialEstadoExpediente.objects.all()
    serializer_class = HistorialEstadoExpedienteSerializer
    permission_classes = [IsAuthenticated]

