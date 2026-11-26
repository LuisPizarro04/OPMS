"""Administración SARAMS 2.0. Campos seleccionados mediante metadatos del modelo."""
from django.contrib import admin
from django.db import models as django_models
from OPMS.admin_ui import SARAMSVisualMixin
from unfold.admin import ModelAdmin
from .models import Condominio, Etapa, SubEtapa, Torre, Modelo, Bodega, Estacionamiento, Departamento, BloqueoUnidad, HistorialAsignacionUnidad


class SARAMSModelAdmin(SARAMSVisualMixin, ModelAdmin):
    list_per_page = 30
    save_on_top = True

    def get_list_display(self, request):
        campos = [f.name for f in self.model._meta.fields if not isinstance(f, django_models.FileField)]
        preferidos = [f.name for f in self.model._meta.fields if f.primary_key]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.DateField, django_models.DateTimeField)) and f.name not in preferidos]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, django_models.ForeignKey) and f.name not in preferidos]
        return tuple(preferidos[:6]) or ("__str__",)

    def get_search_fields(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.TextField)) and not f.choices)[:4]

    def get_list_filter(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, django_models.BooleanField) or (isinstance(f, django_models.CharField) and f.choices))[:4]

    def get_readonly_fields(self, request, obj=None):
        return tuple(f.name for f in self.model._meta.fields if not f.editable)


@admin.register(Condominio)
class CondominioAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_condominio', 'nombre_condominio', 'alias_condominio', 'empresa_vende', 'estado_condominio')
    ui_list_filter = ('estado_condominio', 'empresa_vende')
    ui_search_fields = ('nombre_condominio', 'alias_condominio')
    ui_groups = (('Identificación y proyecto', ('nombre_condominio', 'alias_condominio', 'empresa_vende', 'direccion_proyecto')), ('Condiciones comerciales', ('estado_condominio', 'requiere_bodega_fija', 'requiere_estacionamiento_fijo', 'fecha_venta_condominio')))
    pass


@admin.register(Etapa)
class EtapaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_etapa_condominio', 'nombre_etapa', 'id_condominio')
    ui_list_filter = ('id_condominio',)
    ui_search_fields = ('nombre_etapa', 'id_condominio__nombre_condominio')
    ui_groups = (('Ubicación del proyecto', ('id_condominio', 'nombre_etapa')),)
    pass


@admin.register(SubEtapa)
class SubEtapaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_sub_etapa', 'nombre_sub_etapa', 'etapa')
    ui_list_filter = ('etapa', 'etapa__id_condominio')
    ui_search_fields = ('nombre_sub_etapa', 'etapa__nombre_etapa')
    ui_groups = (('Ubicación del proyecto', ('etapa', 'nombre_sub_etapa')),)
    pass


@admin.register(Torre)
class TorreAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_torre', 'nombre_torre', 'etapa', 'subetapa', 'estado_torre')
    ui_list_filter = ('etapa', 'estado_torre')
    ui_search_fields = ('nombre_torre', 'etapa__nombre_etapa', 'etapa__id_condominio__nombre_condominio')
    ui_groups = (('Identificación y ubicación', ('nombre_torre', 'etapa', 'subetapa')), ('Estado', ('estado_torre',)))
    pass


@admin.register(Modelo)
class ModeloAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_modelo', 'nombre_modelo', 'condominio', 'programa_modelo', 'estado_modelo')
    ui_list_filter = ('condominio', 'estado_modelo')
    ui_search_fields = ('nombre_modelo', 'condominio__nombre_condominio')
    ui_groups = (('Identificación', ('nombre_modelo', 'condominio', 'programa_modelo')), ('Estado', ('estado_modelo',)))
    pass


@admin.register(Bodega)
class BodegaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_bodega', 'numero_bodega', 'condominio', 'precio_uf', 'habilitada_venta')
    ui_list_filter = ('condominio', 'habilitada_venta')
    ui_search_fields = ('numero_bodega', 'condominio__nombre_condominio', 'rol_bodega')
    ui_groups = (('Identificación y ubicación', ('numero_bodega', 'condominio', 'rol_bodega')), ('Superficie y precio', ('superficie_m2', 'precio_uf', 'habilitada_venta')))
    pass


@admin.register(Estacionamiento)
class EstacionamientoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_estacionamiento', 'numero_estacionamiento', 'condominio', 'precio_uf', 'habilitado_venta')
    ui_list_filter = ('condominio', 'habilitado_venta')
    ui_search_fields = ('numero_estacionamiento', 'condominio__nombre_condominio', 'rol_estacionamiento')
    ui_groups = (('Identificación y ubicación', ('numero_estacionamiento', 'condominio', 'rol_estacionamiento')), ('Superficie y precio', ('superficie_m2', 'precio_uf', 'habilitado_venta')))
    pass


@admin.register(Departamento)
class DepartamentoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_departamento', 'numero_departamento', 'torre', 'modelo', 'precio_lista_uf', 'habilitado_venta')
    ui_list_filter = ('torre', 'modelo', 'habilitado_venta')
    ui_search_fields = ('numero_departamento', 'torre__nombre_torre', 'torre__etapa__id_condominio__nombre_condominio', 'rol_departamento')
    ui_groups = (('Identificación y ubicación', ('numero_departamento', 'torre', 'modelo', 'rol_departamento', 'piso', 'orientacion')), ('Superficies', ('superficie_vivienda_m2', 'superficie_terraza_m2', 'superficie_total_m2', 'prorrateo')), ('Unidades asociadas', ('bodega_fija', 'estacionamiento_fijo')), ('Valores comerciales', ('precio_inicial_uf', 'precio_lista_uf', 'descuento_maximo_porcentaje', 'valor_cchc', 'fondo_puesta_marcha', 'habilitado_venta')))
    pass


@admin.register(BloqueoUnidad)
class BloqueoUnidadAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_bloqueo', 'departamento', 'bodega', 'estacionamiento', 'motivo', 'fecha_inicio', 'fecha_fin')
    ui_list_filter = ('motivo',)
    ui_search_fields = ('departamento__numero_departamento', 'bodega__numero_bodega', 'estacionamiento__numero_estacionamiento')
    ui_groups = (('Unidad bloqueada', ('departamento', 'bodega', 'estacionamiento')), ('Motivo y vigencia', ('motivo', 'descripcion', 'fecha_inicio', 'fecha_fin')))
    pass


@admin.register(HistorialAsignacionUnidad)
class HistorialAsignacionUnidadAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_historial', 'departamento', 'tipo_unidad', 'motivo', 'fecha_cambio')
    ui_list_filter = ('tipo_unidad',)
    ui_search_fields = ('departamento__numero_departamento',)
    ui_groups = (('Referencia', ('departamento', 'tipo_unidad')), ('Asignación anterior y nueva', ('bodega_anterior', 'bodega_nueva', 'estacionamiento_anterior', 'estacionamiento_nuevo')), ('Auditoría', ('motivo', 'realizado_por', 'fecha_cambio')))
    pass

