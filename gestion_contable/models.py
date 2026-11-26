
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum

from gestion_operaciones.models import CompromisoPago
from gestion_ventas.models import VentaCabecera


class Banco(models.Model):

    # Identificación
    id_banco = models.BigAutoField(primary_key=True)
    codigo = models.CharField(verbose_name="Código", max_length=30, unique=True)
    nombre = models.CharField(verbose_name="Nombre del banco", max_length=150, unique=True)

    # Configuración
    activo = models.BooleanField(verbose_name="Activo", default=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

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
        db_table = "bancos"
        verbose_name = "Banco"
        verbose_name_plural = "Bancos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class FormaPago(models.Model):

    # Identificación
    id_forma_pago = models.BigAutoField(primary_key=True)
    codigo = models.CharField(verbose_name="Código", max_length=40, unique=True)
    nombre = models.CharField(verbose_name="Nombre", max_length=120, unique=True)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")

    # Configuración
    requiere_banco = models.BooleanField(verbose_name="Requiere banco", default=False)
    requiere_referencia = models.BooleanField(verbose_name="Requiere número de referencia", default=False)
    activo = models.BooleanField(verbose_name="Activo", default=True)
    orden = models.PositiveIntegerField(verbose_name="Orden", default=0)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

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
        db_table = "formas_pago"
        verbose_name = "Forma de pago"
        verbose_name_plural = "Formas de pago"
        ordering = ["orden", "nombre"]

    def __str__(self):
        return self.nombre




class ValorUF(models.Model):

    class OrigenValor(models.TextChoices):
        CMF = "CMF", "Comisión para el Mercado Financiero"
        BANCO_CENTRAL = "BANCO_CENTRAL", "Banco Central de Chile"
        MANUAL = "MANUAL", "Ingreso manual"
        OTRO = "OTRO", "Otra fuente"

    # Identificación
    id_valor_uf = models.BigAutoField(primary_key=True)
    fecha = models.DateField(verbose_name="Fecha", unique=True)

    # Valor de la UF
    valor_clp = models.DecimalField(verbose_name="Valor UF en CLP", max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    origen = models.CharField(verbose_name="Origen del valor", max_length=20, choices=OrigenValor.choices, default=OrigenValor.MANUAL)

    # Información complementaria
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        errores = {}

        if self.valor_clp is not None:
            try:
                valor = Decimal(str(self.valor_clp))
                if not valor.is_finite() or valor <= 0:
                    errores["valor_clp"] = "El valor de la UF debe ser un número positivo."
            except (ValueError, TypeError, ArithmeticError, InvalidOperation):
                errores["valor_clp"] = "Debe ingresar un valor de UF válido."

        # Evitar cambios retroactivos de la UF utilizada por pagos confirmados.
        if self.pk:
            anterior = type(self).objects.filter(pk=self.pk).values("valor_clp", "fecha").first()
            if anterior and (anterior["valor_clp"] != self.valor_clp or anterior["fecha"] != self.fecha):
                if self.pagos.filter(estado="CONFIRMADO").exists():
                    errores["valor_clp"] = "No se puede modificar una UF utilizada en pagos confirmados."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "valores_uf"
        verbose_name = "Valor UF"
        verbose_name_plural = "Valores UF"
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(condition=models.Q(valor_clp__gt=0), name="valor_uf_positivo")
        ]

    def __str__(self):
        return f"{self.fecha:%d-%m-%Y} - ${self.valor_clp:,.2f}"


class Pago(models.Model):

    class EstadoPago(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente de confirmación"
        CONFIRMADO = "CONFIRMADO", "Confirmado"
        ANULADO = "ANULADO", "Anulado"

    class Moneda(models.TextChoices):
        CLP = "CLP", "Peso chileno"
        UF = "UF", "Unidad de Fomento"

    # Identificación
    id_pago = models.BigAutoField(primary_key=True)
    venta = models.ForeignKey(VentaCabecera, on_delete=models.PROTECT, related_name="pagos_contables", verbose_name="Venta")

    # Fechas y montos (fecha_pago corresponde a la fecha efectiva/contable)
    fecha_pago = models.DateField(verbose_name="Fecha efectiva del pago")
    fecha_registro = models.DateTimeField(auto_now_add=True)
    moneda = models.CharField(verbose_name="Moneda original", max_length=3, choices=Moneda.choices, default=Moneda.CLP)
    monto_original = models.DecimalField(verbose_name="Monto original", max_digits=18, decimal_places=4)
    monto_clp = models.DecimalField(verbose_name="Monto equivalente en CLP", max_digits=18, decimal_places=2)
    monto_uf = models.DecimalField(verbose_name="Monto equivalente en UF", max_digits=18, decimal_places=6)

    # Valor histórico usado para la conversión
    valor_uf = models.ForeignKey(ValorUF, on_delete=models.PROTECT, related_name="pagos", verbose_name="Valor UF aplicado")
    valor_uf_aplicado = models.DecimalField(verbose_name="Valor UF histórico aplicado", max_digits=12, decimal_places=2)

    # Medio de pago
    forma_pago = models.ForeignKey(FormaPago, on_delete=models.PROTECT, related_name="pagos", verbose_name="Forma de pago")
    banco = models.ForeignKey(Banco, on_delete=models.PROTECT, related_name="pagos", verbose_name="Banco", null=True, blank=True)
    numero_referencia = models.CharField(verbose_name="Número de referencia", max_length=120, blank=True, default="")

    # Estado y observaciones
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoPago.choices, default=EstadoPago.PENDIENTE)
    fecha_confirmacion = models.DateTimeField(verbose_name="Fecha de confirmación", null=True, blank=True)
    motivo_anulacion = models.TextField(verbose_name="Motivo de anulación", blank=True, default="")
    fecha_anulacion = models.DateTimeField(verbose_name="Fecha de anulación", null=True, blank=True)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Auditoría
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pagos_registrados", null=True, blank=True)
    confirmado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pagos_confirmados", null=True, blank=True)
    anulado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pagos_anulados", null=True, blank=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        errores = {}

        # Montos y valor de conversión deben ser positivos y finitos
        for campo in ("monto_original", "monto_clp", "monto_uf", "valor_uf_aplicado"):
            valor = getattr(self, campo)
            if valor is not None:
                try:
                    numero = Decimal(str(valor))
                    if not numero.is_finite() or numero <= 0:
                        errores[campo] = "Debe ingresar un monto positivo y finito."
                except (ValueError, TypeError, ArithmeticError, InvalidOperation):
                    errores[campo] = "Debe ingresar un número válido."

        # La UF debe corresponder a la fecha efectiva del pago
        if self.valor_uf_id and self.fecha_pago:
            if self.valor_uf.fecha != self.fecha_pago:
                errores["valor_uf"] = "El valor UF debe corresponder a la fecha efectiva del pago."
            elif self.valor_uf_aplicado is not None and self.valor_uf_aplicado != self.valor_uf.valor_clp:
                errores["valor_uf_aplicado"] = "El valor UF aplicado debe coincidir con el valor histórico seleccionado."

        # Comprobar equivalencias usando la UF histórica y redondeo financiero.
        campos = (self.monto_original, self.monto_clp, self.monto_uf, self.valor_uf_aplicado)
        try:
            if all(v is not None and Decimal(str(v)).is_finite() and Decimal(str(v)) > 0 for v in campos):
                original = Decimal(str(self.monto_original))
                clp = Decimal(str(self.monto_clp))
                uf = Decimal(str(self.monto_uf))
                tasa = Decimal(str(self.valor_uf_aplicado))
                clp_esperado = (original * tasa if self.moneda == self.Moneda.UF else original).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                uf_esperado = (original if self.moneda == self.Moneda.UF else original / tasa).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
                if abs(clp - clp_esperado) > Decimal("0.01"):
                    errores["monto_clp"] = "El monto CLP no coincide con la moneda original y la UF aplicada."
                if abs(uf - uf_esperado) > Decimal("0.000001"):
                    errores["monto_uf"] = "El monto UF no coincide con la moneda original y la UF aplicada."
        except (ValueError, TypeError, ArithmeticError, InvalidOperation, ZeroDivisionError):
            pass  # Los errores de formato se informan en las validaciones anteriores.

        # Exigencias de la forma de pago
        if self.forma_pago_id:
            if self.forma_pago.requiere_banco and not self.banco_id:
                errores["banco"] = "Esta forma de pago requiere un banco."
            if self.forma_pago.requiere_referencia and not str(self.numero_referencia or "").strip():
                errores["numero_referencia"] = "Esta forma de pago requiere un número de referencia."

        # Datos de confirmación y anulación
        if self.estado == self.EstadoPago.CONFIRMADO:
            if not self.fecha_confirmacion:
                errores["fecha_confirmacion"] = "Debe registrar la fecha de confirmación."
            if not self.confirmado_por_id:
                errores["confirmado_por"] = "Debe identificar quién confirmó el pago."
        if self.estado == self.EstadoPago.ANULADO:
            if not str(self.motivo_anulacion or "").strip():
                errores["motivo_anulacion"] = "Debe indicar el motivo de anulación."
            if not self.fecha_anulacion:
                errores["fecha_anulacion"] = "Debe registrar la fecha de anulación."
            if not self.anulado_por_id:
                errores["anulado_por"] = "Debe identificar quién anuló el pago."

        if self.estado != self.EstadoPago.ANULADO and (self.fecha_anulacion or self.anulado_por_id or str(self.motivo_anulacion or "").strip()):
            errores["fecha_anulacion"] = "Solo los pagos anulados pueden tener datos de anulación."

        if self.estado == self.EstadoPago.PENDIENTE and (self.fecha_confirmacion or self.confirmado_por_id):
            errores["fecha_confirmacion"] = "Un pago pendiente no debe registrar confirmación."

        if self.pk:
            anterior = type(self).objects.filter(pk=self.pk).values("estado", "venta_id", "monto_uf", "fecha_pago", "valor_uf_aplicado").first()
            if anterior and anterior["estado"] == self.EstadoPago.CONFIRMADO:
                for campo in ("venta_id", "monto_uf", "fecha_pago", "valor_uf_aplicado"):
                    if getattr(self, campo) != anterior[campo]:
                        errores[campo.removesuffix("_id")] = "Los datos financieros de un pago confirmado no se modifican; registre una corrección auditada."
            if self.estado == self.EstadoPago.ANULADO and self.aplicaciones.filter(estado="ACTIVA").exists():
                errores["estado"] = "Debe reversar todas las aplicaciones activas antes de anular el pago."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "pagos"
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ["-fecha_pago", "-fecha_registro"]
        indexes = [
            models.Index(fields=["venta", "estado"], name="pago_venta_estado_idx"),
            models.Index(fields=["fecha_pago", "estado"], name="pago_fecha_estado_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(monto_original__gt=0), name="pago_monto_original_positivo"),
            models.CheckConstraint(condition=Q(monto_clp__gt=0), name="pago_monto_clp_positivo"),
            models.CheckConstraint(condition=Q(monto_uf__gt=0), name="pago_monto_uf_positivo"),
            models.CheckConstraint(condition=Q(valor_uf_aplicado__gt=0), name="pago_valor_uf_positivo"),
            models.CheckConstraint(condition=~Q(estado="ANULADO") | Q(fecha_anulacion__isnull=False), name="pago_anulado_con_fecha"),
        ]

    def __str__(self):
        return f"Pago #{self.id_pago} - Venta #{self.venta_id} - {self.monto_uf} UF"


class AplicacionPago(models.Model):

    class EstadoAplicacion(models.TextChoices):
        ACTIVA = "ACTIVA", "Activa"
        REVERSADA = "REVERSADA", "Reversada"

    # Identificación
    id_aplicacion_pago = models.BigAutoField(primary_key=True)
    pago = models.ForeignKey(Pago, on_delete=models.PROTECT, related_name="aplicaciones", verbose_name="Pago")
    compromiso_pago = models.ForeignKey(CompromisoPago, on_delete=models.PROTECT, related_name="aplicaciones_contables", verbose_name="Compromiso de pago")

    # Imputación del pago
    monto_aplicado_uf = models.DecimalField(verbose_name="Monto aplicado en UF", max_digits=18, decimal_places=6)
    estado = models.CharField(verbose_name="Estado", max_length=20, choices=EstadoAplicacion.choices, default=EstadoAplicacion.ACTIVA)
    observaciones = models.TextField(verbose_name="Observaciones", blank=True, default="")

    # Reversión
    motivo_reversion = models.TextField(verbose_name="Motivo de reversión", blank=True, default="")
    fecha_reversion = models.DateTimeField(verbose_name="Fecha de reversión", null=True, blank=True)
    reversado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="aplicaciones_pago_reversadas", null=True, blank=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    aplicado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="aplicaciones_pago_registradas", null=True, blank=True)

    def clean(self):
        super().clean()
        errores = {}

        # Validar monto
        if self.monto_aplicado_uf is not None:
            try:
                monto = Decimal(str(self.monto_aplicado_uf))
                if not monto.is_finite() or monto <= 0:
                    errores["monto_aplicado_uf"] = "El monto aplicado debe ser mayor que cero."
            except (ValueError, TypeError, ArithmeticError, InvalidOperation):
                errores["monto_aplicado_uf"] = "Debe ingresar un monto válido."

        # Verificar que el pago y el compromiso pertenezcan a la misma venta
        if self.pago_id and self.compromiso_pago_id:
            if self.pago.venta_id != self.compromiso_pago.venta_id:
                errores["compromiso_pago"] = "El compromiso debe pertenecer a la misma venta que el pago."

        # Solo se pueden mantener aplicaciones activas sobre pagos y compromisos válidos.
        if self.pago_id and self.estado == self.EstadoAplicacion.ACTIVA:
            if self.pago.estado != Pago.EstadoPago.CONFIRMADO:
                errores["pago"] = "Solo se pueden aplicar pagos confirmados."

        if self.compromiso_pago_id and self.estado == self.EstadoAplicacion.ACTIVA:
            if self.compromiso_pago.estado != CompromisoPago.EstadoCompromiso.VIGENTE:
                errores["compromiso_pago"] = "Solo se pueden aplicar pagos a compromisos vigentes."

        # El pago puede exceder un compromiso; su aplicación nunca puede exceder
        # el saldo disponible del pago ni el saldo pendiente del compromiso.
        if self.estado == self.EstadoAplicacion.ACTIVA and self.pago_id and self.compromiso_pago_id:
            try:
                monto = Decimal(str(self.monto_aplicado_uf))
                if monto.is_finite() and monto > 0:
                    otras_pago = type(self).objects.filter(pago_id=self.pago_id, estado=self.EstadoAplicacion.ACTIVA).exclude(pk=self.pk).aggregate(total=Sum("monto_aplicado_uf"))["total"] or Decimal("0")
                    otras_compromiso = type(self).objects.filter(compromiso_pago_id=self.compromiso_pago_id, estado=self.EstadoAplicacion.ACTIVA).exclude(pk=self.pk).aggregate(total=Sum("monto_aplicado_uf"))["total"] or Decimal("0")
                    if monto + otras_pago > self.pago.monto_uf:
                        errores["monto_aplicado_uf"] = "La suma de aplicaciones excede el monto disponible del pago."
                    if monto + otras_compromiso > self.compromiso_pago.monto_uf:
                        errores["compromiso_pago"] = "La suma de aplicaciones excede el monto comprometido."
            except (ValueError, TypeError, ArithmeticError, InvalidOperation):
                pass

        if self.pk:
            anterior = type(self).objects.filter(pk=self.pk).values("estado", "pago_id", "compromiso_pago_id", "monto_aplicado_uf").first()
            if anterior:
                for campo in ("pago_id", "compromiso_pago_id", "monto_aplicado_uf"):
                    if getattr(self, campo) != anterior[campo]:
                        errores[campo.removesuffix("_id")] = "Una aplicación registrada no puede cambiar su imputación; revérsela y cree otra."
                if anterior["estado"] == self.EstadoAplicacion.REVERSADA and self.estado != self.EstadoAplicacion.REVERSADA:
                    errores["estado"] = "Una aplicación reversada no puede reactivarse."

        # Validar reversión
        if self.estado == self.EstadoAplicacion.REVERSADA:
            if not isinstance(self.motivo_reversion, str) or not self.motivo_reversion.strip():
                errores["motivo_reversion"] = "Debe registrar el motivo de reversión."

            if not self.fecha_reversion:
                errores["fecha_reversion"] = "Debe registrar la fecha de reversión."

            if not self.reversado_por_id:
                errores["reversado_por"] = "Debe identificar al usuario que reversó la aplicación."

        if self.estado == self.EstadoAplicacion.ACTIVA and (self.fecha_reversion or self.reversado_por_id or str(self.motivo_reversion or "").strip()):
            errores["fecha_reversion"] = "Una aplicación activa no debe tener datos de reversión."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "aplicaciones_pago"
        verbose_name = "Aplicación de pago"
        verbose_name_plural = "Aplicaciones de pagos"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["pago", "estado"], name="aplic_pago_estado_idx"),
            models.Index(fields=["compromiso_pago", "estado"], name="aplic_comp_estado_idx")
        ]
        constraints = [
            models.CheckConstraint(condition=Q(monto_aplicado_uf__gt=0), name="aplic_pago_monto_positivo"),
            models.CheckConstraint(condition=~Q(estado="REVERSADA") | (Q(fecha_reversion__isnull=False) & Q(reversado_por__isnull=False) & ~Q(motivo_reversion="")), name="aplic_pago_reversion_completa"),
            models.CheckConstraint(condition=~Q(estado="ACTIVA") | Q(fecha_reversion__isnull=True), name="aplic_activa_sin_reversion")
        ]

    def __str__(self):
        return f"Aplicación #{self.id_aplicacion_pago} - {self.monto_aplicado_uf} UF"


class HistorialPago(models.Model):

    class TipoAccion(models.TextChoices):
        CREACION = "CREACION", "Creación del pago"
        MODIFICACION = "MODIFICACION", "Modificación del pago"
        CONFIRMACION = "CONFIRMACION", "Confirmación del pago"
        ANULACION = "ANULACION", "Anulación del pago"
        APLICACION = "APLICACION", "Aplicación del pago"
        REVERSION = "REVERSION", "Reversión de aplicación"
        OBSERVACION = "OBSERVACION", "Actualización de observaciones"

    # Identificación
    id_historial_pago = models.BigAutoField(primary_key=True)
    pago = models.ForeignKey(Pago, on_delete=models.PROTECT, related_name="historial", verbose_name="Pago")

    # Información del evento
    tipo_accion = models.CharField(verbose_name="Tipo de acción", max_length=20, choices=TipoAccion.choices)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")
    datos_anteriores = models.JSONField(verbose_name="Datos anteriores", default=dict, blank=True)
    datos_nuevos = models.JSONField(verbose_name="Datos nuevos", default=dict, blank=True)

    # Referencia opcional a la aplicación involucrada
    aplicacion_pago = models.ForeignKey(AplicacionPago, on_delete=models.PROTECT, related_name="eventos_historial", verbose_name="Aplicación de pago", null=True, blank=True)

    # Auditoría
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="eventos_historial_pago", verbose_name="Realizado por")
    fecha_evento = models.DateTimeField(verbose_name="Fecha del evento", auto_now_add=True)

    def clean(self):
        super().clean()
        errores = {}

        # Validar estructura de los datos de auditoría
        if not isinstance(self.datos_anteriores, dict):
            errores["datos_anteriores"] = "Los datos anteriores deben tener formato de objeto JSON."

        if not isinstance(self.datos_nuevos, dict):
            errores["datos_nuevos"] = "Los datos nuevos deben tener formato de objeto JSON."

        # Verificar que la aplicación pertenezca al pago
        if self.pago_id and self.aplicacion_pago_id:
            if self.aplicacion_pago.pago_id != self.pago_id:
                errores["aplicacion_pago"] = "La aplicación debe pertenecer al pago indicado."

        # Exigir una aplicación en eventos relacionados con imputaciones
        if self.tipo_accion in [self.TipoAccion.APLICACION, self.TipoAccion.REVERSION]:
            if not self.aplicacion_pago_id:
                errores["aplicacion_pago"] = "Esta acción requiere identificar la aplicación de pago."

        if errores:
            raise ValidationError(errores)

    class Meta:
        db_table = "historial_pagos"
        verbose_name = "Historial de pago"
        verbose_name_plural = "Historial de pagos"
        ordering = ["-fecha_evento", "-id_historial_pago"]
        indexes = [
            models.Index(fields=["pago", "fecha_evento"], name="hist_pago_fecha_idx"),
            models.Index(fields=["tipo_accion", "fecha_evento"], name="hist_pago_accion_idx")
        ]

    def __str__(self):
        return f"Pago #{self.pago_id} - {self.get_tipo_accion_display()}"
