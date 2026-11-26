
import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q

from gestion_operaciones.models import ValorHito, VentaHito
from gestion_ventas.models import VentaCabecera


class ExpedienteVenta(models.Model):

    class EstadoExpediente(models.TextChoices):
        ABIERTO = "ABIERTO", "Abierto"
        CERRADO = "CERRADO", "Cerrado"
        ARCHIVADO = "ARCHIVADO", "Archivado"

    # Identificación
    id_expediente = models.BigAutoField(primary_key=True)
    venta = models.OneToOneField(VentaCabecera, on_delete=models.PROTECT, related_name="expediente_documental", verbose_name="Venta")

    # Estado documental
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoExpediente.choices, default=EstadoExpediente.ABIERTO)
    fecha_cierre = models.DateTimeField(verbose_name="Fecha de cierre", null=True, blank=True)
    fecha_archivo = models.DateTimeField(verbose_name="Fecha de archivo", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="expedientes_documentales_creados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.estado == self.EstadoExpediente.CERRADO and not self.fecha_cierre:
            errores["fecha_cierre"] = "Debe registrar la fecha de cierre del expediente."

        if self.estado == self.EstadoExpediente.ABIERTO and self.fecha_cierre:
            errores["fecha_cierre"] = "Un expediente abierto no puede tener fecha de cierre."

        if self.estado == self.EstadoExpediente.ARCHIVADO and not self.fecha_archivo:
            errores["fecha_archivo"] = "Debe registrar la fecha de archivo."

        if self.estado != self.EstadoExpediente.ARCHIVADO and self.fecha_archivo:
            errores["fecha_archivo"] = "Solo los expedientes archivados pueden tener fecha de archivo."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "expedientes_venta"
        verbose_name = "Expediente documental de venta"
        verbose_name_plural = "Expedientes documentales de ventas"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"Expediente #{self.id_expediente} - Venta #{self.venta_id}"


class HistorialEstadoExpediente(models.Model):

    class TipoMovimiento(models.TextChoices):
        CREACION = "CREACION", "Creación"
        CIERRE = "CIERRE", "Cierre"
        REAPERTURA = "REAPERTURA", "Reapertura"
        ARCHIVO = "ARCHIVO", "Archivo"

    id_historial = models.BigAutoField(primary_key=True)
    expediente = models.ForeignKey(ExpedienteVenta, on_delete=models.PROTECT, related_name="historial_estados", verbose_name="Expediente")
    tipo_movimiento = models.CharField(verbose_name="Movimiento", max_length=20, choices=TipoMovimiento.choices)
    estado_anterior = models.CharField(verbose_name="Estado anterior", max_length=20, choices=ExpedienteVenta.EstadoExpediente.choices, blank=True, default="")
    estado_nuevo = models.CharField(verbose_name="Estado nuevo", max_length=20, choices=ExpedienteVenta.EstadoExpediente.choices)
    motivo = models.TextField(verbose_name="Motivo", blank=True, default="")
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="movimientos_expedientes_documentales")
    fecha_movimiento = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        errores = {}
        transiciones = {
            self.TipoMovimiento.CREACION: ("", ExpedienteVenta.EstadoExpediente.ABIERTO),
            self.TipoMovimiento.CIERRE: (ExpedienteVenta.EstadoExpediente.ABIERTO, ExpedienteVenta.EstadoExpediente.CERRADO),
            self.TipoMovimiento.REAPERTURA: (ExpedienteVenta.EstadoExpediente.CERRADO, ExpedienteVenta.EstadoExpediente.ABIERTO),
            self.TipoMovimiento.ARCHIVO: (ExpedienteVenta.EstadoExpediente.CERRADO, ExpedienteVenta.EstadoExpediente.ARCHIVADO),
        }
        esperado = transiciones.get(self.tipo_movimiento)
        if esperado and (self.estado_anterior, self.estado_nuevo) != esperado:
            errores["estado_nuevo"] = "Los estados no corresponden al movimiento indicado."
        if self.tipo_movimiento != self.TipoMovimiento.CREACION and not self.motivo.strip():
            errores["motivo"] = "Debe registrar el motivo del movimiento."
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "historial_estados_expediente"
        verbose_name = "Historial de estado de expediente"
        verbose_name_plural = "Historial de estados de expedientes"
        ordering = ["-fecha_movimiento", "-id_historial"]
        indexes = [models.Index(fields=["expediente", "-fecha_movimiento"], name="idx_hist_exp_fecha")]

    def __str__(self):
        return f"Expediente #{self.expediente_id} - {self.get_tipo_movimiento_display()}"


class Documento(models.Model):

    class CategoriaDocumento(models.TextChoices):
        COMERCIAL = "COMERCIAL", "Comercial"
        OPERACIONAL = "OPERACIONAL", "Operacional"
        LEGAL = "LEGAL", "Legal"
        FINANCIERO = "FINANCIERO", "Financiero"
        ADMINISTRATIVO = "ADMINISTRATIVO", "Administrativo"
        OTRO = "OTRO", "Otro"

    class EstadoDocumento(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        BORRADOR = "BORRADOR", "Borrador"
        EN_REVISION = "EN_REVISION", "En revisión"
        VIGENTE = "VIGENTE", "Vigente"
        FIRMADO = "FIRMADO", "Firmado"
        REEMPLAZADO = "REEMPLAZADO", "Reemplazado"
        ANULADO = "ANULADO", "Anulado"

    class OrigenDocumento(models.TextChoices):
        CARGADO = "CARGADO", "Cargado manualmente"
        GENERADO = "GENERADO", "Generado por SARAMS"
        EXTERNO = "EXTERNO", "Sistema externo"

    # Identificación
    id_documento = models.BigAutoField(primary_key=True)
    expediente = models.ForeignKey(ExpedienteVenta, on_delete=models.PROTECT, related_name="documentos", verbose_name="Expediente")

    # Información del documento
    codigo = models.CharField(verbose_name="Código", max_length=80)
    nombre = models.CharField(verbose_name="Nombre del documento", max_length=200)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")
    categoria = models.CharField(verbose_name="Categoría", max_length=30, choices=CategoriaDocumento.choices)
    origen = models.CharField(verbose_name="Origen", max_length=20, choices=OrigenDocumento.choices, default=OrigenDocumento.CARGADO)

    # Estado documental
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoDocumento.choices, default=EstadoDocumento.PENDIENTE)
    obligatorio = models.BooleanField(verbose_name="Documento obligatorio", default=False)
    fecha_documento = models.DateField(verbose_name="Fecha del documento", null=True, blank=True)
    fecha_vencimiento = models.DateField(verbose_name="Fecha de vencimiento", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="documentos_creados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.expediente_id and self.expediente.estado != ExpedienteVenta.EstadoExpediente.ABIERTO:
            errores["expediente"] = "El expediente debe estar abierto para modificar documentos."

        if self.fecha_documento and self.fecha_vencimiento:
            if self.fecha_vencimiento < self.fecha_documento:
                errores["fecha_vencimiento"] = "El vencimiento no puede ser anterior a la fecha del documento."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "documentos"
        verbose_name = "Documento"
        verbose_name_plural = "Documentos"
        ordering = ["expediente", "nombre", "-fecha_creacion"]
        constraints = [
            models.UniqueConstraint(fields=["expediente", "codigo"], name="unique_codigo_documento_expediente")
        ]

    def __str__(self):
        return f"{self.nombre} - Venta #{self.expediente.venta_id}"



def ruta_archivo_documental(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    return f"documentos/ventas/{instance.documento.expediente.venta_id}/documentos/{instance.documento_id}/{instance.numero_version}/{os.urandom(16).hex()}{extension}"


class VersionDocumento(models.Model):

    class EstadoVersion(models.TextChoices):
        BORRADOR = "BORRADOR", "Borrador"
        VIGENTE = "VIGENTE", "Vigente"
        REEMPLAZADA = "REEMPLAZADA", "Reemplazada"
        ANULADA = "ANULADA", "Anulada"

    # Identificación
    id_version_documento = models.BigAutoField(primary_key=True)
    documento = models.ForeignKey(Documento, on_delete=models.PROTECT, related_name="versiones", verbose_name="Documento")
    numero_version = models.PositiveIntegerField(verbose_name="Número de versión")

    # Archivo
    archivo = models.FileField(verbose_name="Archivo", upload_to=ruta_archivo_documental, validators=[FileExtensionValidator(allowed_extensions=["pdf", "docx", "xlsx", "jpg", "jpeg", "png"])])
    nombre_original = models.CharField(verbose_name="Nombre original", max_length=255)
    extension = models.CharField(verbose_name="Extensión", max_length=10)
    tipo_mime = models.CharField(verbose_name="Tipo MIME", max_length=100)
    tamano_bytes = models.PositiveBigIntegerField(verbose_name="Tamaño en bytes")
    hash_sha256 = models.CharField(verbose_name="Hash SHA-256", max_length=64)

    # Versionamiento
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoVersion.choices, default=EstadoVersion.BORRADOR)
    motivo_version = models.TextField(verbose_name="Motivo de la versión", blank=True, default="")
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="versiones_documentales_creadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.documento_id and self.documento.expediente.estado != ExpedienteVenta.EstadoExpediente.ABIERTO:
            errores["documento"] = "El expediente debe estar abierto para modificar versiones."

        if self.numero_version is not None and self.numero_version < 1:
            errores["numero_version"] = "El número de versión debe ser mayor o igual a 1."

        if self.tamano_bytes is not None and self.tamano_bytes <= 0:
            errores["tamano_bytes"] = "El archivo debe tener un tamaño mayor que cero."

        if self.hash_sha256 and (len(self.hash_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in self.hash_sha256)):
            errores["hash_sha256"] = "El hash SHA-256 debe contener 64 caracteres hexadecimales."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "versiones_documento"
        verbose_name = "Versión de documento"
        verbose_name_plural = "Versiones de documentos"
        ordering = ["documento", "-numero_version"]
        constraints = [
            models.UniqueConstraint(fields=["documento", "numero_version"], name="unique_numero_version_documento"),
            models.UniqueConstraint(fields=["documento"], condition=Q(estado="VIGENTE"), name="unique_version_vigente_documento"),
            models.CheckConstraint(condition=Q(numero_version__gte=1), name="version_documento_numero_positivo"),
            models.CheckConstraint(condition=Q(tamano_bytes__gt=0), name="version_documento_tamano_positivo")
        ]

    def __str__(self):
        return f"{self.documento.nombre} - Versión {self.numero_version}"



class DocumentoHito(models.Model):

    class TipoRelacion(models.TextChoices):
        REQUERIDO = "REQUERIDO", "Documento requerido"
        RESPALDO = "RESPALDO", "Documento de respaldo"
        GENERADO = "GENERADO", "Documento generado"
        REFERENCIA = "REFERENCIA", "Documento de referencia"

    # Identificación
    id_documento_hito = models.BigAutoField(primary_key=True)
    documento = models.ForeignKey(Documento, on_delete=models.PROTECT, related_name="relaciones_hitos", verbose_name="Documento")
    venta_hito = models.ForeignKey(VentaHito, on_delete=models.PROTECT, related_name="documentos_asociados", verbose_name="Hito operacional")

    # Configuración de la relación
    tipo_relacion = models.CharField(verbose_name="Tipo de relación", max_length=20, choices=TipoRelacion.choices, default=TipoRelacion.RESPALDO)
    obligatorio = models.BooleanField(verbose_name="Obligatorio para el hito", default=False)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="relaciones_documentos_hitos_creadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.documento_id and self.documento.expediente.estado != ExpedienteVenta.EstadoExpediente.ABIERTO:
            errores["documento"] = "El expediente debe estar abierto para asociar documentos."

        # El documento y el hito deben pertenecer a la misma venta
        if self.documento_id and self.venta_hito_id:
            venta_documento_id = self.documento.expediente.venta_id
            venta_hito_id = self.venta_hito.proceso.venta_id

            if venta_documento_id != venta_hito_id:
                errores["documento"] = "El documento y el hito operacional deben pertenecer a la misma venta."

        # Consistencia de obligatoriedad
        if self.tipo_relacion == self.TipoRelacion.REQUERIDO and not self.obligatorio:
            errores["obligatorio"] = "Un documento requerido debe marcarse como obligatorio."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "documentos_hitos"
        verbose_name = "Documento asociado a hito"
        verbose_name_plural = "Documentos asociados a hitos"
        ordering = ["venta_hito", "fecha_creacion"]
        constraints = [
            models.UniqueConstraint(fields=["documento", "venta_hito"], name="unique_documento_por_hito"),
            models.CheckConstraint(condition=~Q(tipo_relacion="REQUERIDO") | Q(obligatorio=True), name="documento_hito_requerido_obligatorio")
        ]

    def __str__(self):
        return f"{self.documento.nombre} - {self.venta_hito.nombre}"



class DocumentoCampoHito(models.Model):

    # Identificación
    id_documento_campo_hito = models.BigAutoField(primary_key=True)
    valor_hito = models.ForeignKey(ValorHito, on_delete=models.PROTECT, related_name="documentos_asociados", verbose_name="Campo del hito")
    documento = models.ForeignKey(Documento, on_delete=models.PROTECT, related_name="relaciones_campos_hitos", verbose_name="Documento")

    # Información de la asociación
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="documentos_campos_hitos_creados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.documento_id and self.documento.expediente.estado != ExpedienteVenta.EstadoExpediente.ABIERTO:
            errores["documento"] = "El expediente debe estar abierto para asociar documentos."

        # Validar que el campo dinámico sea de tipo DOCUMENTO
        if self.valor_hito_id:
            if self.valor_hito.tipo_dato != "DOCUMENTO":
                errores["valor_hito"] = "Solo se pueden asociar documentos a campos de tipo DOCUMENTO."

        # Validar que el documento pertenezca a la misma venta
        if self.valor_hito_id and self.documento_id:
            venta_campo_id = self.valor_hito.venta_hito.proceso.venta_id
            venta_documento_id = self.documento.expediente.venta_id

            if venta_campo_id != venta_documento_id:
                errores["documento"] = "El documento debe pertenecer a la misma venta que el campo del hito."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "documentos_campos_hitos"
        verbose_name = "Documento asociado a campo de hito"
        verbose_name_plural = "Documentos asociados a campos de hitos"
        ordering = ["valor_hito", "fecha_creacion"]
        constraints = [
            models.UniqueConstraint(fields=["valor_hito", "documento"], name="unique_documento_campo_hito")
        ]

    def __str__(self):
        return f"{self.valor_hito.nombre} - {self.documento.nombre}"


class PlantillaDocumento(models.Model):

    class CategoriaPlantilla(models.TextChoices):
        COMERCIAL = "COMERCIAL", "Comercial"
        OPERACIONAL = "OPERACIONAL", "Operacional"
        LEGAL = "LEGAL", "Legal"
        FINANCIERO = "FINANCIERO", "Financiero"
        ADMINISTRATIVO = "ADMINISTRATIVO", "Administrativo"
        OTRO = "OTRO", "Otro"

    class FormatoSalida(models.TextChoices):
        PDF = "PDF", "PDF"
        DOCX = "DOCX", "Word (DOCX)"
        XLSX = "XLSX", "Excel (XLSX)"

    # Identificación
    id_plantilla_documento = models.BigAutoField(primary_key=True)
    codigo = models.CharField(verbose_name="Código", max_length=80, unique=True)
    nombre = models.CharField(verbose_name="Nombre", max_length=200)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")

    # Clasificación
    categoria = models.CharField(verbose_name="Categoría", max_length=30, choices=CategoriaPlantilla.choices)
    formato_salida = models.CharField(verbose_name="Formato de salida", max_length=10, choices=FormatoSalida.choices, default=FormatoSalida.PDF)

    # Configuración
    activa = models.BooleanField(verbose_name="Activa", default=True)
    requiere_aprobacion = models.BooleanField(verbose_name="Requiere aprobación", default=False)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="plantillas_documentales_creadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if isinstance(self.codigo, str):
            self.codigo = self.codigo.strip().upper()
            if not self.codigo:
                errores["codigo"] = "Debe ingresar un código válido."

        if isinstance(self.nombre, str):
            self.nombre = self.nombre.strip()
            if not self.nombre:
                errores["nombre"] = "Debe ingresar un nombre válido."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "plantillas_documento"
        verbose_name = "Plantilla documental"
        verbose_name_plural = "Plantillas documentales"
        ordering = ["categoria", "nombre"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"



def ruta_archivo_plantilla(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    return f"documentos/plantillas/{instance.plantilla_id}/versiones/{instance.numero_version}/{os.urandom(16).hex()}{extension}"


class VersionPlantilla(models.Model):

    class EstadoVersion(models.TextChoices):
        BORRADOR = "BORRADOR", "Borrador"
        PUBLICADA = "PUBLICADA", "Publicada"
        OBSOLETA = "OBSOLETA", "Obsoleta"
        ANULADA = "ANULADA", "Anulada"

    # Identificación
    id_version_plantilla = models.BigAutoField(primary_key=True)
    plantilla = models.ForeignKey(PlantillaDocumento, on_delete=models.PROTECT, related_name="versiones", verbose_name="Plantilla documental")
    numero_version = models.PositiveIntegerField(verbose_name="Número de versión")

    # Archivo de plantilla
    archivo = models.FileField(verbose_name="Archivo de plantilla", upload_to=ruta_archivo_plantilla, validators=[FileExtensionValidator(allowed_extensions=["docx", "xlsx", "html"])])
    nombre_original = models.CharField(verbose_name="Nombre original", max_length=255)
    extension = models.CharField(verbose_name="Extensión", max_length=10)
    tipo_mime = models.CharField(verbose_name="Tipo MIME", max_length=100)
    tamano_bytes = models.PositiveBigIntegerField(verbose_name="Tamaño en bytes")
    hash_sha256 = models.CharField(verbose_name="Hash SHA-256", max_length=64)

    # Control de versiones
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoVersion.choices, default=EstadoVersion.BORRADOR)
    descripcion_cambios = models.TextField(verbose_name="Descripción de cambios", blank=True, default="")
    fecha_publicacion = models.DateTimeField(verbose_name="Fecha de publicación", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="versiones_plantillas_creadas", null=True, blank=True)
    publicado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="versiones_plantillas_publicadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.numero_version is not None and self.numero_version < 1:
            errores["numero_version"] = "El número de versión debe ser mayor o igual a 1."

        if self.tamano_bytes is not None and self.tamano_bytes <= 0:
            errores["tamano_bytes"] = "El archivo debe tener un tamaño mayor que cero."

        if self.hash_sha256 and (len(self.hash_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in self.hash_sha256)):
            errores["hash_sha256"] = "El hash SHA-256 debe contener 64 caracteres hexadecimales."

        if self.estado == self.EstadoVersion.PUBLICADA:
            if not self.fecha_publicacion:
                errores["fecha_publicacion"] = "Una versión publicada debe tener fecha de publicación."

            if not self.publicado_por_id:
                errores["publicado_por"] = "Debe identificar al usuario que publicó la versión."

        if self.estado == self.EstadoVersion.BORRADOR and self.fecha_publicacion:
            errores["fecha_publicacion"] = "Una versión en borrador no puede tener fecha de publicación."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "versiones_plantilla_documento"
        verbose_name = "Versión de plantilla documental"
        verbose_name_plural = "Versiones de plantillas documentales"
        ordering = ["plantilla", "-numero_version"]
        constraints = [
            models.UniqueConstraint(fields=["plantilla", "numero_version"], name="unique_numero_version_plantilla"),
            models.UniqueConstraint(fields=["plantilla"], condition=Q(estado="PUBLICADA"), name="unique_plantilla_version_publicada"),
            models.CheckConstraint(condition=Q(numero_version__gte=1), name="version_plantilla_numero_positivo"),
            models.CheckConstraint(condition=Q(tamano_bytes__gt=0), name="version_plantilla_tamano_positivo")
        ]

    def __str__(self):
        return f"{self.plantilla.nombre} - Versión {self.numero_version}"


class DocumentoGenerado(models.Model):

    class EstadoGeneracion(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        PROCESANDO = "PROCESANDO", "Procesando"
        GENERADO = "GENERADO", "Generado"
        ERROR = "ERROR", "Error"

    # Identificación
    id_documento_generado = models.BigAutoField(primary_key=True)
    documento = models.ForeignKey(Documento, on_delete=models.PROTECT, related_name="generaciones", verbose_name="Documento")
    version_plantilla = models.ForeignKey(VersionPlantilla, on_delete=models.PROTECT, related_name="documentos_generados", verbose_name="Versión de plantilla")
    version_documento = models.OneToOneField(VersionDocumento, on_delete=models.PROTECT, related_name="generacion_origen", verbose_name="Archivo generado", null=True, blank=True)

    # Información de generación
    estado = models.CharField(verbose_name="Estado de generación", max_length=20, choices=EstadoGeneracion.choices, default=EstadoGeneracion.PENDIENTE)
    datos_utilizados = models.JSONField(verbose_name="Datos utilizados", default=dict, blank=True)
    parametros_generacion = models.JSONField(verbose_name="Parámetros de generación", default=dict, blank=True)
    mensaje_error = models.TextField(verbose_name="Mensaje de error", blank=True, default="")
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_inicio = models.DateTimeField(verbose_name="Fecha de inicio", null=True, blank=True)
    fecha_finalizacion = models.DateTimeField(verbose_name="Fecha de finalización", null=True, blank=True)
    solicitado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="generaciones_documentales_solicitadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.documento_id and self.documento.expediente.estado != ExpedienteVenta.EstadoExpediente.ABIERTO and self.estado in [self.EstadoGeneracion.PENDIENTE, self.EstadoGeneracion.PROCESANDO]:
            errores["documento"] = "El expediente debe estar abierto para generar documentos."

        # Solo iniciar generaciones con una versión publicada de una plantilla activa.
        # No invalidar registros históricos cuando una plantilla quede obsoleta.
        if self.version_plantilla_id and self.estado in [self.EstadoGeneracion.PENDIENTE, self.EstadoGeneracion.PROCESANDO]:
            if not self.version_plantilla.plantilla.activa:
                errores["version_plantilla"] = "La plantilla documental debe estar activa."
            elif self.version_plantilla.estado != VersionPlantilla.EstadoVersion.PUBLICADA:
                errores["version_plantilla"] = "Solo se pueden iniciar generaciones con versiones publicadas."

        # Verificar que el archivo generado pertenezca al documento
        if self.documento_id and self.version_documento_id:
            if self.version_documento.documento_id != self.documento_id:
                errores["version_documento"] = "La versión generada debe pertenecer al documento indicado."

        # Validar estructura de los datos utilizados
        if not isinstance(self.datos_utilizados, dict):
            errores["datos_utilizados"] = "Los datos utilizados deben tener formato de objeto JSON."

        if not isinstance(self.parametros_generacion, dict):
            errores["parametros_generacion"] = "Los parámetros de generación deben tener formato de objeto JSON."

        # Validar resultado de generación
        if self.estado == self.EstadoGeneracion.GENERADO:
            if not self.version_documento_id:
                errores["version_documento"] = "Una generación completada debe tener un archivo asociado."

            if not self.fecha_finalizacion:
                errores["fecha_finalizacion"] = "Debe registrar la fecha de finalización."

            if self.mensaje_error:
                errores["mensaje_error"] = "Una generación completada no debe tener un mensaje de error activo."

        if self.estado == self.EstadoGeneracion.ERROR:
            if not isinstance(self.mensaje_error, str) or not self.mensaje_error.strip():
                errores["mensaje_error"] = "Debe registrar el motivo del error de generación."

        # Validar coherencia de fechas
        if self.fecha_inicio and self.fecha_finalizacion and self.fecha_finalizacion < self.fecha_inicio:
            errores["fecha_finalizacion"] = "La finalización no puede ser anterior al inicio."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "documentos_generados"
        verbose_name = "Documento generado"
        verbose_name_plural = "Documentos generados"
        ordering = ["-fecha_solicitud"]
        indexes = [
            models.Index(fields=["estado", "fecha_solicitud"], name="doc_generado_estado_idx"),
            models.Index(fields=["documento", "fecha_solicitud"], name="doc_generado_doc_idx")
        ]
        constraints = [
            models.CheckConstraint(condition=~Q(estado="GENERADO") | (Q(version_documento__isnull=False) & Q(fecha_finalizacion__isnull=False)), name="doc_generado_archivo_obligatorio"),
            models.CheckConstraint(condition=~Q(estado="ERROR") | ~Q(mensaje_error=""), name="doc_generado_error_obligatorio")
        ]

    def __str__(self):
        return f"Generación #{self.id_documento_generado} - {self.documento.nombre}"
