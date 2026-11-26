from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.db.models import Q


# Catálogos técnicos
class Recinto(models.Model):
    id_recinto = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_recintos"
        verbose_name = "Recinto"
        verbose_name_plural = "Recintos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Lugar(models.Model):
    id_lugar = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_lugares"
        verbose_name = "Lugar"
        verbose_name_plural = "Lugares"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Item(models.Model):
    id_item = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_items"
        verbose_name = "Ítem"
        verbose_name_plural = "Ítems"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Problema(models.Model):
    id_problema = models.BigAutoField(primary_key=True)
    descripcion = models.CharField(max_length=255, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_problemas"
        verbose_name = "Problema"
        verbose_name_plural = "Problemas"
        ordering = ["descripcion"]

    def __str__(self):
        return self.descripcion


class Especialidad(models.Model):
    id_especialidad = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_especialidades"
        verbose_name = "Especialidad"
        verbose_name_plural = "Especialidades"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Causa(models.Model):
    id_causa = models.BigAutoField(primary_key=True)
    descripcion = models.CharField(max_length=200, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_causas"
        verbose_name = "Causa"
        verbose_name_plural = "Causas"
        ordering = ["descripcion"]

    def __str__(self):
        return self.descripcion


class AlcanceResponsabilidad(models.Model):
    id_alcanceresponsabilidad = models.BigAutoField(primary_key=True)
    descripcion = models.CharField(max_length=200, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "postventa_alcances_responsabilidad"
        verbose_name = "Alcance de responsabilidad"
        verbose_name_plural = "Alcances de responsabilidad"
        ordering = ["descripcion"]

    def __str__(self):
        return self.descripcion


# Solicitud principal: una solicitud puede contener varios problemas.
class SolicitudPostVenta(models.Model):
    class EstadoSolicitud(models.TextChoices):
        ABIERTA = "ABIERTA", "Abierta"
        EN_PROCESO = "EN_PROCESO", "En proceso"
        FINALIZADA = "FINALIZADA", "Finalizada"
        CANCELADA = "CANCELADA", "Cancelada"

    class CanalIngreso(models.TextChoices):
        PRESENCIAL = "PRESENCIAL", "Presencial"
        TELEFONO = "TELEFONO", "Teléfono"
        CORREO = "CORREO", "Correo electrónico"
        WEB = "WEB", "Web"
        OTRO = "OTRO", "Otro"

    id_solicitud = models.BigAutoField(primary_key=True)
    departamento = models.ForeignKey("gestion_propiedad.Departamento", on_delete=models.PROTECT, related_name="solicitudes_postventa", verbose_name="Departamento")
    venta = models.ForeignKey("gestion_ventas.VentaCabecera", on_delete=models.PROTECT, related_name="solicitudes_postventa", null=True, blank=True, verbose_name="Venta relacionada")
    fecha_ingreso = models.DateField(verbose_name="Fecha de ingreso")
    canal_ingreso = models.CharField(max_length=20, choices=CanalIngreso.choices, default=CanalIngreso.OTRO)
    descripcion_solicitud = models.TextField(verbose_name="Descripción de la solicitud")
    nombre_solicitante = models.CharField(max_length=150, blank=True, default="")
    contacto_solicitante = models.CharField(max_length=150, blank=True, default="")
    estado = models.CharField(max_length=20, choices=EstadoSolicitud.choices, default=EstadoSolicitud.ABIERTA)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="solicitudes_postventa_asignadas", null=True, blank=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    motivo_cancelacion = models.TextField(blank=True, default="")
    observaciones = models.TextField(blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="solicitudes_postventa_creadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}
        if self.venta_id and self.departamento_id:
            from gestion_ventas.models import VentaDetalle
            if not VentaDetalle.objects.filter(venta_id=self.venta_id, departamento_id=self.departamento_id).exists():
                errores["venta"] = "La venta debe incluir el departamento de la solicitud."
        if self.estado == self.EstadoSolicitud.FINALIZADA:
            if not self.fecha_cierre:
                errores["fecha_cierre"] = "Una solicitud finalizada debe registrar su fecha de cierre."
            if self.pk:
                requerimientos = self.requerimientos.all()
                if not requerimientos.exists():
                    errores["estado"] = "No se puede finalizar una solicitud sin requerimientos."
                elif requerimientos.exclude(estado__in=["RESUELTO", "RECHAZADO", "CANCELADO"]).exists():
                    errores["estado"] = "Todos los requerimientos deben estar resueltos, rechazados o cancelados."
            else:
                errores["estado"] = "Primero debe guardar la solicitud y registrar sus requerimientos."
        if self.estado == self.EstadoSolicitud.CANCELADA:
            if not self.fecha_cierre:
                errores["fecha_cierre"] = "Una solicitud cancelada debe registrar su fecha de cierre."
            if not str(self.motivo_cancelacion or "").strip():
                errores["motivo_cancelacion"] = "Debe indicar el motivo de cancelación."
        elif self.motivo_cancelacion:
            errores["motivo_cancelacion"] = "Solo una solicitud cancelada puede registrar motivo de cancelación."
        if self.fecha_cierre and self.estado not in [self.EstadoSolicitud.FINALIZADA, self.EstadoSolicitud.CANCELADA]:
            errores["fecha_cierre"] = "Solo las solicitudes finalizadas o canceladas pueden tener fecha de cierre."
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "postventa_solicitudes"
        verbose_name = "Solicitud de postventa"
        verbose_name_plural = "Solicitudes de postventa"
        ordering = ["-fecha_ingreso", "-id_solicitud"]
        indexes = [models.Index(fields=["departamento", "estado"], name="idx_pv_sol_depto_estado")]

    def __str__(self):
        return f"Solicitud #{self.pk} - Departamento #{self.departamento_id}"


# Problema individual, con estado, responsable y costos propios.
class DetalleRequerimiento(models.Model):
    class EstadoRequerimiento(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_EVALUACION = "EN_EVALUACION", "En evaluación"
        PROGRAMADO = "PROGRAMADO", "Programado"
        EN_REPARACION = "EN_REPARACION", "En reparación"
        RESUELTO = "RESUELTO", "Resuelto"
        RECHAZADO = "RECHAZADO", "Rechazado"
        CANCELADO = "CANCELADO", "Cancelado"

    class Prioridad(models.TextChoices):
        BAJA = "BAJA", "Baja"
        MEDIA = "MEDIA", "Media"
        ALTA = "ALTA", "Alta"
        URGENTE = "URGENTE", "Urgente"

    id_detalle = models.BigAutoField(primary_key=True)
    solicitud = models.ForeignKey(SolicitudPostVenta, on_delete=models.PROTECT, related_name="requerimientos")
    numero = models.PositiveSmallIntegerField(verbose_name="Número dentro de la solicitud")
    descripcion = models.TextField(verbose_name="Descripción del problema")
    recinto = models.ForeignKey(Recinto, on_delete=models.PROTECT, null=True, blank=True)
    lugar = models.ForeignKey(Lugar, on_delete=models.PROTECT, null=True, blank=True)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, null=True, blank=True)
    problema = models.ForeignKey(Problema, on_delete=models.PROTECT, null=True, blank=True)
    especialidad = models.ForeignKey(Especialidad, on_delete=models.PROTECT, null=True, blank=True)
    causa = models.ForeignKey(Causa, on_delete=models.PROTECT, null=True, blank=True)
    alcance_responsabilidad = models.ForeignKey(AlcanceResponsabilidad, on_delete=models.PROTECT, null=True, blank=True)
    prioridad = models.CharField(max_length=10, choices=Prioridad.choices, default=Prioridad.MEDIA)
    estado = models.CharField(max_length=20, choices=EstadoRequerimiento.choices, default=EstadoRequerimiento.PENDIENTE)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requerimientos_postventa_asignados", null=True, blank=True)
    fecha_programada = models.DateField(null=True, blank=True)
    fecha_resolucion = models.DateTimeField(null=True, blank=True)
    mano_obra = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    materiales = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    subcontrato = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    observaciones = models.TextField(blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requerimientos_postventa_creados", null=True, blank=True)

    @property
    def costo_total(self):
        return (self.mano_obra or Decimal("0.00")) + (self.materiales or Decimal("0.00")) + (self.subcontrato or Decimal("0.00"))

    def clean(self):
        super().clean()
        errores = {}
        if self.estado == self.EstadoRequerimiento.RESUELTO and not self.fecha_resolucion:
            errores["fecha_resolucion"] = "Un requerimiento resuelto debe registrar su fecha de resolución."
        if self.fecha_resolucion and self.estado != self.EstadoRequerimiento.RESUELTO:
            errores["fecha_resolucion"] = "La fecha de resolución corresponde únicamente a requerimientos resueltos."
        if self.estado == self.EstadoRequerimiento.PROGRAMADO and not self.fecha_programada:
            errores["fecha_programada"] = "Un requerimiento programado debe tener fecha programada."
        if self.solicitud_id and self.solicitud.estado in ["FINALIZADA", "CANCELADA"] and not self.pk:
            errores["solicitud"] = "No se pueden agregar requerimientos a una solicitud cerrada."
        for campo in ["mano_obra", "materiales", "subcontrato"]:
            valor = getattr(self, campo)
            if valor is not None and valor < 0:
                errores[campo] = "El costo no puede ser negativo."
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "postventa_detalles_requerimiento"
        verbose_name = "Detalle de requerimiento"
        verbose_name_plural = "Detalles de requerimientos"
        ordering = ["solicitud", "numero"]
        constraints = [
            models.UniqueConstraint(fields=["solicitud", "numero"], name="unique_numero_detalle_pv"),
            models.CheckConstraint(condition=Q(mano_obra__gte=0) & Q(materiales__gte=0) & Q(subcontrato__gte=0), name="pv_costos_no_negativos"),
        ]

    def __str__(self):
        return f"Solicitud #{self.solicitud_id} - Problema {self.numero}"


# Acciones realizadas sobre cada problema.
class GestionRequerimiento(models.Model):
    class TipoGestion(models.TextChoices):
        CONTACTO = "CONTACTO", "Contacto"
        INSPECCION = "INSPECCION", "Inspección"
        VISITA = "VISITA", "Visita"
        PROGRAMACION = "PROGRAMACION", "Programación"
        REPARACION = "REPARACION", "Reparación"
        SEGUIMIENTO = "SEGUIMIENTO", "Seguimiento"
        CIERRE = "CIERRE", "Cierre"
        OTRO = "OTRO", "Otro"

    id_gestion = models.BigAutoField(primary_key=True)
    requerimiento = models.ForeignKey(DetalleRequerimiento, on_delete=models.PROTECT, related_name="gestiones")
    tipo_gestion = models.CharField(max_length=20, choices=TipoGestion.choices)
    descripcion = models.TextField()
    fecha_programada = models.DateTimeField(null=True, blank=True)
    fecha_realizacion = models.DateTimeField(null=True, blank=True)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gestiones_postventa_asignadas", null=True, blank=True)
    resultado = models.TextField(blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gestiones_postventa_creadas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}
        if self.fecha_realizacion and not str(self.resultado or "").strip():
            errores["resultado"] = "Registre el resultado de la gestión realizada."
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "postventa_gestiones"
        verbose_name = "Gestión de requerimiento"
        verbose_name_plural = "Gestiones de requerimientos"
        ordering = ["-fecha_creacion", "-id_gestion"]

    def __str__(self):
        return f"{self.get_tipo_gestion_display()} - Requerimiento #{self.requerimiento_id}"


# Registro de cambios; la creación automática del historial se implementará en servicios.
class HistorialRequerimiento(models.Model):
    class TipoCambio(models.TextChoices):
        CREACION = "CREACION", "Creación"
        ESTADO = "ESTADO", "Estado"
        RESPONSABLE = "RESPONSABLE", "Responsable"
        FECHA = "FECHA", "Fecha"
        CLASIFICACION = "CLASIFICACION", "Clasificación"
        COSTO = "COSTO", "Costo"
        OBSERVACION = "OBSERVACION", "Observación"
        OTRO = "OTRO", "Otro"

    id_historial = models.BigAutoField(primary_key=True)
    requerimiento = models.ForeignKey(DetalleRequerimiento, on_delete=models.PROTECT, related_name="historial")
    tipo_cambio = models.CharField(max_length=20, choices=TipoCambio.choices)
    campo_modificado = models.CharField(max_length=100, blank=True, default="")
    valor_anterior = models.JSONField(null=True, blank=True)
    valor_nuevo = models.JSONField(null=True, blank=True)
    motivo = models.TextField(blank=True, default="")
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="historial_postventa_registrado")
    fecha_cambio = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "postventa_historial_requerimientos"
        verbose_name = "Historial de requerimiento"
        verbose_name_plural = "Historiales de requerimientos"
        ordering = ["-fecha_cambio", "-id_historial"]
        indexes = [models.Index(fields=["requerimiento", "-fecha_cambio"], name="idx_pv_hist_req_fecha")]

    def __str__(self):
        return f"Requerimiento #{self.requerimiento_id} - {self.get_tipo_cambio_display()}"


def ruta_documento_postventa(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"postventa/solicitudes/{instance.solicitud_id}/{uuid4().hex}{extension}"


# Archivos vinculados a la solicitud; opcionalmente a un problema específico.
class DocumentoPostVenta(models.Model):
    class TipoDocumento(models.TextChoices):
        FOTOGRAFIA = "FOTOGRAFIA", "Fotografía"
        INFORME = "INFORME", "Informe técnico"
        ACTA = "ACTA", "Acta"
        PRESUPUESTO = "PRESUPUESTO", "Presupuesto"
        OTRO = "OTRO", "Otro"

    id_documento = models.BigAutoField(primary_key=True)
    solicitud = models.ForeignKey(SolicitudPostVenta, on_delete=models.PROTECT, related_name="documentos")
    requerimiento = models.ForeignKey(DetalleRequerimiento, on_delete=models.PROTECT, related_name="documentos", null=True, blank=True)
    gestion = models.ForeignKey(GestionRequerimiento, on_delete=models.PROTECT, related_name="documentos", null=True, blank=True)
    tipo_documento = models.CharField(max_length=20, choices=TipoDocumento.choices, default=TipoDocumento.OTRO)
    nombre = models.CharField(max_length=200)
    archivo = models.FileField(upload_to=ruta_documento_postventa, validators=[FileExtensionValidator(["pdf", "docx", "xlsx", "jpg", "jpeg", "png", "webp"])])
    descripcion = models.TextField(blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    cargado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="documentos_postventa_cargados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}
        if self.requerimiento_id and self.solicitud_id and self.requerimiento.solicitud_id != self.solicitud_id:
            errores["requerimiento"] = "El requerimiento debe pertenecer a la solicitud indicada."
        if self.gestion_id:
            if self.solicitud_id and self.gestion.requerimiento.solicitud_id != self.solicitud_id:
                errores["gestion"] = "La gestión debe pertenecer a la solicitud indicada."
            if self.requerimiento_id and self.gestion.requerimiento_id != self.requerimiento_id:
                errores["gestion"] = "La gestión debe pertenecer al requerimiento indicado."
            if not self.requerimiento_id:
                errores["requerimiento"] = "Indique el requerimiento cuando el documento esté asociado a una gestión."
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "postventa_documentos"
        verbose_name = "Documento de postventa"
        verbose_name_plural = "Documentos de postventa"
        ordering = ["-fecha_creacion", "-id_documento"]

    def __str__(self):
        return self.nombre
