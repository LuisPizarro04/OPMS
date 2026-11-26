from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import NacionalidadViewSet, AreaProfesionViewSet, ProfesionViewSet, ClienteViewSet

router = DefaultRouter()
router.register(r"nacionalidades", NacionalidadViewSet, basename="nacionalidades")
router.register(r"areas-profesion", AreaProfesionViewSet, basename="areas-profesion")
router.register(r"profesiones", ProfesionViewSet, basename="profesiones")
router.register(r"clientes", ClienteViewSet, basename="clientes")

urlpatterns = [path("", include(router.urls))]
