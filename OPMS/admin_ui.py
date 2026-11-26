"""Presentación común para administradores SARAMS 2.0 (sin cambios de datos)."""
from django.db import models
from django import forms


class SARAMSVisualMixin:
    """Agrupa campos en paneles de dos columnas y prioriza relaciones en listados."""
    ui_groups = ()  # (titulo, (campos, ...))
    ui_list_display = ()
    ui_list_filter = ()
    ui_search_fields = ()
    # Campos de auditoría: se presentan al final y nunca se editan aquí
    ui_audit_fields = ('creado_por', 'fecha_creacion', 'fecha_actualizacion',
                       'fecha_cambio', 'fecha_modificacion', 'realizado_por')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Compacta textareas sin alterar validaciones, valores ni modelos."""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        if formfield is not None and isinstance(formfield.widget, forms.Textarea):
            attrs = formfield.widget.attrs
            attrs['rows'] = 2
            attrs['cols'] = 40
            # El usuario puede ampliar verticalmente cuando necesite escribir más.
            old_style = attrs.get('style', '').strip().rstrip(';')
            attrs['style'] = (old_style + '; ' if old_style else '') + 'min-height: 56px; resize: vertical;'
        return formfield

    def _full_width_field(self, name):
        """Los TextField extensos ocupan su propia fila del fieldset."""
        try:
            return isinstance(self.model._meta.get_field(name), models.TextField)
        except (LookupError, AttributeError):
            return False


    def get_list_display(self, request):
        if self.ui_list_display:
            return self.ui_list_display
        return super().get_list_display(request)

    def get_list_filter(self, request):
        if self.ui_list_filter:
            return self.ui_list_filter
        return super().get_list_filter(request)

    def get_search_fields(self, request):
        if self.ui_search_fields:
            return self.ui_search_fields
        return super().get_search_fields(request)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        columns = self.get_list_display(request)
        related = []
        for name in columns:
            try:
                field = self.model._meta.get_field(name)
            except Exception:
                continue
            if isinstance(field, (models.ForeignKey, models.OneToOneField)):
                related.append(name)
        return qs.select_related(*related) if related else qs

    def get_fieldsets(self, request, obj=None):
        if not self.ui_groups:
            return super().get_fieldsets(request, obj)
        # get_fields incluye los campos readonly de acciones y evita excluir
        # controles de los administradores de Ventas y Operaciones.
        # La PK automática no pertenece al formulario de creación. Tampoco
        # debe aparecer como campo de solo lectura agregado por el mixin.
        pk_name = self.model._meta.pk.name
        excluded = set(self.get_exclude(request, obj) or ())
        readonly = set(self.get_readonly_fields(request, obj))
        available = [
            f.name for f in self.model._meta.fields
            if f.editable and not f.primary_key and f.name not in excluded
        ]
        # Mantener las acciones y campos calculados readonly existentes,
        # pero nunca incorporar la clave primaria automática.
        available += [
            name for name in self.get_readonly_fields(request, obj)
            if name != pk_name and name not in excluded and name not in available
        ]
        assigned = set()
        fieldsets = []
        for title, requested in self.ui_groups:
            chosen = [name for name in requested if name in available and name not in assigned]
            if not chosen:
                continue
            assigned.update(chosen)
            rows = []
            pair = []
            for name in chosen:
                if name in readonly or name.startswith('accion_') or self._full_width_field(name):
                    if pair:
                        rows.append(tuple(pair))
                        pair = []
                    rows.append(name)
                else:
                    pair.append(name)
                    if len(pair) == 2:
                        rows.append(tuple(pair))
                        pair = []
            if pair:
                rows.append(tuple(pair))
            fieldsets.append((title, {'fields': tuple(rows)}))
        others = [name for name in available if name not in assigned]
        audit = [name for name in others if name in self.ui_audit_fields]
        extras = [name for name in others if name not in self.ui_audit_fields]
        if extras:
            fieldsets.append(('Información adicional', {'fields': tuple(extras)}))
        if audit:
            fieldsets.append(('Auditoría', {'fields': tuple(audit)}))
        return tuple(fieldsets)
