from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ExpedienteVentaViewSet, DocumentoViewSet, VersionDocumentoViewSet, DocumentoHitoViewSet, DocumentoCampoHitoViewSet, PlantillaDocumentoViewSet, VersionPlantillaViewSet, DocumentoGeneradoViewSet, HistorialEstadoExpedienteViewSet

router = DefaultRouter()
router.register(r"expedientes", ExpedienteVentaViewSet, basename="expedientes")
router.register(r"documentos", DocumentoViewSet, basename="documentos")
router.register(r"versiones-documento", VersionDocumentoViewSet, basename="versiones-documento")
router.register(r"documentos-hito", DocumentoHitoViewSet, basename="documentos-hito")
router.register(r"documentos-campo", DocumentoCampoHitoViewSet, basename="documentos-campo")
router.register(r"plantillas-documento", PlantillaDocumentoViewSet, basename="plantillas-documento")
router.register(r"versiones-plantilla", VersionPlantillaViewSet, basename="versiones-plantilla")
router.register(r"documentos-generados", DocumentoGeneradoViewSet, basename="documentos-generados")
router.register(r"historial-expedientes", HistorialEstadoExpedienteViewSet, basename="historial-expedientes")

urlpatterns = [path("", include(router.urls))]
