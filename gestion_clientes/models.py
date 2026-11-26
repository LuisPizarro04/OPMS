
from django.db import models
from utils_project.choices import (
    CLIENTES_CHOICES,
    SEXO_CHOICES,
    REGIONES_CHOICES,
    ESTADO_CIVIL_CHOICES,
    ENSENAGSA_CHOICES,
)


class Nacionalidad(models.Model):
    id_nacionalidad = models.BigAutoField(primary_key=True)

    nombre_nacionalidad = models.CharField(
        max_length=100,
        unique=True
    )

    class Meta:
        db_table = "nacionalidade"
        verbose_name = "Nacionalidad"
        verbose_name_plural = "Nacionalidades"
        ordering = ["nombre_nacionalidad"]

    def __str__(self):
        return self.nombre_nacionalidad


class AreaProfesion(models.Model):
    id_area_profesion = models.BigAutoField(primary_key=True)

    nombre_area_profesion = models.CharField(
        max_length=100,
        unique=True
    )

    class Meta:
        db_table = "area_profesion"
        verbose_name = "Área de profesión"
        verbose_name_plural = "Áreas de profesión"
        ordering = ["nombre_area_profesion"]

    def __str__(self):
        return self.nombre_area_profesion


class Profesion(models.Model):
    id_profesion = models.BigAutoField(primary_key=True)

    id_area_profesion = models.ForeignKey(
        AreaProfesion,
        on_delete=models.PROTECT,
        related_name="profesiones"
    )

    nombre_profesion = models.CharField(max_length=100)

    class Meta:
        db_table = "profesione"
        verbose_name = "Profesión"
        verbose_name_plural = "Profesiones"
        ordering = ["nombre_profesion"]
        constraints = [
            models.UniqueConstraint(
                fields=["id_area_profesion", "nombre_profesion"],
                name="unique_profesion_area"
            )
        ]

    def __str__(self):
        return self.nombre_profesion


class Cliente(models.Model):

    TIPO_DOCUMENTO_CHOICES = [
        ("RUT", "RUT chileno"),
        ("PASAPORTE", "Pasaporte"),
        ("DNI", "Documento nacional de identidad"),
        ("OTRO", "Otro documento"),
    ]

    id_cliente = models.BigAutoField(primary_key=True)

    tipo_cliente = models.CharField(
        choices=CLIENTES_CHOICES,
        max_length=50,
        default=CLIENTES_CHOICES[0][0]
    )

    tipo_documento = models.CharField(
        max_length=20,
        choices=TIPO_DOCUMENTO_CHOICES,
        default="RUT"
    )

    numero_documento = models.CharField(
        max_length=30
    )

    id_nacionalidad = models.ForeignKey(
        Nacionalidad,
        on_delete=models.PROTECT,
        related_name="clientes"
    )

    nombres_1 = models.CharField(max_length=100)

    nombres_2 = models.CharField(
        max_length=100,
        blank=True
    )

    apellidos_1 = models.CharField(max_length=100)

    apellidos_2 = models.CharField(
        max_length=100,
        blank=True
    )

    fecha_nacimiento = models.DateField(
        null=True,
        blank=True
    )

    genero = models.CharField(
        max_length=30,
        choices=SEXO_CHOICES,
        blank=True,
        default=""
    )

    correo = models.EmailField(
        blank=True
    )

    telefono = models.CharField(
        max_length=20,
        blank=True
    )

    region = models.CharField(
        max_length=31,
        choices=REGIONES_CHOICES,
        blank=True,
        default=""
    )

    ciudad = models.CharField(
        max_length=100,
        blank=True
    )

    direccion = models.CharField(
        max_length=255,
        blank=True
    )

    renta = models.PositiveBigIntegerField(
        null=True,
        blank=True
    )

    id_profesion = models.ForeignKey(
        Profesion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="clientes"
    )

    estado_civil = models.CharField(
        max_length=30,
        choices=ESTADO_CIVIL_CHOICES,
        blank=True,
        default=""
    )

    nivel_educacional = models.CharField(
        max_length=100,
        choices=ENSENAGSA_CHOICES,
        blank=True,
        default=""
    )

    activo = models.BooleanField(default=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "clientes"
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        ordering = ["apellidos_1", "nombres_1"]
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_documento", "numero_documento"],
                name="unique_tipo_numero_documento"
            )
        ]

    def __str__(self):
        return (
            f"{self.nombres_1} {self.apellidos_1} "
            f"({self.numero_documento})"
        )
