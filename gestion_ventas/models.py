# Las reglas entre registros y las transiciones de estado deben ejecutarse además
# en servicios transaccionales; clean() no se llama automáticamente desde save().
from django.db import models
from django.db.models import Q
from gestion_propiedad.models import Departamento, Bodega, Estacionamiento
from django.conf import settings
from django.core.exceptions import ValidationError
from decimal import Decimal

from gestion_clientes.models import Cliente


class VentaCabecera(models.Model):

    class EstadoVenta(models.TextChoices):
        RESERVA = "RESERVA", "Reserva"
        PROMESA = "PROMESA", "Promesa"
        CONCRETADA = "CONCRETADA", "Concretada"
        DESISTIDA = "DESISTIDA", "Desistida"

    class TipoVenta(models.TextChoices):
        CONTADO = "CONTADO", "Contado"
        CREDITO = "CREDITO", "Crédito hipotecario"

    class AplicacionBono(models.TextChoices):
        NO_APLICA = "NO_APLICA", "No aplica"
        PIE = "PIE", "Pie"
        PRECIO = "PRECIO", "Precio de venta"

    # Identificación
    id_venta = models.BigAutoField(primary_key=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="ventas", verbose_name="Comprador")
    tipo_venta = models.CharField(verbose_name="Tipo de venta", max_length=20, choices=TipoVenta.choices)
    estado_venta = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoVenta.choices, default=EstadoVenta.RESERVA)

    # Fechas comerciales
    fecha_reserva = models.DateField(verbose_name="Fecha de reserva", null=True, blank=True)
    fecha_promesa_programada = models.DateField(verbose_name="Fecha programada de promesa", null=True, blank=True)
    fecha_promesa_firmada = models.DateField(verbose_name="Fecha de firma de promesa", null=True, blank=True)
    fecha_desistimiento = models.DateField(verbose_name="Fecha de desistimiento", null=True, blank=True)

    # Condiciones comerciales
    descuento_campagna_uf = models.DecimalField(verbose_name="Descuento campaña UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    bono_pie_uf = models.DecimalField(verbose_name="Bono pie UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    aplicacion_bono = models.CharField(verbose_name="Aplicación del bono", max_length=20, choices=AplicacionBono.choices, default=AplicacionBono.NO_APLICA)

    # Financiamiento declarado
    credito_hipotecario_uf = models.DecimalField(verbose_name="Crédito hipotecario UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    recursos_propios_uf = models.DecimalField(verbose_name="Recursos propios UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    subsidio_uf = models.DecimalField(verbose_name="Subsidio UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    saldo_contado_uf = models.DecimalField(verbose_name="Saldo contado UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))

    # Gastos y antecedentes comerciales
    gastos_operacionales_clp = models.PositiveBigIntegerField(verbose_name="Gastos operacionales CLP", null=True, blank=True)
    motivo_compra = models.TextField(verbose_name="Motivo de compra", blank=True, default="")
    atributos_valorados = models.TextField(verbose_name="Atributos valorados", blank=True, default="")

    # Responsable comercial
    ejecutivo = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ventas_asignadas", verbose_name="Ejecutivo", null=True, blank=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ventas_creadas", null=True, blank=True)

    def clean(self):
        super().clean()

        campos_monetarios = [
            "descuento_campagna_uf", "bono_pie_uf", "credito_hipotecario_uf",
            "recursos_propios_uf", "subsidio_uf", "saldo_contado_uf"
        ]

        errores = {}

        for campo in campos_monetarios:
            valor = getattr(self, campo)
            if valor is not None and valor < 0:
                errores[campo] = "El valor no puede ser negativo."

        if self.tipo_venta == self.TipoVenta.CONTADO and (self.credito_hipotecario_uf or 0) > 0:
            errores["credito_hipotecario_uf"] = "Una venta al contado no puede tener crédito hipotecario."

        if self.fecha_reserva and self.fecha_promesa_firmada:
            if self.fecha_promesa_firmada < self.fecha_reserva:
                errores["fecha_promesa_firmada"] = "La firma de promesa no puede ser anterior a la reserva."

        if self.estado_venta == self.EstadoVenta.DESISTIDA and not self.fecha_desistimiento:
            errores["fecha_desistimiento"] = "Una venta desistida debe indicar la fecha de desistimiento."

        if self.fecha_desistimiento and self.fecha_reserva and self.fecha_desistimiento < self.fecha_reserva:
            errores["fecha_desistimiento"] = "El desistimiento no puede ser anterior a la reserva."

        if self.fecha_promesa_programada and self.fecha_reserva and self.fecha_promesa_programada < self.fecha_reserva:
            errores["fecha_promesa_programada"] = "La fecha programada de promesa no puede ser anterior a la reserva."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "venta"
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"
        ordering = ["-id_venta"]

    def __str__(self):
        return f"Venta #{self.id_venta} - {self.cliente}"


class Reserva(VentaCabecera):
    """Vista administrativa de reservas; comparte la tabla venta."""
    class Meta:
        proxy = True
        verbose_name = 'Reserva'
        verbose_name_plural = 'Reservas'
        ordering = ['-id_venta']


class Promesa(VentaCabecera):
    """Vista administrativa de promesas; comparte la tabla venta."""
    class Meta:
        proxy = True
        verbose_name = 'Promesa'
        verbose_name_plural = 'Promesas'
        ordering = ['-id_venta']



class VentaDetalle(models.Model):

    class TipoUnidad(models.TextChoices):
        DEPARTAMENTO = "DEPARTAMENTO", "Departamento"
        BODEGA_FIJA = "BODEGA_FIJA", "Bodega fija"
        ESTACIONAMIENTO_FIJO = "ESTACIONAMIENTO_FIJO", "Estacionamiento fijo"
        BODEGA_ADICIONAL = "BODEGA_ADICIONAL", "Bodega adicional"
        ESTACIONAMIENTO_ADICIONAL = "ESTACIONAMIENTO_ADICIONAL", "Estacionamiento adicional"

    # Identificación
    id_detalle = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="detalles", verbose_name="Venta")
    tipo_unidad = models.CharField(verbose_name="Tipo de unidad", max_length=30, choices=TipoUnidad.choices)

    # Unidad inmobiliaria
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, null=True, blank=True, related_name="detalles_venta")
    bodega = models.ForeignKey(Bodega, on_delete=models.PROTECT, null=True, blank=True, related_name="detalles_venta")
    estacionamiento = models.ForeignKey(Estacionamiento, on_delete=models.PROTECT, null=True, blank=True, related_name="detalles_venta")

    # Valores históricos en UF
    precio_lista_uf = models.DecimalField(verbose_name="Precio lista UF", max_digits=12, decimal_places=2)
    descuento_uf = models.DecimalField(verbose_name="Descuento UF", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    precio_pactado_uf = models.DecimalField(verbose_name="Precio pactado UF", max_digits=12, decimal_places=2)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        errores = {}

        unidades = [self.departamento_id, self.bodega_id, self.estacionamiento_id]

        if sum(unidad is not None for unidad in unidades) != 1:
            errores["tipo_unidad"] = "Debe seleccionar exactamente una unidad inmobiliaria."
        # Validar correspondencia entre tipo y unidad
        tipos_departamento = [self.TipoUnidad.DEPARTAMENTO]
        tipos_bodega = [self.TipoUnidad.BODEGA_FIJA, self.TipoUnidad.BODEGA_ADICIONAL]
        tipos_estacionamiento = [self.TipoUnidad.ESTACIONAMIENTO_FIJO, self.TipoUnidad.ESTACIONAMIENTO_ADICIONAL]

        if self.tipo_unidad in tipos_departamento and (
                not self.departamento_id or self.bodega_id or self.estacionamiento_id):
            errores["tipo_unidad"] = "El tipo departamento debe referenciar exclusivamente un departamento."

        if self.tipo_unidad in tipos_bodega and (not self.bodega_id or self.departamento_id or self.estacionamiento_id):
            errores["tipo_unidad"] = "El tipo bodega debe referenciar exclusivamente una bodega."

        if self.tipo_unidad in tipos_estacionamiento and (
                not self.estacionamiento_id or self.departamento_id or self.bodega_id):
            errores["tipo_unidad"] = "El tipo estacionamiento debe referenciar exclusivamente un estacionamiento."

        # Una venta puede tener varios accesorios, pero un solo departamento.
        if self.tipo_unidad == self.TipoUnidad.DEPARTAMENTO and self.departamento_id and self.venta_id:
            duplicado = type(self).objects.filter(venta_id=self.venta_id, tipo_unidad=self.TipoUnidad.DEPARTAMENTO).exclude(pk=self.pk).exists()
            if duplicado:
                errores["departamento"] = "Una venta solo puede contener un departamento."

        # El condominio se determina desde el departamento principal de la venta.
        if self.venta_id and self.tipo_unidad != self.TipoUnidad.DEPARTAMENTO:
            detalle_depto = type(self).objects.filter(venta_id=self.venta_id, tipo_unidad=self.TipoUnidad.DEPARTAMENTO).exclude(pk=self.pk).select_related(
                "departamento__torre__etapa", "departamento__bodega_fija", "departamento__estacionamiento_fijo"
            ).first()
            if detalle_depto and detalle_depto.departamento_id:
                depto = detalle_depto.departamento
                condominio_id = depto.torre.etapa.id_condominio_id
                if self.bodega_id:
                    if self.bodega.condominio_id != condominio_id:
                        errores["bodega"] = "La bodega debe pertenecer al condominio del departamento."
                    elif self.tipo_unidad == self.TipoUnidad.BODEGA_FIJA and self.bodega_id != depto.bodega_fija_id:
                        errores["bodega"] = "La bodega fija debe coincidir con la asignada al departamento."
                    elif self.tipo_unidad == self.TipoUnidad.BODEGA_ADICIONAL and self.bodega_id == depto.bodega_fija_id:
                        errores["bodega"] = "La bodega fija no puede registrarse como adicional."
                if self.estacionamiento_id:
                    if self.estacionamiento.condominio_id != condominio_id:
                        errores["estacionamiento"] = "El estacionamiento debe pertenecer al condominio del departamento."
                    elif self.tipo_unidad == self.TipoUnidad.ESTACIONAMIENTO_FIJO and self.estacionamiento_id != depto.estacionamiento_fijo_id:
                        errores["estacionamiento"] = "El estacionamiento fijo debe coincidir con el asignado al departamento."
                    elif self.tipo_unidad == self.TipoUnidad.ESTACIONAMIENTO_ADICIONAL and self.estacionamiento_id == depto.estacionamiento_fijo_id:
                        errores["estacionamiento"] = "El estacionamiento fijo no puede registrarse como adicional."

        if self.precio_lista_uf is not None and self.descuento_uf is not None and self.descuento_uf > self.precio_lista_uf:
            errores["descuento_uf"] = "El descuento no puede superar el precio de lista."

        if self.precio_lista_uf is not None and self.precio_lista_uf < 0:
            errores["precio_lista_uf"] = "El precio no puede ser negativo."

        if self.descuento_uf is not None and self.descuento_uf < 0:
            errores["descuento_uf"] = "El descuento no puede ser negativo."

        if self.precio_pactado_uf is not None and self.precio_pactado_uf < 0:
            errores["precio_pactado_uf"] = "El precio pactado no puede ser negativo."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "venta_detalle"
        verbose_name = "Detalle de venta"
        verbose_name_plural = "Detalles de venta"
        ordering = ["id_detalle"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(departamento__isnull=False, bodega__isnull=True, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=False, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=True, estacionamiento__isnull=False)
                ),
                name="venta_detalle_una_unidad"
            ),
            models.CheckConstraint(
                condition=(
                    Q(tipo_unidad="DEPARTAMENTO", departamento__isnull=False) |
                    Q(tipo_unidad__in=["BODEGA_FIJA", "BODEGA_ADICIONAL"], bodega__isnull=False) |
                    Q(tipo_unidad__in=["ESTACIONAMIENTO_FIJO", "ESTACIONAMIENTO_ADICIONAL"], estacionamiento__isnull=False)
                ),
                name="venta_detalle_tipo_unidad_consistente"
            ),
            models.UniqueConstraint(fields=["venta"], condition=Q(tipo_unidad="DEPARTAMENTO"), name="unique_un_departamento_por_venta"),
            models.UniqueConstraint(fields=["venta", "departamento"], name="unique_departamento_por_venta"),
            models.UniqueConstraint(fields=["venta", "bodega"], name="unique_bodega_por_venta"),
            models.UniqueConstraint(fields=["venta", "estacionamiento"], name="unique_estacionamiento_por_venta")
        ]

    def __str__(self):
        return f"Venta #{self.venta_id} - {self.get_tipo_unidad_display()}"


class CompromisoUnidad(models.Model):

    class EstadoCompromiso(models.TextChoices):
        ACTIVO = "ACTIVO", "Activo"
        LIBERADO = "LIBERADO", "Liberado"

    class MotivoLiberacion(models.TextChoices):
        DESISTIMIENTO = "DESISTIMIENTO", "Desistimiento"
        CAMBIO_UNIDAD = "CAMBIO_UNIDAD", "Cambio de unidad"
        ANULACION = "ANULACION", "Anulación administrativa"
        OTRO = "OTRO", "Otro"

    # Identificación
    id_compromiso = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="compromisos")
    detalle = models.ForeignKey(VentaDetalle, on_delete=models.PROTECT, related_name="compromisos")

    # Unidad comprometida
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, related_name="compromisos", null=True, blank=True)
    bodega = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name="compromisos", null=True, blank=True)
    estacionamiento = models.ForeignKey(Estacionamiento, on_delete=models.PROTECT, related_name="compromisos", null=True, blank=True)

    # Estado
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoCompromiso.choices, default=EstadoCompromiso.ACTIVO)
    fecha_compromiso = models.DateTimeField(auto_now_add=True)
    fecha_liberacion = models.DateTimeField(verbose_name="Fecha de liberación", null=True, blank=True)
    motivo_liberacion = models.CharField(verbose_name="Motivo de liberación", max_length=30, choices=MotivoLiberacion.choices, blank=True, default="")

    # Auditoría
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="compromisos_creados", null=True, blank=True)
    liberado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="compromisos_liberados", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        unidades = [self.departamento_id, self.bodega_id, self.estacionamiento_id]

        if sum(unidad is not None for unidad in unidades) != 1:
            errores["estado"] = "Debe existir exactamente una unidad comprometida."

        if self.detalle_id:
            if self.venta_id != self.detalle.venta_id:
                errores["detalle"] = "El detalle debe pertenecer a la misma venta."

            if (
                self.departamento_id != self.detalle.departamento_id or
                self.bodega_id != self.detalle.bodega_id or
                self.estacionamiento_id != self.detalle.estacionamiento_id
            ):
                errores["detalle"] = "La unidad comprometida debe coincidir con la unidad del detalle."

        if self.estado == self.EstadoCompromiso.ACTIVO and self.fecha_liberacion:
            errores["fecha_liberacion"] = "Un compromiso activo no puede tener fecha de liberación."

        if self.estado == self.EstadoCompromiso.LIBERADO:
            if not self.fecha_liberacion:
                errores["fecha_liberacion"] = "Debe indicar cuándo se liberó la unidad."
            if not self.motivo_liberacion:
                errores["motivo_liberacion"] = "Debe indicar el motivo de liberación."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "compromisos_unidad"
        verbose_name = "Compromiso de unidad"
        verbose_name_plural = "Compromisos de unidades"
        ordering = ["-fecha_compromiso"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(departamento__isnull=False, bodega__isnull=True, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=False, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=True, estacionamiento__isnull=False)
                ),
                name="compromiso_exactamente_una_unidad"
            ),
            models.UniqueConstraint(fields=["departamento"], condition=Q(estado="ACTIVO"), name="unique_departamento_comprometido"),
            models.UniqueConstraint(fields=["bodega"], condition=Q(estado="ACTIVO"), name="unique_bodega_comprometida"),
            models.UniqueConstraint(fields=["estacionamiento"], condition=Q(estado="ACTIVO"), name="unique_estacionamiento_comprometido"),
            models.CheckConstraint(
                condition=(
                    Q(estado="ACTIVO", fecha_liberacion__isnull=True) |
                    Q(estado="LIBERADO", fecha_liberacion__isnull=False)
                ),
                name="compromiso_estado_fecha_consistente"
            )
        ]

    def __str__(self):
        return f"Compromiso #{self.id_compromiso} - Venta #{self.venta_id} - {self.estado}"


class HistorialEstadoVenta(models.Model):
    id_historial = models.BigAutoField(primary_key=True)

    # Venta
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="historial_estados")

    # Transición
    estado_anterior = models.CharField(verbose_name="Estado anterior", max_length=20, choices=VentaCabecera.EstadoVenta.choices, null=True, blank=True)
    estado_nuevo = models.CharField(verbose_name="Estado nuevo", max_length=20, choices=VentaCabecera.EstadoVenta.choices)
    motivo = models.TextField(verbose_name="Motivo", blank=True, default="")

    # Auditoría
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cambios_estado_venta")
    fecha_cambio = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.estado_anterior and self.estado_anterior == self.estado_nuevo:
            raise ValidationError({"estado_nuevo": "El nuevo estado debe ser diferente del anterior."})

    class Meta:
        db_table = "historial_estado_venta"
        verbose_name = "Historial de estado de venta"
        verbose_name_plural = "Historial de estados de venta"
        ordering = ["-fecha_cambio"]

    def __str__(self):
        return f"Venta #{self.venta_id}: {self.estado_anterior or 'INICIO'} → {self.estado_nuevo}"


class HistorialModificacionVenta(models.Model):

    class TipoModificacion(models.TextChoices):
        PRECIO = "PRECIO", "Precio"
        DESCUENTO = "DESCUENTO", "Descuento"
        UNIDAD = "UNIDAD", "Unidad inmobiliaria"
        FINANCIAMIENTO = "FINANCIAMIENTO", "Financiamiento"
        FECHA = "FECHA", "Fecha comercial"
        EJECUTIVO = "EJECUTIVO", "Ejecutivo"
        OTRO = "OTRO", "Otro"

    # Identificación
    id_modificacion = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="historial_modificaciones")
    detalle = models.ForeignKey(VentaDetalle, on_delete=models.PROTECT, related_name="historial_modificaciones", null=True, blank=True)

    # Información de la modificación
    tipo_modificacion = models.CharField(verbose_name="Tipo de modificación", max_length=30, choices=TipoModificacion.choices)
    campo_modificado = models.CharField(verbose_name="Campo modificado", max_length=100)
    valor_anterior = models.JSONField(verbose_name="Valor anterior", null=True, blank=True)
    valor_nuevo = models.JSONField(verbose_name="Valor nuevo", null=True, blank=True)
    motivo = models.TextField(verbose_name="Motivo de modificación")

    # Auditoría
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="modificaciones_venta")
    fecha_modificacion = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        errores = {}

        if self.detalle_id and self.venta_id != self.detalle.venta_id:
            errores["detalle"] = "El detalle debe pertenecer a la misma venta."

        if self.valor_anterior == self.valor_nuevo:
            errores["valor_nuevo"] = "El valor nuevo debe ser diferente del anterior."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "historial_modificacion_venta"
        verbose_name = "Historial de modificación de venta"
        verbose_name_plural = "Historial de modificaciones de venta"
        ordering = ["-fecha_modificacion"]

    def __str__(self):
        return f"Venta #{self.venta_id} - {self.campo_modificado}"
