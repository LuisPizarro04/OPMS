from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from gestion_empresa.models import Empresa
from utils_project.choices import IS_DISPONIBLE_CHOICES, ORIENTACION_VIVIENDA, PISO, norte, uno


def validar_positivo(value):
    if value < 0:
        raise ValidationError('El valor debe ser un número positivo mayor o igual a 0.')


class Condominio(models.Model):
    id_condominio = models.BigAutoField(primary_key=True)

    nombre_condominio = models.CharField(
        verbose_name="Nombre",
        max_length=150
    )

    alias_condominio = models.CharField(
        verbose_name="Alias",
        max_length=50
    )

    requiere_bodega_fija = models.BooleanField(verbose_name="Requiere bodega fija", default=True)
    requiere_estacionamiento_fijo = models.BooleanField(verbose_name="Requiere estacionamiento fijo", default=True)

    fecha_venta_condominio = models.DateField(
        verbose_name="Fecha inicio de ventas",
        null=True,
        blank=True
    )

    direccion_proyecto = models.CharField(
        verbose_name="Dirección",
        max_length=255
    )

    empresa_vende = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name="condominios",
        verbose_name="Empresa"
    )

    estado_condominio = models.CharField(
        verbose_name="Estado",
        max_length=30,
        choices=IS_DISPONIBLE_CHOICES,
        default=IS_DISPONIBLE_CHOICES[0][0]
    )

    class Meta:
        db_table = "condominio"
        verbose_name = "Condominio"
        verbose_name_plural = "Condominios"
        ordering = ["nombre_condominio"]

    def __str__(self):
        return self.alias_condominio


class Etapa(models.Model):
    id_etapa_condominio = models.BigAutoField(primary_key=True)

    id_condominio = models.ForeignKey(
        Condominio,
        on_delete=models.PROTECT,
        related_name="etapas",
        verbose_name="Condominio"
    )

    nombre_etapa = models.CharField(
        verbose_name="Nombre",
        max_length=100
    )

    class Meta:
        db_table = "etapa_proyecto"
        verbose_name = "Etapa"
        verbose_name_plural = "Etapas"
        ordering = ["id_condominio", "nombre_etapa"]
        constraints = [
            models.UniqueConstraint(
                fields=["id_condominio", "nombre_etapa"],
                name="unique_etapa_condominio"
            )
        ]

    def __str__(self):
        return f"{self.id_condominio.alias_condominio} - {self.nombre_etapa}"


class SubEtapa(models.Model):
    id_sub_etapa = models.BigAutoField(primary_key=True)

    etapa = models.ForeignKey(
        Etapa,
        on_delete=models.PROTECT,
        related_name="subetapas",
        verbose_name="Etapa"
    )

    nombre_sub_etapa = models.CharField(
        verbose_name="Nombre",
        max_length=50
    )

    class Meta:
        db_table = "sub_etapa_proyecto"
        verbose_name = "Subetapa"
        verbose_name_plural = "Subetapas"
        ordering = ["etapa", "nombre_sub_etapa"]
        constraints = [
            models.UniqueConstraint(
                fields=["etapa", "nombre_sub_etapa"],
                name="unique_subetapa_etapa"
            )
        ]

    def __str__(self):
        return f"{self.etapa.nombre_etapa} - {self.nombre_sub_etapa}"


class Torre(models.Model):
    id_torre = models.BigAutoField(primary_key=True)

    etapa = models.ForeignKey(
        Etapa,
        on_delete=models.PROTECT,
        related_name="torres",
        verbose_name="Etapa"
    )

    subetapa = models.ForeignKey(
        SubEtapa,
        on_delete=models.PROTECT,
        related_name="torres",
        null=True,
        blank=True,
        verbose_name="Subetapa"
    )

    nombre_torre = models.CharField(
        verbose_name="Nombre",
        max_length=100
    )

    estado_torre = models.CharField(
        verbose_name="Estado",
        max_length=30,
        choices=IS_DISPONIBLE_CHOICES,
        default=IS_DISPONIBLE_CHOICES[0][0]
    )

    def clean(self):
        super().clean()

        if self.subetapa_id and self.etapa_id:
            if self.subetapa.etapa_id != self.etapa_id:
                raise ValidationError({
                    "subetapa": "La subetapa debe pertenecer a la etapa seleccionada."
                })

    class Meta:
        db_table = "torre"
        verbose_name = "Torre"
        verbose_name_plural = "Torres"
        ordering = ["etapa", "nombre_torre"]
        constraints = [
            models.UniqueConstraint(
                fields=["etapa", "nombre_torre"],
                name="unique_torre_etapa"
            )
        ]

    def __str__(self):
        return f"{self.etapa.nombre_etapa} - {self.nombre_torre}"


class Modelo(models.Model):
    id_modelo = models.BigAutoField(primary_key=True)

    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.PROTECT,
        related_name="modelos",
        verbose_name="Condominio"
    )

    nombre_modelo = models.CharField(
        verbose_name="Nombre",
        max_length=50
    )

    programa_modelo = models.CharField(
        verbose_name="Programa",
        max_length=50
    )

    estado_modelo = models.CharField(
        verbose_name="Estado",
        max_length=30,
        choices=IS_DISPONIBLE_CHOICES,
        default=IS_DISPONIBLE_CHOICES[0][0]
    )

    class Meta:
        db_table = "modelo"
        verbose_name = "Modelo"
        verbose_name_plural = "Modelos"
        ordering = ["condominio", "nombre_modelo"]
        constraints = [
            models.UniqueConstraint(
                fields=["condominio", "nombre_modelo"],
                name="unique_modelo_condominio"
            )
        ]

    def __str__(self):
        return f"{self.condominio.alias_condominio} - {self.nombre_modelo}"


class Bodega(models.Model):
    id_bodega = models.BigAutoField(primary_key=True)

    # Identificación
    condominio = models.ForeignKey(Condominio, on_delete=models.PROTECT, related_name="bodegas")
    numero_bodega = models.CharField(verbose_name="Número de bodega", max_length=20)
    rol_bodega = models.CharField(verbose_name="Rol de bodega", max_length=50, blank=True, default="")

    # Características físicas
    superficie_m2 = models.DecimalField(verbose_name="Superficie m²", max_digits=8, decimal_places=2, null=True, blank=True, validators=[validar_positivo])

    # Valor comercial
    precio_uf = models.DecimalField(verbose_name="Precio UF", max_digits=12, decimal_places=2, default=0, validators=[validar_positivo])

    # Control
    habilitada_venta = models.BooleanField(verbose_name="Habilitada para venta", default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bodegas"
        verbose_name = "Bodega"
        verbose_name_plural = "Bodegas"
        ordering = ["condominio", "numero_bodega"]
        constraints = [
            models.UniqueConstraint(fields=["condominio", "numero_bodega"], name="unique_bodega_condominio")
        ]

    def __str__(self):
        return f"{self.condominio.alias_condominio} - Bodega {self.numero_bodega}"


class Estacionamiento(models.Model):
    id_estacionamiento = models.BigAutoField(primary_key=True)

    # Identificación
    condominio = models.ForeignKey(Condominio, on_delete=models.PROTECT, related_name="estacionamientos")
    numero_estacionamiento = models.CharField(verbose_name="Número de estacionamiento", max_length=20)
    rol_estacionamiento = models.CharField(verbose_name="Rol de estacionamiento", max_length=50, blank=True, default="")

    # Características físicas
    superficie_m2 = models.DecimalField(verbose_name="Superficie m²", max_digits=8, decimal_places=2, null=True, blank=True, validators=[validar_positivo])

    # Valor comercial
    precio_uf = models.DecimalField(verbose_name="Precio UF", max_digits=12, decimal_places=2, default=0, validators=[validar_positivo])

    # Control
    habilitado_venta = models.BooleanField(verbose_name="Habilitado para venta", default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "estacionamientos"
        verbose_name = "Estacionamiento"
        verbose_name_plural = "Estacionamientos"
        ordering = ["condominio", "numero_estacionamiento"]
        constraints = [
            models.UniqueConstraint(fields=["condominio", "numero_estacionamiento"], name="unique_estacionamiento_condominio")
        ]

    def __str__(self):
        return f"{self.condominio.alias_condominio} - Estacionamiento {self.numero_estacionamiento}"


class Departamento(models.Model):
    id_departamento = models.BigAutoField(primary_key=True)

    # Ubicación
    torre = models.ForeignKey(Torre, on_delete=models.PROTECT, related_name="departamentos")
    modelo = models.ForeignKey(Modelo, on_delete=models.PROTECT, related_name="departamentos")

    # Identificación
    numero_departamento = models.CharField(verbose_name="Número de departamento", max_length=20)
    rol_departamento = models.CharField(verbose_name="Rol de departamento", max_length=50, blank=True, default="")

    # Características físicas
    orientacion = models.CharField(verbose_name="Orientación", max_length=30, choices=ORIENTACION_VIVIENDA, default=norte)
    piso = models.CharField(verbose_name="Piso", max_length=30, choices=PISO, default=uno)
    superficie_vivienda_m2 = models.DecimalField(verbose_name="Superficie vivienda m²", max_digits=8, decimal_places=2, validators=[validar_positivo])
    superficie_terraza_m2 = models.DecimalField(verbose_name="Superficie terraza m²", max_digits=8, decimal_places=2, default=0, validators=[validar_positivo])
    superficie_total_m2 = models.DecimalField(verbose_name="Superficie total m²", max_digits=8, decimal_places=2, validators=[validar_positivo])
    prorrateo = models.DecimalField(verbose_name="Prorrateo (%)", max_digits=8, decimal_places=4, null=True, blank=True, validators=[validar_positivo])

    # Unidades incluidas obligatoriamente en la venta
    bodega_fija = models.OneToOneField(Bodega, on_delete=models.PROTECT, related_name="departamento_fijo", null=True, blank=True)
    estacionamiento_fijo = models.OneToOneField(Estacionamiento, on_delete=models.PROTECT, related_name="departamento_fijo", null=True, blank=True)

    # Valores comerciales en UF
    precio_inicial_uf = models.DecimalField(verbose_name="Precio inicial UF", max_digits=12, decimal_places=2, null=True, blank=True, validators=[validar_positivo])
    precio_lista_uf = models.DecimalField(verbose_name="Precio lista UF", max_digits=12, decimal_places=2, null=True, blank=True, validators=[validar_positivo])
    descuento_maximo_porcentaje = models.DecimalField(verbose_name="Descuento máximo (%)", max_digits=5, decimal_places=2, null=True, blank=True, validators=[validar_positivo])

    # Otros valores
    valor_cchc = models.DecimalField(verbose_name="Valor CChC", max_digits=14, decimal_places=2, null=True, blank=True, validators=[validar_positivo])
    fondo_puesta_marcha = models.PositiveBigIntegerField(verbose_name="Fondo puesta en marcha (CLP)", null=True, blank=True)

    # Control de comercialización
    habilitado_venta = models.BooleanField(verbose_name="Habilitado para venta", default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()

        if self.torre_id and self.modelo_id:
            condominio_torre_id = self.torre.etapa.id_condominio_id
            if self.modelo.condominio_id != condominio_torre_id:
                raise ValidationError({"modelo": "El modelo debe pertenecer al mismo condominio que la torre."})

        if self.torre_id:
            condominio_id = self.torre.etapa.id_condominio_id

            if self.bodega_fija_id and self.bodega_fija.condominio_id != condominio_id:
                raise ValidationError({"bodega_fija": "La bodega debe pertenecer al mismo condominio que el departamento."})

            if self.estacionamiento_fijo_id and self.estacionamiento_fijo.condominio_id != condominio_id:
                raise ValidationError({"estacionamiento_fijo": "El estacionamiento debe pertenecer al mismo condominio que el departamento."})

        if self.habilitado_venta and self.torre_id:
            condominio = self.torre.etapa.id_condominio
            errores = {}
            if condominio.requiere_bodega_fija and not self.bodega_fija_id:
                errores["bodega_fija"] = "Este condominio requiere una bodega fija para habilitar la venta."
            if condominio.requiere_estacionamiento_fijo and not self.estacionamiento_fijo_id:
                errores["estacionamiento_fijo"] = "Este condominio requiere un estacionamiento fijo para habilitar la venta."
            if errores:
                raise ValidationError(errores)

        if self.descuento_maximo_porcentaje is not None and self.descuento_maximo_porcentaje > 100:
            raise ValidationError({"descuento_maximo_porcentaje": "El descuento máximo no puede superar el 100 %."})

    class Meta:
        db_table = "departamentos"
        verbose_name = "Departamento"
        verbose_name_plural = "Departamentos"
        ordering = ["torre", "numero_departamento"]
        constraints = [
            models.UniqueConstraint(fields=["torre", "numero_departamento"], name="unique_departamento_torre"),
            models.CheckConstraint(condition=Q(descuento_maximo_porcentaje__isnull=True) | Q(descuento_maximo_porcentaje__lte=100), name="departamento_descuento_max_100")
        ]

    def __str__(self):
        return f"{self.torre.nombre_torre} - Depto. {self.numero_departamento}"



class BloqueoUnidad(models.Model):
    class Motivo(models.TextChoices):
        DESISTIMIENTO = "DESISTIMIENTO", "Desistimiento"
        ADMINISTRATIVO = "ADMINISTRATIVO", "Administrativo"
        DOCUMENTAL = "DOCUMENTAL", "Documental"
        MANTENCION = "MANTENCION", "Mantención"
        OTRO = "OTRO", "Otro"

    id_bloqueo = models.BigAutoField(primary_key=True)

    # Unidad afectada
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, related_name="bloqueos", null=True, blank=True)
    bodega = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name="bloqueos", null=True, blank=True)
    estacionamiento = models.ForeignKey(Estacionamiento, on_delete=models.PROTECT, related_name="bloqueos", null=True, blank=True)

    # Información del bloqueo
    motivo = models.CharField(verbose_name="Motivo", max_length=30, choices=Motivo.choices)
    descripcion = models.TextField(verbose_name="Descripción", blank=True, default="")
    fecha_inicio = models.DateTimeField(verbose_name="Fecha de inicio", default=timezone.now)
    fecha_fin = models.DateTimeField(verbose_name="Fecha de término", null=True, blank=True)

    # Auditoría
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bloqueos_creados")
    finalizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bloqueos_finalizados", null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        unidades = [self.departamento_id, self.bodega_id, self.estacionamiento_id]

        if sum(unidad is not None for unidad in unidades) != 1:
            raise ValidationError("Debe seleccionar exactamente una unidad para el bloqueo.")

        if self.fecha_fin and self.fecha_inicio and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({"fecha_fin": "La fecha de término no puede ser anterior al inicio."})

    class Meta:
        db_table = "bloqueos_unidad"
        verbose_name = "Bloqueo de unidad"
        verbose_name_plural = "Bloqueos de unidades"
        ordering = ["-fecha_inicio"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(departamento__isnull=False, bodega__isnull=True, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=False, estacionamiento__isnull=True) |
                    Q(departamento__isnull=True, bodega__isnull=True, estacionamiento__isnull=False)
                ),
                name="bloqueo_exactamente_una_unidad"
            ),
            models.CheckConstraint(
                condition=Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=models.F("fecha_inicio")),
                name="bloqueo_fechas_validas"
            )
        ]

    @property
    def activo(self):
        return self.fecha_fin is None or self.fecha_fin > timezone.now()

    def __str__(self):
        unidad = self.departamento or self.bodega or self.estacionamiento
        return f"Bloqueo {self.id_bloqueo} - {unidad}"


class HistorialAsignacionUnidad(models.Model):
    class TipoUnidad(models.TextChoices):
        BODEGA = "BODEGA", "Bodega"
        ESTACIONAMIENTO = "ESTACIONAMIENTO", "Estacionamiento"

    id_historial = models.BigAutoField(primary_key=True)

    # Departamento afectado
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, related_name="historial_asignaciones")
    tipo_unidad = models.CharField(verbose_name="Tipo de unidad", max_length=20, choices=TipoUnidad.choices)

    # Cambio de bodega
    bodega_anterior = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name="asignaciones_anteriores", null=True, blank=True)
    bodega_nueva = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name="asignaciones_nuevas", null=True, blank=True)

    # Cambio de estacionamiento
    estacionamiento_anterior = models.ForeignKey(Estacionamiento, on_delete=models.PROTECT, related_name="asignaciones_anteriores", null=True, blank=True)
    estacionamiento_nuevo = models.ForeignKey(Estacionamiento, on_delete=models.PROTECT, related_name="asignaciones_nuevas", null=True, blank=True)

    # Justificación y auditoría
    motivo = models.TextField(verbose_name="Motivo del cambio")
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reasignaciones_realizadas")
    fecha_cambio = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.tipo_unidad == self.TipoUnidad.BODEGA:
            if self.estacionamiento_anterior_id or self.estacionamiento_nuevo_id:
                raise ValidationError("Una reasignación de bodega no debe contener estacionamientos.")

            if not self.bodega_nueva_id:
                raise ValidationError({"bodega_nueva": "Debe indicar la nueva bodega."})

            if self.bodega_anterior_id == self.bodega_nueva_id:
                raise ValidationError("La bodega nueva debe ser diferente de la anterior.")

        elif self.tipo_unidad == self.TipoUnidad.ESTACIONAMIENTO:
            if self.bodega_anterior_id or self.bodega_nueva_id:
                raise ValidationError("Una reasignación de estacionamiento no debe contener bodegas.")

            if not self.estacionamiento_nuevo_id:
                raise ValidationError({"estacionamiento_nuevo": "Debe indicar el nuevo estacionamiento."})

            if self.estacionamiento_anterior_id == self.estacionamiento_nuevo_id:
                raise ValidationError("El estacionamiento nuevo debe ser diferente del anterior.")

        if self.departamento_id:
            condominio_id = self.departamento.torre.etapa.id_condominio_id
            if self.tipo_unidad == self.TipoUnidad.BODEGA:
                if self.bodega_anterior_id and self.bodega_anterior.condominio_id != condominio_id:
                    raise ValidationError({"bodega_anterior": "La bodega anterior debe pertenecer al condominio del departamento."})
                if self.bodega_nueva_id and self.bodega_nueva.condominio_id != condominio_id:
                    raise ValidationError({"bodega_nueva": "La bodega nueva debe pertenecer al condominio del departamento."})
            elif self.tipo_unidad == self.TipoUnidad.ESTACIONAMIENTO:
                if self.estacionamiento_anterior_id and self.estacionamiento_anterior.condominio_id != condominio_id:
                    raise ValidationError({"estacionamiento_anterior": "El estacionamiento anterior debe pertenecer al condominio del departamento."})
                if self.estacionamiento_nuevo_id and self.estacionamiento_nuevo.condominio_id != condominio_id:
                    raise ValidationError({"estacionamiento_nuevo": "El estacionamiento nuevo debe pertenecer al condominio del departamento."})

    class Meta:
        db_table = "historial_asignacion_unidad"
        verbose_name = "Historial de asignación"
        verbose_name_plural = "Historial de asignaciones"
        ordering = ["-fecha_cambio"]

    def __str__(self):
        return f"{self.departamento} - {self.get_tipo_unidad_display()} - {self.fecha_cambio:%d/%m/%Y}"
