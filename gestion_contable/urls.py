from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import BancoViewSet, FormaPagoViewSet, ValorUFViewSet, PagoViewSet, AplicacionPagoViewSet, HistorialPagoViewSet

router = DefaultRouter()
router.register(r"bancos", BancoViewSet, basename="bancos")
router.register(r"formas-pago", FormaPagoViewSet, basename="formas-pago")
router.register(r"valores-uf", ValorUFViewSet, basename="valores-uf")
router.register(r"pagos", PagoViewSet, basename="pagos")
router.register(r"aplicaciones-pago", AplicacionPagoViewSet, basename="aplicaciones-pago")
router.register(r"historial-pagos", HistorialPagoViewSet, basename="historial-pagos")

urlpatterns = [path("", include(router.urls))]
