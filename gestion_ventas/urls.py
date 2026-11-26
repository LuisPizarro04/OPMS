from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import VentaCabeceraViewSet, VentaDetalleViewSet, CompromisoUnidadViewSet, HistorialEstadoVentaViewSet, HistorialModificacionVentaViewSet

router = DefaultRouter()
router.register(r"VentaCabecera", VentaCabeceraViewSet, basename="ventacabecera")
router.register(r"VentaDetalle", VentaDetalleViewSet, basename="ventadetalle")
router.register(r"CompromisoUnidad", CompromisoUnidadViewSet, basename="compromisounidad")
router.register(r"HistorialEstadoVenta", HistorialEstadoVentaViewSet, basename="historialestadoventa")
router.register(r"HistorialModificacionVenta", HistorialModificacionVentaViewSet, basename="historialmodificacionventa")

urlpatterns = [path("", include(router.urls))]
