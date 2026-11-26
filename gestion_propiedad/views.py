from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Condominio, Etapa, SubEtapa, Torre, Modelo, Departamento, Bodega, Estacionamiento, BloqueoUnidad, HistorialAsignacionUnidad
from .serializers import CondominioSerializer, EtapaSerializer, SubEtapaSerializer, TorreSerializer, ModeloSerializer, DepartamentoSerializer, BodegaSerializer, EstacionamientoSerializer, BloqueoUnidadSerializer, HistorialAsignacionUnidadSerializer

class CondominioViewSet(viewsets.ModelViewSet):
    queryset = Condominio.objects.all()
    serializer_class = CondominioSerializer
    permission_classes = [IsAuthenticated]

class EtapaViewSet(viewsets.ModelViewSet):
    queryset = Etapa.objects.all()
    serializer_class = EtapaSerializer
    permission_classes = [IsAuthenticated]

class SubEtapaViewSet(viewsets.ModelViewSet):
    queryset = SubEtapa.objects.all()
    serializer_class = SubEtapaSerializer
    permission_classes = [IsAuthenticated]

class TorreViewSet(viewsets.ModelViewSet):
    queryset = Torre.objects.all()
    serializer_class = TorreSerializer
    permission_classes = [IsAuthenticated]

class ModeloViewSet(viewsets.ModelViewSet):
    queryset = Modelo.objects.all()
    serializer_class = ModeloSerializer
    permission_classes = [IsAuthenticated]

class DepartamentoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Departamento.objects.all()
    serializer_class = DepartamentoSerializer
    permission_classes = [IsAuthenticated]

class BodegaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Bodega.objects.all()
    serializer_class = BodegaSerializer
    permission_classes = [IsAuthenticated]

class EstacionamientoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Estacionamiento.objects.all()
    serializer_class = EstacionamientoSerializer
    permission_classes = [IsAuthenticated]

class BloqueoUnidadViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BloqueoUnidad.objects.all()
    serializer_class = BloqueoUnidadSerializer
    permission_classes = [IsAuthenticated]

class HistorialAsignacionUnidadViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistorialAsignacionUnidad.objects.all()
    serializer_class = HistorialAsignacionUnidadSerializer
    permission_classes = [IsAuthenticated]

