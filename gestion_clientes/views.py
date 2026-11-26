"""API SARAMS 2.0. Escrituras de postventa restringidas hasta implementar servicios transaccionales."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Nacionalidad, AreaProfesion, Profesion, Cliente
from .serializers import NacionalidadSerializer, AreaProfesionSerializer, ProfesionSerializer, ClienteSerializer

class NacionalidadViewSet(viewsets.ModelViewSet):
    queryset = Nacionalidad.objects.all()
    serializer_class = NacionalidadSerializer
    permission_classes = [IsAuthenticated]

class AreaProfesionViewSet(viewsets.ModelViewSet):
    queryset = AreaProfesion.objects.all()
    serializer_class = AreaProfesionSerializer
    permission_classes = [IsAuthenticated]

class ProfesionViewSet(viewsets.ModelViewSet):
    queryset = Profesion.objects.all()
    serializer_class = ProfesionSerializer
    permission_classes = [IsAuthenticated]

class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    permission_classes = [IsAuthenticated]

