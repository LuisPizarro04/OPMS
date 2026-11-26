from django.db import models


class Empresa(models.Model):
    id_empresa = models.BigAutoField(primary_key=True)

    # Identificación
    razon_social = models.CharField(
        verbose_name="Razón social",
        max_length=150
    )

    rut_empresa = models.CharField(
        verbose_name="RUT empresa",
        max_length=12,
        unique=True
    )

    # Representación legal
    representante = models.CharField(
        verbose_name="Representante legal",
        max_length=150,
        blank=True
    )

    rut_representante = models.CharField(
        verbose_name="RUT representante",
        max_length=12,
        blank=True
    )

    # Responsables
    gerente_ventas = models.CharField(
        verbose_name="Gerente de ventas",
        max_length=150,
        blank=True
    )

    jefe_operaciones = models.CharField(
        verbose_name="Jefe de operaciones",
        max_length=150,
        blank=True
    )

    # Información administrativa
    banco_alzante = models.CharField(
        verbose_name="Banco alzante",
        max_length=100,
        blank=True
    )

    notaria = models.CharField(
        verbose_name="Notaría",
        max_length=150,
        blank=True
    )

    # Datos bancarios
    banco_transf = models.CharField(
        verbose_name="Banco de transferencia",
        max_length=100,
        blank=True
    )

    tipo_cuenta_transf = models.CharField(
        verbose_name="Tipo de cuenta",
        max_length=50,
        blank=True
    )

    num_cuenta_transf = models.CharField(
        verbose_name="Número de cuenta",
        max_length=50,
        blank=True
    )

    correo_transf = models.EmailField(
        verbose_name="Correo de transferencia",
        max_length=254,
        blank=True
    )

    # Control
    activo = models.BooleanField(default=True)

    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    fecha_actualizacion = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        verbose_name = "Empresa"
        verbose_name_plural = "Empresas"
        db_table = "empresas"
        ordering = ["razon_social"]

    def __str__(self):
        return self.razon_social
