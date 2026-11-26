"""Administración SARAMS 2.0. Campos seleccionados mediante metadatos del modelo."""
from django.contrib import admin
from django.db import models as django_models
from unfold.admin import ModelAdmin
from .models import Recinto, Lugar, Item, Problema, Especialidad, Causa, AlcanceResponsabilidad, SolicitudPostVenta, DetalleRequerimiento, GestionRequerimiento, HistorialRequerimiento, DocumentoPostVenta


class SARAMSModelAdmin(ModelAdmin):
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


@admin.register(Recinto)
class RecintoAdmin(SARAMSModelAdmin):
    pass


@admin.register(Lugar)
class LugarAdmin(SARAMSModelAdmin):
    pass


@admin.register(Item)
class ItemAdmin(SARAMSModelAdmin):
    pass


@admin.register(Problema)
class ProblemaAdmin(SARAMSModelAdmin):
    pass


@admin.register(Especialidad)
class EspecialidadAdmin(SARAMSModelAdmin):
    pass


@admin.register(Causa)
class CausaAdmin(SARAMSModelAdmin):
    pass


@admin.register(AlcanceResponsabilidad)
class AlcanceResponsabilidadAdmin(SARAMSModelAdmin):
    pass


@admin.register(SolicitudPostVenta)
class SolicitudPostVentaAdmin(SARAMSModelAdmin):
    pass


@admin.register(DetalleRequerimiento)
class DetalleRequerimientoAdmin(SARAMSModelAdmin):
    pass


@admin.register(GestionRequerimiento)
class GestionRequerimientoAdmin(SARAMSModelAdmin):
    pass


@admin.register(HistorialRequerimiento)
class HistorialRequerimientoAdmin(SARAMSModelAdmin):
    pass


@admin.register(DocumentoPostVenta)
class DocumentoPostVentaAdmin(SARAMSModelAdmin):
    pass

