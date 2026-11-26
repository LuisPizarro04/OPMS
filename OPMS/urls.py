from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic.base import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from OPMS.admin_views import configuracion

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/configuracion/", configuracion, name="admin_configuracion"),
    path("admin/password_reset/", auth_views.PasswordResetView.as_view(), name="admin_password_reset"),
    path("admin/password_reset/done/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("admin/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("admin/reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("admin/", admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),
    path("api/v1/clientes/", include("gestion_clientes.urls")),
    path("api/v1/empresas/", include("gestion_empresa.urls")),
    path("api/v1/postventa/", include("gestion_postventa.urls")),
    path("api/v1/propiedad/", include("gestion_propiedad.urls")),
    path("api/v1/ventas/", include("gestion_ventas.urls")),
    path("api/v1/operaciones/", include("gestion_operaciones.urls")),
    path("api/v1/documental/", include("gestion_documental.urls")),
    path("api/v1/contable/", include("gestion_contable.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/schema/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
