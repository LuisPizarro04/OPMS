from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import CondominioViewSet, EtapaViewSet, SubEtapaViewSet, TorreViewSet, ModeloViewSet, DepartamentoViewSet, BodegaViewSet, EstacionamientoViewSet, BloqueoUnidadViewSet, HistorialAsignacionUnidadViewSet

router = DefaultRouter()
router.register(r"Condominios", CondominioViewSet, basename="condominio")
router.register(r"Etapas", EtapaViewSet, basename="etapa")
router.register(r"Subetapas", SubEtapaViewSet, basename="subetapa")
router.register(r"Torres", TorreViewSet, basename="torre")
router.register(r"Modelos", ModeloViewSet, basename="modelo")
router.register(r"Departamentos", DepartamentoViewSet, basename="departamento")
router.register(r"Bodegas", BodegaViewSet, basename="bodega")
router.register(r"Estacionamientos", EstacionamientoViewSet, basename="estacionamiento")
router.register(r"Bloqueos", BloqueoUnidadViewSet, basename="bloqueounidad")
router.register(r"HistorialAsignaciones", HistorialAsignacionUnidadViewSet, basename="historialasignacionunidad")

urlpatterns = [path("", include(router.urls))]
