from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import RecintoViewSet, LugarViewSet, ItemViewSet, ProblemaViewSet, EspecialidadViewSet, CausaViewSet, AlcanceResponsabilidadViewSet, SolicitudPostVentaViewSet, DetalleRequerimientoViewSet, GestionRequerimientoViewSet, HistorialRequerimientoViewSet, DocumentoPostVentaViewSet

router = DefaultRouter()
router.register(r"recintos", RecintoViewSet, basename="recintos")
router.register(r"lugares", LugarViewSet, basename="lugares")
router.register(r"items", ItemViewSet, basename="items")
router.register(r"problemas", ProblemaViewSet, basename="problemas")
router.register(r"especialidades", EspecialidadViewSet, basename="especialidades")
router.register(r"causas", CausaViewSet, basename="causas")
router.register(r"alcances-responsabilidad", AlcanceResponsabilidadViewSet, basename="alcances-responsabilidad")
router.register(r"solicitudes", SolicitudPostVentaViewSet, basename="solicitudes")
router.register(r"requerimientos", DetalleRequerimientoViewSet, basename="requerimientos")
router.register(r"gestiones", GestionRequerimientoViewSet, basename="gestiones")
router.register(r"historial-requerimientos", HistorialRequerimientoViewSet, basename="historial-requerimientos")
router.register(r"documentos", DocumentoPostVentaViewSet, basename="documentos")

urlpatterns = [path("", include(router.urls))]
