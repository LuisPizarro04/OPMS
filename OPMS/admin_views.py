"""Vista de configuración de catálogos de SARAMS 2.0."""
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch


@staff_member_required
def configuracion(request):
    enlaces = {
        "empresas": "gestion_empresa_empresa",
        "nacionalidades": "gestion_clientes_nacionalidad",
        "areas_profesion": "gestion_clientes_areaprofesion",
        "profesiones": "gestion_clientes_profesion",
        "bancos": "gestion_contable_banco",
        "formas_pago": "gestion_contable_formapago",
        "valores_uf": "gestion_contable_valoruf",
        "recintos": "gestion_postventa_recinto",
        "lugares": "gestion_postventa_lugar",
        "items": "gestion_postventa_item",
        "problemas": "gestion_postventa_problema",
        "especialidades": "gestion_postventa_especialidad",
        "causas": "gestion_postventa_causa",
        "alcances": "gestion_postventa_alcanceresponsabilidad",
        "etapas": "gestion_propiedad_etapa",
        "usuarios": "auth_user",
        "grupos": "auth_group",
    }
    urls = {}
    for clave, nombre in enlaces.items():
        try:
            urls[clave] = reverse(f"admin:{nombre}_changelist")
        except NoReverseMatch:
            continue
    context = {**admin.site.each_context(request), "title": "Administración", "urls": urls}
    return render(request, "admin/configuracion.html", context)
