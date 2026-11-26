from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from gestion_ventas.models import VentaCabecera


class TipoProceso(models.Model):

    class CodigoProceso(models.TextChoices):
        PROMESA = "PROMESA", "Promesa"
        ESCRITURACION = "ESCRITURACION", "Escrituración"
        ENTREGA = "ENTREGA", "Entrega"
        RECUPERACION_BANCARIA = "RECUPERACION_BANCARIA", "Recuperación bancaria"

    # Identificación
    id_tipo_proceso = models.BigAutoField(primary_key=True)
    codigo = models.CharField(verbose_name="Código", max_length=30, choices=CodigoProceso.choices, unique=True)
    nombre = models.CharField(verbose_name="Nombre", max_length=100)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")

    # Configuración
    activo = models.BooleanField(verbose_name="Activo", default=True)
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)

    class Meta:
        db_table = "tipos_proceso"
        verbose_name = "Tipo de proceso"
        verbose_name_plural = "Tipos de proceso"
        ordering = ["orden", "nombre"]

    def __str__(self):
        return self.nombre



class PlantillaProceso(models.Model):

    # Identificación
    id_plantilla = models.BigAutoField(primary_key=True)
    tipo_proceso = models.ForeignKey(TipoProceso, on_delete=models.PROTECT, related_name="plantillas", verbose_name="Tipo de proceso")
    tipo_venta = models.CharField(verbose_name="Tipo de venta", max_length=20, choices=VentaCabecera.TipoVenta.choices)

    # Configuración de la plantilla
    nombre = models.CharField(verbose_name="Nombre de plantilla", max_length=150)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")
    version = models.PositiveIntegerField(verbose_name="Versión", default=1)
    activa = models.BooleanField(verbose_name="Plantilla activa", default=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="plantillas_operacionales_creadas", null=True, blank=True)

    def clean(self):
        super().clean()

        if self.version < 1:
            raise ValidationError({"version": "La versión debe ser mayor o igual a 1."})

    class Meta:
        db_table = "plantillas_proceso"
        verbose_name = "Plantilla de proceso"
        verbose_name_plural = "Plantillas de proceso"
        ordering = ["tipo_proceso", "tipo_venta", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["tipo_proceso", "tipo_venta", "version"], name="unique_version_plantilla_proceso"),
            models.UniqueConstraint(fields=["tipo_proceso", "tipo_venta"], condition=Q(activa=True), name="unique_plantilla_activa_por_tipo")
        ]

    def __str__(self):
        return f"{self.tipo_proceso} - {self.get_tipo_venta_display()} - v{self.version}"


class HitoPlantilla(models.Model):

    # Identificación
    id_hito_plantilla = models.BigAutoField(primary_key=True)
    plantilla = models.ForeignKey(PlantillaProceso, on_delete=models.PROTECT, related_name="hitos", verbose_name="Plantilla")
    codigo = models.CharField(verbose_name="Código del hito", max_length=50)
    nombre = models.CharField(verbose_name="Nombre del hito", max_length=150)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")

    # Configuración
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)
    obligatorio = models.BooleanField(verbose_name="Obligatorio", default=True)
    activo = models.BooleanField(verbose_name="Activo", default=True)
    permite_documentos = models.BooleanField(verbose_name="Permite documentos", default=True)
    requiere_documento = models.BooleanField(verbose_name="Requiere documento", default=False)
    requiere_fecha_programada = models.BooleanField(verbose_name="Requiere fecha programada", default=False)
    requiere_fecha_real = models.BooleanField(verbose_name="Requiere fecha real", default=False)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.requiere_documento and not self.permite_documentos:
            errores["requiere_documento"] = "No puede exigir documentos si el hito no los permite."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "hitos_plantilla"
        verbose_name = "Hito de plantilla"
        verbose_name_plural = "Hitos de plantilla"
        ordering = ["plantilla", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["plantilla", "codigo"], name="unique_codigo_hito_plantilla"),
            models.UniqueConstraint(fields=["plantilla", "orden"], name="unique_orden_hito_plantilla")
        ]

    def __str__(self):
        return f"{self.plantilla} - {self.nombre}"


class CampoHitoPlantilla(models.Model):

    class TipoDato(models.TextChoices):
        TEXTO = "TEXTO", "Texto"
        TEXTO_LARGO = "TEXTO_LARGO", "Texto largo"
        ENTERO = "ENTERO", "Número entero"
        DECIMAL = "DECIMAL", "Número decimal"
        FECHA = "FECHA", "Fecha"
        FECHA_HORA = "FECHA_HORA", "Fecha y hora"
        BOOLEANO = "BOOLEANO", "Sí / No"
        SELECCION = "SELECCION", "Selección única"
        DOCUMENTO = "DOCUMENTO", "Documento"

    # Identificación
    id_campo_plantilla = models.BigAutoField(primary_key=True)
    hito_plantilla = models.ForeignKey(HitoPlantilla, on_delete=models.PROTECT, related_name="campos", verbose_name="Hito de plantilla")
    codigo = models.CharField(verbose_name="Código del campo", max_length=60)
    nombre = models.CharField(verbose_name="Nombre del campo", max_length=150)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")

    # Configuración
    tipo_dato = models.CharField(verbose_name="Tipo de dato", max_length=20, choices=TipoDato.choices)
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)
    obligatorio = models.BooleanField(verbose_name="Obligatorio", default=False)
    activo = models.BooleanField(verbose_name="Activo", default=True)
    valor_predeterminado = models.JSONField(verbose_name="Valor predeterminado", null=True, blank=True)
    texto_ayuda = models.CharField(verbose_name="Texto de ayuda", max_length=255, blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.tipo_dato == self.TipoDato.DOCUMENTO and self.valor_predeterminado is not None:
            errores["valor_predeterminado"] = "Un campo de documento no puede tener un archivo predeterminado."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "campos_hito_plantilla"
        verbose_name = "Campo de hito de plantilla"
        verbose_name_plural = "Campos de hitos de plantilla"
        ordering = ["hito_plantilla", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["hito_plantilla", "codigo"], name="unique_codigo_campo_hito"),
            models.UniqueConstraint(fields=["hito_plantilla", "orden"], name="unique_orden_campo_hito")
        ]

    def __str__(self):
        return f"{self.hito_plantilla.nombre} - {self.nombre}"

class OpcionCampoHito(models.Model):

    # Identificación
    id_opcion = models.BigAutoField(primary_key=True)
    campo = models.ForeignKey(CampoHitoPlantilla, on_delete=models.PROTECT, related_name="opciones", verbose_name="Campo de hito")
    codigo = models.CharField(verbose_name="Código de opción", max_length=60)
    etiqueta = models.CharField(verbose_name="Etiqueta", max_length=150)

    # Configuración
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)
    activo = models.BooleanField(verbose_name="Activo", default=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.campo_id and self.campo.tipo_dato != CampoHitoPlantilla.TipoDato.SELECCION:
            errores["campo"] = "Solo se pueden configurar opciones para campos de tipo selección."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "opciones_campo_hito"
        verbose_name = "Opción de campo de hito"
        verbose_name_plural = "Opciones de campos de hitos"
        ordering = ["campo", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["campo", "codigo"], name="unique_codigo_opcion_campo"),
            models.UniqueConstraint(fields=["campo", "orden"], name="unique_orden_opcion_campo")
        ]

    def __str__(self):
        return f"{self.campo.nombre} - {self.etiqueta}"




class ProcesoVenta(models.Model):

    class EstadoProceso(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_PROCESO = "EN_PROCESO", "En proceso"
        COMPLETADO = "COMPLETADO", "Completado"
        SUSPENDIDO = "SUSPENDIDO", "Suspendido"
        CANCELADO = "CANCELADO", "Cancelado"

    # Identificación
    id_proceso_venta = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="procesos_operacionales", verbose_name="Venta")
    tipo_proceso = models.ForeignKey(TipoProceso, on_delete=models.PROTECT, related_name="procesos_venta", verbose_name="Tipo de proceso")
    plantilla = models.ForeignKey(PlantillaProceso, on_delete=models.PROTECT, related_name="procesos_generados", verbose_name="Plantilla utilizada")

    # Estado operacional
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoProceso.choices, default=EstadoProceso.PENDIENTE)
    fecha_inicio_programada = models.DateField(verbose_name="Inicio programado", null=True, blank=True)
    fecha_inicio_real = models.DateField(verbose_name="Inicio real", null=True, blank=True)
    fecha_termino_programada = models.DateField(verbose_name="Término programado", null=True, blank=True)
    fecha_termino_real = models.DateField(verbose_name="Término real", null=True, blank=True)

    # Responsabilidad
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="procesos_operacionales_asignados", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="procesos_operacionales_creados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.plantilla_id and self.tipo_proceso_id:
            if self.plantilla.tipo_proceso_id != self.tipo_proceso_id:
                errores["plantilla"] = "La plantilla debe corresponder al tipo de proceso seleccionado."

        if self.plantilla_id and self.venta_id:
            if self.plantilla.tipo_venta != self.venta.tipo_venta:
                errores["plantilla"] = "La plantilla debe corresponder al tipo de venta."

        if self._state.adding and self.venta_id and self.venta.estado_venta == VentaCabecera.EstadoVenta.DESISTIDA:
            errores["venta"] = "No se pueden iniciar procesos para una venta desistida."

        if self.fecha_inicio_programada and self.fecha_termino_programada:
            if self.fecha_termino_programada < self.fecha_inicio_programada:
                errores["fecha_termino_programada"] = "El término programado no puede ser anterior al inicio."

        if self.fecha_inicio_real and self.fecha_termino_real:
            if self.fecha_termino_real < self.fecha_inicio_real:
                errores["fecha_termino_real"] = "El término real no puede ser anterior al inicio."

        if self.estado == self.EstadoProceso.COMPLETADO and not self.fecha_termino_real:
            errores["fecha_termino_real"] = "Un proceso completado debe tener fecha de término real."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "procesos_venta"
        verbose_name = "Proceso operacional de venta"
        verbose_name_plural = "Procesos operacionales de venta"
        ordering = ["venta", "tipo_proceso"]
        constraints = [
            models.UniqueConstraint(fields=["venta", "tipo_proceso"], name="unique_tipo_proceso_por_venta"),
            models.CheckConstraint(condition=Q(fecha_inicio_programada__isnull=True) | Q(fecha_termino_programada__isnull=True) | Q(fecha_termino_programada__gte=F("fecha_inicio_programada")), name="proceso_fechas_programadas_validas"),
            models.CheckConstraint(condition=Q(fecha_inicio_real__isnull=True) | Q(fecha_termino_real__isnull=True) | Q(fecha_termino_real__gte=F("fecha_inicio_real")), name="proceso_fechas_reales_validas")
        ]

    def __str__(self):
        return f"Venta #{self.venta_id} - {self.tipo_proceso.nombre}"


class VentaHito(models.Model):

    class EstadoHito(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_PROCESO = "EN_PROCESO", "En proceso"
        COMPLETADO = "COMPLETADO", "Completado"
        OBSERVADO = "OBSERVADO", "Observado"
        SUSPENDIDO = "SUSPENDIDO", "Suspendido"
        CANCELADO = "CANCELADO", "Cancelado"

    # Identificación
    id_venta_hito = models.BigAutoField(primary_key=True)
    proceso = models.ForeignKey(ProcesoVenta, on_delete=models.PROTECT, related_name="hitos", verbose_name="Proceso operacional")
    hito_plantilla = models.ForeignKey(HitoPlantilla, on_delete=models.PROTECT, related_name="hitos_generados", null=True, blank=True)

    # Información del hito
    codigo = models.CharField(verbose_name="Código", max_length=50)
    nombre = models.CharField(verbose_name="Nombre", max_length=150)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)
    obligatorio = models.BooleanField(verbose_name="Obligatorio", default=True)
    extraordinario = models.BooleanField(verbose_name="Hito extraordinario", default=False)

    # Estado y fechas
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoHito.choices, default=EstadoHito.PENDIENTE)
    fecha_programada = models.DateField(verbose_name="Fecha programada", null=True, blank=True)
    fecha_real = models.DateField(verbose_name="Fecha real", null=True, blank=True)
    fecha_inicio = models.DateTimeField(verbose_name="Fecha de inicio", null=True, blank=True)
    fecha_finalizacion = models.DateTimeField(verbose_name="Fecha de finalización", null=True, blank=True)

    # Reglas heredadas de la plantilla
    permite_documentos = models.BooleanField(verbose_name="Permite documentos", default=True)
    requiere_documento = models.BooleanField(verbose_name="Requiere documento", default=False)
    requiere_fecha_programada = models.BooleanField(verbose_name="Requiere fecha programada", default=False)
    requiere_fecha_real = models.BooleanField(verbose_name="Requiere fecha real", default=False)

    # Responsabilidad
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="hitos_operacionales_asignados", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="hitos_operacionales_creados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.hito_plantilla_id and self.proceso_id:
            if self.hito_plantilla.plantilla_id != self.proceso.plantilla_id:
                errores["hito_plantilla"] = "El hito debe pertenecer a la plantilla utilizada por el proceso."

        if self.extraordinario and self.hito_plantilla_id:
            errores["hito_plantilla"] = "Un hito extraordinario no debe depender de una plantilla."

        if not self.extraordinario and not self.hito_plantilla_id:
            errores["hito_plantilla"] = "Un hito ordinario debe estar asociado a una plantilla."

        if self.fecha_inicio and self.fecha_finalizacion:
            if self.fecha_finalizacion < self.fecha_inicio:
                errores["fecha_finalizacion"] = "La finalización no puede ser anterior al inicio."

        if self.estado == self.EstadoHito.COMPLETADO:
            if not self.fecha_finalizacion:
                errores["fecha_finalizacion"] = "Debe registrar la fecha de finalización."
            if self.requiere_fecha_programada and not self.fecha_programada:
                errores["fecha_programada"] = "Este hito requiere una fecha programada."
            if self.requiere_fecha_real and not self.fecha_real:
                errores["fecha_real"] = "Este hito requiere una fecha real."

        if self.requiere_documento and not self.permite_documentos:
            errores["requiere_documento"] = "No puede exigir documentos si el hito no los permite."

        # El orden es visual: no se exige completar los hitos anteriores.
        # La verificación de campos obligatorios y documentos asociados al
        # completar el hito debe hacerse en un servicio transaccional.
        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "ventas_hitos"
        verbose_name = "Hito operacional de venta"
        verbose_name_plural = "Hitos operacionales de ventas"
        ordering = ["proceso", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["proceso", "codigo"], name="unique_codigo_hito_por_proceso"),
            models.UniqueConstraint(fields=["proceso", "orden"], name="unique_orden_hito_por_proceso"),
            models.CheckConstraint(condition=Q(extraordinario=True, hito_plantilla__isnull=True) | Q(extraordinario=False, hito_plantilla__isnull=False), name="venta_hito_origen_valido"),
            models.CheckConstraint(condition=Q(fecha_inicio__isnull=True) | Q(fecha_finalizacion__isnull=True) | Q(fecha_finalizacion__gte=F("fecha_inicio")), name="venta_hito_fechas_validas")
        ]

    def __str__(self):
        return f"Venta #{self.proceso.venta_id} - {self.nombre}"


class ValorHito(models.Model):

    # Identificación
    id_valor_hito = models.BigAutoField(primary_key=True)
    venta_hito = models.ForeignKey(VentaHito, on_delete=models.PROTECT, related_name="valores", verbose_name="Hito operacional")
    campo_plantilla = models.ForeignKey(CampoHitoPlantilla, on_delete=models.PROTECT, related_name="valores_registrados", null=True, blank=True)

    # Definición del campo
    codigo = models.CharField(verbose_name="Código", max_length=60)
    nombre = models.CharField(verbose_name="Nombre", max_length=150)
    tipo_dato = models.CharField(verbose_name="Tipo de dato", max_length=20, choices=CampoHitoPlantilla.TipoDato.choices)
    orden = models.PositiveSmallIntegerField(verbose_name="Orden", default=1)
    obligatorio = models.BooleanField(verbose_name="Obligatorio", default=False)
    extraordinario = models.BooleanField(verbose_name="Campo extraordinario", default=False)

    # Valor ingresado
    valor = models.JSONField(verbose_name="Valor", null=True, blank=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    actualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="valores_hitos_actualizados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        # Validación del origen
        if self.extraordinario and self.campo_plantilla_id:
            errores["campo_plantilla"] = "Un campo extraordinario no debe depender de una plantilla."

        if not self.extraordinario and not self.campo_plantilla_id:
            errores["campo_plantilla"] = "Un campo ordinario debe estar asociado a una plantilla."

        # Validación de pertenencia
        if self.campo_plantilla_id and self.venta_hito_id:
            if self.campo_plantilla.hito_plantilla_id != self.venta_hito.hito_plantilla_id:
                errores["campo_plantilla"] = "El campo no pertenece a la plantilla del hito."

        # Los datos ordinarios deben respetar el tipo definido en la plantilla.
        if self.campo_plantilla_id and not self.extraordinario:
            if self.tipo_dato != self.campo_plantilla.tipo_dato:
                errores["tipo_dato"] = "El tipo de dato debe coincidir con el campo de plantilla."

        # Validación de tipos
        if self.valor is not None:
            if self.tipo_dato in [CampoHitoPlantilla.TipoDato.TEXTO, CampoHitoPlantilla.TipoDato.TEXTO_LARGO] and not isinstance(self.valor, str):
                errores["valor"] = "El valor debe ser texto."

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.ENTERO and (type(self.valor) is not int):
                errores["valor"] = "El valor debe ser un número entero."



            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.DECIMAL:
                from decimal import InvalidOperation
                try:
                    if not isinstance(self.valor, str):
                        raise ValueError()
                    numero = Decimal(self.valor)
                    if not numero.is_finite():
                        raise ValueError()
                except (InvalidOperation, ValueError, TypeError):
                    errores["valor"] = "Debe ingresar un número decimal válido como texto."

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.FECHA:
                from datetime import date
                try:
                    if not isinstance(self.valor, str):
                        raise ValueError()
                    date.fromisoformat(self.valor)
                except ValueError:
                    errores["valor"] = "La fecha debe tener formato YYYY-MM-DD."

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.FECHA_HORA:
                from datetime import datetime
                try:
                    if not isinstance(self.valor, str):
                        raise ValueError()
                    datetime.fromisoformat(self.valor)
                except ValueError:
                    errores["valor"] = "La fecha y hora deben tener formato ISO 8601."

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.BOOLEANO and not isinstance(self.valor, bool):
                errores["valor"] = "El valor debe ser verdadero o falso."

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.SELECCION:
                if not isinstance(self.valor, str):
                    errores["valor"] = "Debe seleccionar una opción válida."
                elif self.campo_plantilla_id and not self.extraordinario:
                    if not OpcionCampoHito.objects.filter(campo_id=self.campo_plantilla_id, codigo=self.valor, activo=True).exists():
                        errores["valor"] = "La opción seleccionada no está configurada o está inactiva."
                # Para campos extraordinarios, sus opciones requieren
                # una configuración propia en la capa de aplicación.

            elif self.tipo_dato == CampoHitoPlantilla.TipoDato.DOCUMENTO:
                errores["valor"] = "Los documentos deben registrarse mediante gestión documental."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "valores_hito"
        verbose_name = "Valor de campo operacional"
        verbose_name_plural = "Valores de campos operacionales"
        ordering = ["venta_hito", "orden"]
        constraints = [
            models.UniqueConstraint(fields=["venta_hito", "codigo"], name="unique_codigo_valor_hito"),
            models.UniqueConstraint(fields=["venta_hito", "orden"], name="unique_orden_valor_hito"),
            models.CheckConstraint(condition=Q(extraordinario=True, campo_plantilla__isnull=True) | Q(extraordinario=False, campo_plantilla__isnull=False), name="valor_hito_origen_valido")
        ]

    def __str__(self):
        return f"{self.venta_hito.nombre} - {self.nombre}"


class HistorialHito(models.Model):

    class TipoCambio(models.TextChoices):
        CREACION = "CREACION", "Creación"
        ESTADO = "ESTADO", "Cambio de estado"
        FECHA = "FECHA", "Cambio de fecha"
        RESPONSABLE = "RESPONSABLE", "Cambio de responsable"
        VALOR_CAMPO = "VALOR_CAMPO", "Cambio de valor de campo"
        OBSERVACION = "OBSERVACION", "Cambio de observación"
        DOCUMENTO = "DOCUMENTO", "Cambio documental"
        OTRO = "OTRO", "Otro"

    # Identificación
    id_historial = models.BigAutoField(primary_key=True)
    venta_hito = models.ForeignKey(VentaHito, on_delete=models.PROTECT, related_name="historial", verbose_name="Hito operacional")
    valor_hito = models.ForeignKey(ValorHito, on_delete=models.PROTECT, related_name="historial", null=True, blank=True)

    # Información del cambio
    tipo_cambio = models.CharField(verbose_name="Tipo de cambio", max_length=30, choices=TipoCambio.choices)
    campo_modificado = models.CharField(verbose_name="Campo modificado", max_length=100, blank=True, default="")
    valor_anterior = models.JSONField(verbose_name="Valor anterior", null=True, blank=True)
    valor_nuevo = models.JSONField(verbose_name="Valor nuevo", null=True, blank=True)
    motivo = models.TextField(verbose_name="Motivo del cambio", blank=True, default="")

    # Auditoría
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="historial_cambios_hitos")
    fecha_cambio = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.valor_hito_id and self.venta_hito_id:
            if self.valor_hito.venta_hito_id != self.venta_hito_id:
                errores["valor_hito"] = "El valor debe pertenecer al hito operacional indicado."

        if self.tipo_cambio == self.TipoCambio.VALOR_CAMPO and not self.valor_hito_id:
            errores["valor_hito"] = "Debe indicar el campo dinámico modificado."

        if self.tipo_cambio != self.TipoCambio.CREACION and self.valor_anterior == self.valor_nuevo:
            errores["valor_nuevo"] = "El valor nuevo debe ser diferente del anterior."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "historial_hitos"
        verbose_name = "Historial de hito operacional"
        verbose_name_plural = "Historial de hitos operacionales"
        ordering = ["-fecha_cambio", "-id_historial"]
        indexes = [
            models.Index(fields=["venta_hito", "-fecha_cambio"], name="idx_hist_hito_fecha"),
            models.Index(fields=["tipo_cambio", "-fecha_cambio"], name="idx_hist_tipo_fecha")
        ]

    def __str__(self):
        return f"{self.venta_hito.nombre} - {self.get_tipo_cambio_display()}"





class CompromisoPago(models.Model):

    class TipoCompromiso(models.TextChoices):
        RESERVA = "RESERVA", "Reserva"
        PIE = "PIE", "Pie"
        CUOTA_PIE = "CUOTA_PIE", "Cuota del pie"
        SALDO_CONTADO = "SALDO_CONTADO", "Saldo al contado"
        CREDITO_HIPOTECARIO = "CREDITO_HIPOTECARIO", "Crédito hipotecario"
        SUBSIDIO = "SUBSIDIO", "Subsidio"
        OTRO = "OTRO", "Otro"

    class EstadoCompromiso(models.TextChoices):
        VIGENTE = "VIGENTE", "Vigente"
        ANULADO = "ANULADO", "Anulado"

    # Identificación
    id_compromiso_pago = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="compromisos_pago", verbose_name="Venta")
    venta_hito = models.ForeignKey(VentaHito, on_delete=models.PROTECT, related_name="compromisos_pago", null=True, blank=True, verbose_name="Hito relacionado")

    # Información del compromiso
    tipo_compromiso = models.CharField(verbose_name="Tipo de compromiso", max_length=30, choices=TipoCompromiso.choices)
    concepto = models.CharField(verbose_name="Concepto", max_length=200)
    numero_cuota = models.PositiveSmallIntegerField(verbose_name="Número de cuota", null=True, blank=True)
    monto_uf = models.DecimalField(verbose_name="Monto comprometido UF", max_digits=12, decimal_places=2)
    fecha_vencimiento = models.DateField(verbose_name="Fecha de vencimiento")
    fecha_compromiso = models.DateField(verbose_name="Fecha del compromiso")

    # Estado y observaciones
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoCompromiso.choices, default=EstadoCompromiso.VIGENTE)
    motivo_anulacion = models.TextField(verbose_name="Motivo de anulación", blank=True, default="")
    fecha_anulacion = models.DateTimeField(verbose_name="Fecha de anulación", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="compromisos_pago_creados", null=True, blank=True)
    anulado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="compromisos_pago_anulados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.monto_uf is not None and self.monto_uf <= Decimal("0.00"):
            errores["monto_uf"] = "El monto comprometido debe ser mayor que cero."

        if self.venta_hito_id and self.venta_id:
            if self.venta_hito.proceso.venta_id != self.venta_id:
                errores["venta_hito"] = "El hito debe pertenecer a la misma venta."

        if self.tipo_compromiso == self.TipoCompromiso.CUOTA_PIE and not self.numero_cuota:
            errores["numero_cuota"] = "Debe indicar el número de cuota."

        if self.estado == self.EstadoCompromiso.ANULADO:
            if not self.fecha_anulacion:
                errores["fecha_anulacion"] = "Debe registrar la fecha de anulación."
            if not self.motivo_anulacion.strip():
                errores["motivo_anulacion"] = "Debe indicar el motivo de anulación."

        if self.estado == self.EstadoCompromiso.VIGENTE:
            if self.fecha_anulacion:
                errores["fecha_anulacion"] = "Un compromiso vigente no puede tener fecha de anulación."
            if self.motivo_anulacion.strip():
                errores["motivo_anulacion"] = "Un compromiso vigente no debe tener motivo de anulación."
            if self.anulado_por_id:
                errores["anulado_por"] = "Un compromiso vigente no debe registrar quién lo anuló."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "compromisos_pago"
        verbose_name = "Compromiso de pago"
        verbose_name_plural = "Compromisos de pago"
        ordering = ["venta", "fecha_vencimiento", "id_compromiso_pago"]
        constraints = [
            models.CheckConstraint(condition=Q(monto_uf__gt=0), name="compromiso_pago_monto_positivo"),
            models.CheckConstraint(condition=Q(estado="VIGENTE", fecha_anulacion__isnull=True) | Q(estado="ANULADO", fecha_anulacion__isnull=False), name="compromiso_pago_estado_anulacion")
        ]

    def __str__(self):
        return f"Venta #{self.venta_id} - {self.concepto} - {self.monto_uf} UF"
