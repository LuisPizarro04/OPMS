"""Administración SARAMS 2.0. Campos seleccionados mediante metadatos del modelo."""
from django.contrib import admin
from django.db import models as django_models
from unfold.admin import ModelAdmin
from .models import ExpedienteVenta, HistorialEstadoExpediente, Documento, VersionDocumento, DocumentoHito, DocumentoCampoHito, PlantillaDocumento, VersionPlantilla, DocumentoGenerado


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


@admin.register(ExpedienteVenta)
class ExpedienteVentaAdmin(SARAMSModelAdmin):
    pass


@admin.register(HistorialEstadoExpediente)
class HistorialEstadoExpedienteAdmin(SARAMSModelAdmin):
    pass


@admin.register(Documento)
class DocumentoAdmin(SARAMSModelAdmin):
    pass


@admin.register(VersionDocumento)
class VersionDocumentoAdmin(SARAMSModelAdmin):
    pass


@admin.register(DocumentoHito)
class DocumentoHitoAdmin(SARAMSModelAdmin):
    pass


@admin.register(DocumentoCampoHito)
class DocumentoCampoHitoAdmin(SARAMSModelAdmin):
    pass


@admin.register(PlantillaDocumento)
class PlantillaDocumentoAdmin(SARAMSModelAdmin):
    pass


@admin.register(VersionPlantilla)
class VersionPlantillaAdmin(SARAMSModelAdmin):
    pass


@admin.register(DocumentoGenerado)
class DocumentoGeneradoAdmin(SARAMSModelAdmin):
    pass

