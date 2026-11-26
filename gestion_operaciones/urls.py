from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import TipoProcesoViewSet, PlantillaProcesoViewSet, HitoPlantillaViewSet, CampoHitoPlantillaViewSet, OpcionCampoHitoViewSet, ProcesoVentaViewSet, VentaHitoViewSet, ValorHitoViewSet, HistorialHitoViewSet, CompromisoPagoViewSet

router = DefaultRouter()
router.register(r"tipos-proceso", TipoProcesoViewSet, basename="tipos-proceso")
router.register(r"plantillas-proceso", PlantillaProcesoViewSet, basename="plantillas-proceso")
router.register(r"hitos-plantilla", HitoPlantillaViewSet, basename="hitos-plantilla")
router.register(r"campos-hito", CampoHitoPlantillaViewSet, basename="campos-hito")
router.register(r"opciones-campo", OpcionCampoHitoViewSet, basename="opciones-campo")
router.register(r"procesos-venta", ProcesoVentaViewSet, basename="procesos-venta")
router.register(r"hitos-venta", VentaHitoViewSet, basename="hitos-venta")
router.register(r"valores-hito", ValorHitoViewSet, basename="valores-hito")
router.register(r"historial-hitos", HistorialHitoViewSet, basename="historial-hitos")
router.register(r"compromisos-pago", CompromisoPagoViewSet, basename="compromisos-pago")

urlpatterns = [path("", include(router.urls))]
