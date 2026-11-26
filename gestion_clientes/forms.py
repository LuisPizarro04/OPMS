"""Etiquetas de exportación para una futura integración con django-import-export."""
from unfold.contrib.import_export.forms import SelectableFieldsExportForm


class ClienteExportForm(SelectableFieldsExportForm):
    FIELD_LABELS = {
        "clienteresource_tipo_documento": "Tipo de documento",
        "clienteresource_numero_documento": "Número de documento",
        "clienteresource_nombres_1": "Primer nombre",
        "clienteresource_nombres_2": "Segundo nombre",
        "clienteresource_apellidos_1": "Primer apellido",
        "clienteresource_apellidos_2": "Segundo apellido",
        "clienteresource_correo": "Correo",
        "clienteresource_telefono": "Teléfono",
        "clienteresource_genero": "Género",
        "clienteresource_estado_civil": "Estado civil",
        "clienteresource_fecha_nacimiento": "Fecha de nacimiento",
        "clienteresource_direccion": "Dirección",
        "clienteresource_region": "Región",
        "clienteresource_ciudad": "Ciudad",
        "clienteresource_nivel_educacional": "Nivel educacional",
        "clienteresource_renta": "Renta",
        "clienteresource_id_nacionalidad": "Nacionalidad",
        "clienteresource_id_profesion": "Profesión",
        "clienteresource_tipo_cliente": "Tipo de cliente",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, label in self.FIELD_LABELS.items():
            if field_name in self.fields:
                self.fields[field_name].label = label
        if "format" in self.fields and hasattr(self.fields["format"], "empty_label"):
            self.fields["format"].empty_label = "Seleccionar formato"
