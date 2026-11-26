from django.urls import reverse_lazy


# ============================================================
# PERMISOS
# ============================================================

def has_perm(permission):
    """
    Retorna un callback compatible con Unfold.
    El elemento del sidebar solo se muestra si el usuario
    posee el permiso indicado.
    """

    def check(request):
        return request.user.has_perm(permission)

    return check


UNFOLD = {

    # ==============================
    # IDENTIDAD
    # ==============================

    "SITE_TITLE": "SARAMS",
    "SITE_HEADER": "SARAMS",
    "SITE_SUBHEADER": "Administra Operaciones",

    "SITE_SYMBOL": "apartment",

    # ==============================
    # COMPORTAMIENTO
    # ==============================

    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "SHOW_BACK_BUTTON": True,

    # ==============================
    # COLORES
    # ==============================

    "COLORS": {
        "primary": {
            "50": "239 246 255",
            "100": "219 234 254",
            "200": "191 219 254",
            "300": "147 197 253",
            "400": "96 165 250",
            "500": "59 130 246",
            "600": "37 99 235",
            "700": "29 78 216",
            "800": "30 64 175",
            "900": "30 58 138",
            "950": "23 37 84",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {"title": 'Principal', "separator": True, "collapsible": True, "items": [
                {"title": 'Inicio', "icon": 'home', "link": reverse_lazy('admin:index')},
                {"title": 'Clientes', "icon": 'groups', "link": reverse_lazy('admin:gestion_clientes_cliente_changelist'), "permission": has_perm('gestion_clientes.view_cliente')},
            ]},
            {"title": 'Propiedades', "separator": True, "collapsible": True, "items": [
                {"title": 'Condominios', "icon": 'apartment', "link": reverse_lazy('admin:gestion_propiedad_condominio_changelist'), "permission": has_perm('gestion_propiedad.view_condominio')},
                {"title": 'Etapas', "icon": 'layers', "link": reverse_lazy('admin:gestion_propiedad_etapa_changelist'), "permission": has_perm('gestion_propiedad.view_etapa')},
                {"title": 'Subetapas', "icon": 'account_tree', "link": reverse_lazy('admin:gestion_propiedad_subetapa_changelist'), "permission": has_perm('gestion_propiedad.view_subetapa')},
                {"title": 'Torres', "icon": 'apartment', "link": reverse_lazy('admin:gestion_propiedad_torre_changelist'), "permission": has_perm('gestion_propiedad.view_torre')},
                {"title": 'Modelos', "icon": 'view_in_ar', "link": reverse_lazy('admin:gestion_propiedad_modelo_changelist'), "permission": has_perm('gestion_propiedad.view_modelo')},
                {"title": 'Departamentos', "icon": 'home_work', "link": reverse_lazy('admin:gestion_propiedad_departamento_changelist'), "permission": has_perm('gestion_propiedad.view_departamento')},
                {"title": 'Bodegas', "icon": 'inventory_2', "link": reverse_lazy('admin:gestion_propiedad_bodega_changelist'), "permission": has_perm('gestion_propiedad.view_bodega')},
                {"title": 'Estacionamientos', "icon": 'local_parking', "link": reverse_lazy('admin:gestion_propiedad_estacionamiento_changelist'), "permission": has_perm('gestion_propiedad.view_estacionamiento')},
                {"title": 'Bloqueos', "icon": 'lock', "link": reverse_lazy('admin:gestion_propiedad_bloqueounidad_changelist'), "permission": has_perm('gestion_propiedad.view_bloqueounidad')},
            ]},
            {"title": 'Ventas', "separator": True, "collapsible": True, "items": [
                {"title": 'Cotizaciones (próximamente)', "icon": 'request_quote', "link": reverse_lazy('admin:gestion_ventas_cotizaciones'), "permission": has_perm('gestion_ventas.view_ventacabecera')},
                {"title": 'Reservas', "icon": 'event_available', "link": reverse_lazy('admin:gestion_ventas_reserva_changelist'), "permission": has_perm('gestion_ventas.view_ventacabecera')},
                {"title": 'Promesas', "icon": 'description', "link": reverse_lazy('admin:gestion_ventas_promesa_changelist'), "permission": has_perm('gestion_ventas.view_ventacabecera')},
                {"title": 'Compromisos de unidades', "icon": 'lock', "link": reverse_lazy('admin:gestion_ventas_compromisounidad_changelist'), "permission": has_perm('gestion_ventas.view_compromisounidad')},
            ]},
            {"title": 'Gestión Operacional', "separator": True, "collapsible": True, "items": [
                {"title": 'Panel operacional', "icon": 'dashboard', "link": reverse_lazy('admin:gestion_operaciones_panel_operacional'), "permission": has_perm('gestion_operaciones.view_ventahito')},
                {"title": 'Procesos', "icon": 'account_tree', "link": reverse_lazy('admin:gestion_operaciones_procesoventa_changelist'), "permission": has_perm('gestion_operaciones.view_procesoventa')},
                {"title": 'Hitos operacionales', "icon": 'task_alt', "link": reverse_lazy('admin:gestion_operaciones_ventahito_changelist'), "permission": has_perm('gestion_operaciones.view_ventahito')},
                {"title": 'Historial de hitos', "icon": 'history', "link": reverse_lazy('admin:gestion_operaciones_historialhito_changelist'), "permission": has_perm('gestion_operaciones.view_historialhito')},
                {"title": 'Compromisos de pago', "icon": 'event', "link": reverse_lazy('admin:gestion_operaciones_compromisopago_changelist'), "permission": has_perm('gestion_operaciones.view_compromisopago')},
            ]},
            {"title": 'Configuración Operacional', "separator": True, "collapsible": True, "items": [
                {"title": 'Tipos de proceso', "icon": 'category', "link": reverse_lazy('admin:gestion_operaciones_tipoproceso_changelist'), "permission": has_perm('gestion_operaciones.view_tipoproceso')},
                {"title": 'Plantillas de proceso', "icon": 'description', "link": reverse_lazy('admin:gestion_operaciones_plantillaproceso_changelist'), "permission": has_perm('gestion_operaciones.view_plantillaproceso')},
                {"title": 'Hitos de plantilla', "icon": 'checklist', "link": reverse_lazy('admin:gestion_operaciones_hitoplantilla_changelist'), "permission": has_perm('gestion_operaciones.view_hitoplantilla')},
                {"title": 'Campos de hitos', "icon": 'edit_note', "link": reverse_lazy('admin:gestion_operaciones_campohitoplantilla_changelist'), "permission": has_perm('gestion_operaciones.view_campohitoplantilla')},
                {"title": 'Opciones de campos', "icon": 'list', "link": reverse_lazy('admin:gestion_operaciones_opcioncampohito_changelist'), "permission": has_perm('gestion_operaciones.view_opcioncampohito')},
            ]},
            {"title": 'Documentos', "separator": True, "collapsible": True, "items": [
                {"title": 'Expedientes', "icon": 'folder', "link": reverse_lazy('admin:gestion_documental_expedienteventa_changelist'), "permission": has_perm('gestion_documental.view_expedienteventa')},
                {"title": 'Documentos', "icon": 'description', "link": reverse_lazy('admin:gestion_documental_documento_changelist'), "permission": has_perm('gestion_documental.view_documento')},
            ]},
            {"title": 'Finanzas', "separator": True, "collapsible": True, "items": [
                {"title": 'Pagos', "icon": 'payments', "link": reverse_lazy('admin:gestion_contable_pago_changelist'), "permission": has_perm('gestion_contable.view_pago')},
                {"title": 'Aplicaciones', "icon": 'receipt', "link": reverse_lazy('admin:gestion_contable_aplicacionpago_changelist'), "permission": has_perm('gestion_contable.view_aplicacionpago')},
                {"title": 'Bancos', "icon": 'account_balance', "link": reverse_lazy('admin:gestion_contable_banco_changelist'), "permission": has_perm('gestion_contable.view_banco')},
                {"title": 'Valor UF', "icon": 'currency_exchange', "link": reverse_lazy('admin:gestion_contable_valoruf_changelist'), "permission": has_perm('gestion_contable.view_valoruf')},
            ]},
            {"title": 'Postventa', "separator": True, "collapsible": True, "items": [
                {"title": 'Solicitudes', "icon": 'construction', "link": reverse_lazy('admin:gestion_postventa_solicitudpostventa_changelist'), "permission": has_perm('gestion_postventa.view_solicitudpostventa')},
                {"title": 'Requerimientos', "icon": 'build', "link": reverse_lazy('admin:gestion_postventa_detallerequerimiento_changelist'), "permission": has_perm('gestion_postventa.view_detallerequerimiento')},
            ]},
            {"title": 'Administración', "separator": True, "collapsible": True, "items": [
                {"title": 'Historial de estados de venta', "icon": 'history', "link": reverse_lazy('admin:gestion_ventas_historialestadoventa_changelist'), "permission": has_perm('gestion_ventas.view_historialestadoventa')},
                {"title": 'Historial de modificaciones de venta', "icon": 'assignment', "link": reverse_lazy('admin:gestion_ventas_historialmodificacionventa_changelist'), "permission": has_perm('gestion_ventas.view_historialmodificacionventa')},
            ]},
            {"title": 'Configuración', "separator": True, "collapsible": True, "items": [
                {"title": 'Administración', "icon": 'settings', "link": reverse_lazy('admin_configuracion')},
            ]},
        ],
    },
}
