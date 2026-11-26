"""Confirmación de reservas SARAMS 2.0. Borradores = venta RESERVA sin compromisos activos."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from gestion_propiedad.models import BloqueoUnidad
from .models import VentaCabecera, VentaDetalle, CompromisoUnidad, HistorialEstadoVenta


@transaction.atomic
def confirmar_reserva(venta_id, usuario):
    """Confirma de forma atómica los detalles existentes; no modifica precios ni agrega accesorios."""
    if not usuario or not usuario.is_authenticated or not usuario.is_active:
        raise ValidationError('Se requiere un usuario autenticado y activo.')
    venta = VentaCabecera.objects.select_for_update().get(pk=venta_id)
    if venta.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
        raise ValidationError('Solo se pueden confirmar ventas en estado Reserva.')
    if CompromisoUnidad.objects.filter(venta=venta).exists():
        raise ValidationError('Esta venta ya tiene compromisos. No se puede confirmar nuevamente.')
    detalles = list(VentaDetalle.objects.filter(venta=venta).select_related(
        'departamento__torre__etapa__id_condominio', 'bodega', 'estacionamiento'
    ).order_by('id_detalle'))
    principales = [d for d in detalles if d.tipo_unidad == VentaDetalle.TipoUnidad.DEPARTAMENTO]
    if len(principales) != 1:
        raise ValidationError('La reserva debe incluir exactamente un departamento.')
    depto = principales[0].departamento
    if not depto or not depto.habilitado_venta:
        raise ValidationError('El departamento no está habilitado para venta.')
    condominio = depto.torre.etapa.id_condominio
    if condominio.requiere_bodega_fija and not depto.bodega_fija_id:
        raise ValidationError('El departamento no tiene la bodega fija obligatoria.')
    if condominio.requiere_estacionamiento_fijo and not depto.estacionamiento_fijo_id:
        raise ValidationError('El departamento no tiene el estacionamiento fijo obligatorio.')
    if condominio.requiere_bodega_fija and not any(d.tipo_unidad == VentaDetalle.TipoUnidad.BODEGA_FIJA and d.bodega_id == depto.bodega_fija_id for d in detalles):
        raise ValidationError('Falta incorporar la bodega fija como detalle de venta.')
    if condominio.requiere_estacionamiento_fijo and not any(d.tipo_unidad == VentaDetalle.TipoUnidad.ESTACIONAMIENTO_FIJO and d.estacionamiento_id == depto.estacionamiento_fijo_id for d in detalles):
        raise ValidationError('Falta incorporar el estacionamiento fijo como detalle de venta.')
    claves = set()
    for detalle in detalles:
        detalle.full_clean()
        tipo_campo = ('departamento' if detalle.departamento_id else 'bodega' if detalle.bodega_id else 'estacionamiento')
        unidad_id = getattr(detalle, tipo_campo + '_id')
        clave = (tipo_campo, unidad_id)
        if clave in claves:
            raise ValidationError('Una misma unidad aparece más de una vez en los detalles.')
        claves.add(clave)
        activos = CompromisoUnidad.objects.filter(estado=CompromisoUnidad.EstadoCompromiso.ACTIVO, **{tipo_campo + '_id': unidad_id})
        if activos.exists():
            raise ValidationError(f'La unidad {tipo_campo} #{unidad_id} ya está comprometida en otra venta.')
        ahora = timezone.now()
        bloqueos = BloqueoUnidad.objects.filter(**{tipo_campo + '_id': unidad_id}, fecha_inicio__lte=ahora).filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gt=ahora))
        if bloqueos.exists():
            raise ValidationError(f'La unidad {tipo_campo} #{unidad_id} tiene un bloqueo vigente.')
    try:
        # Restricciones únicas parciales en CompromisoUnidad protegen también ante carreras.
        with transaction.atomic():
            for detalle in detalles:
                compromiso = CompromisoUnidad(
                    venta=venta, detalle=detalle, departamento=detalle.departamento,
                    bodega=detalle.bodega, estacionamiento=detalle.estacionamiento,
                    estado=CompromisoUnidad.EstadoCompromiso.ACTIVO, creado_por=usuario,
                )
                compromiso.full_clean()
                compromiso.save()
            HistorialEstadoVenta.objects.create(
                venta=venta, estado_anterior=None,
                estado_nuevo=VentaCabecera.EstadoVenta.RESERVA,
                motivo='Reserva confirmada: unidades comprometidas.', realizado_por=usuario,
            )
    except IntegrityError as exc:
        raise ValidationError('Otra operación comprometió una unidad. Actualice y vuelva a comprobar.') from exc
    return venta


@transaction.atomic
def registrar_desistimiento(venta_id, usuario, motivo, fecha_desistimiento):
    """Desiste una reserva confirmada y libera sus unidades, sin borrar historial."""
    from datetime import date

    if not usuario or not usuario.is_authenticated or not usuario.is_active:
        raise ValidationError('Se requiere un usuario autenticado y activo.')
    motivo = (motivo or '').strip()
    if not motivo:
        raise ValidationError('Debe indicar el motivo del desistimiento.')
    if not isinstance(fecha_desistimiento, date):
        raise ValidationError('Debe indicar una fecha de desistimiento válida.')
    if fecha_desistimiento > timezone.localdate():
        raise ValidationError('La fecha de desistimiento no puede ser futura.')

    venta = VentaCabecera.objects.select_for_update().get(pk=venta_id)
    if venta.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
        raise ValidationError('En esta fase solo se puede desistir una venta en estado Reserva.')
    if venta.fecha_reserva and fecha_desistimiento < venta.fecha_reserva:
        raise ValidationError('La fecha de desistimiento no puede ser anterior a la reserva.')

    compromisos = list(CompromisoUnidad.objects.select_for_update().filter(venta=venta))
    activos = [c for c in compromisos if c.estado == CompromisoUnidad.EstadoCompromiso.ACTIVO]
    if not activos or len(activos) != len(compromisos):
        raise ValidationError('La venta debe tener una reserva confirmada con todos sus compromisos activos.')
    if len(activos) != VentaDetalle.objects.filter(venta=venta).count():
        raise ValidationError('Los compromisos no coinciden con los detalles de la venta.')

    ahora = timezone.now()
    for compromiso in activos:
        compromiso.estado = CompromisoUnidad.EstadoCompromiso.LIBERADO
        compromiso.fecha_liberacion = ahora
        compromiso.motivo_liberacion = CompromisoUnidad.MotivoLiberacion.DESISTIMIENTO
        compromiso.liberado_por = usuario
        compromiso.full_clean()
        compromiso.save(update_fields=['estado', 'fecha_liberacion', 'motivo_liberacion', 'liberado_por'])

    venta.estado_venta = VentaCabecera.EstadoVenta.DESISTIDA
    venta.fecha_desistimiento = fecha_desistimiento
    venta.full_clean()
    venta.save(update_fields=['estado_venta', 'fecha_desistimiento', 'fecha_actualizacion'])
    HistorialEstadoVenta.objects.create(
        venta=venta, estado_anterior=VentaCabecera.EstadoVenta.RESERVA,
        estado_nuevo=VentaCabecera.EstadoVenta.DESISTIDA,
        motivo=motivo, realizado_por=usuario,
    )
    return venta


@transaction.atomic
def registrar_promesa(venta_id, usuario, fecha_firma):
    """Formaliza una reserva confirmada e instancia su plantilla operacional."""
    from datetime import date
    from gestion_operaciones.models import (
        TipoProceso, PlantillaProceso, HitoPlantilla, ProcesoVenta,
        VentaHito, ValorHito, CampoHitoPlantilla, HistorialHito,
    )

    if not usuario or not usuario.is_authenticated or not usuario.is_active:
        raise ValidationError('Se requiere un usuario autenticado y activo.')
    if not isinstance(fecha_firma, date) or isinstance(fecha_firma, __import__('datetime').datetime):
        raise ValidationError('Indique una fecha de firma válida.')
    if fecha_firma > timezone.localdate():
        raise ValidationError('La fecha de firma no puede ser futura.')

    venta = VentaCabecera.objects.select_for_update().get(pk=venta_id)
    if venta.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
        raise ValidationError('Solo se pueden formalizar ventas en Reserva.')
    if venta.fecha_reserva and fecha_firma < venta.fecha_reserva:
        raise ValidationError('La firma no puede ser anterior a la fecha de reserva.')
    detalles = list(VentaDetalle.objects.filter(venta=venta))
    compromisos = list(CompromisoUnidad.objects.filter(venta=venta))
    if not detalles or len(detalles) != len(compromisos) or any(c.estado != CompromisoUnidad.EstadoCompromiso.ACTIVO for c in compromisos):
        raise ValidationError('La reserva debe estar confirmada con todos sus compromisos activos.')
    if {d.pk for d in detalles} != {c.detalle_id for c in compromisos}:
        raise ValidationError('Los compromisos no corresponden a los detalles de la venta.')
    if ProcesoVenta.objects.filter(venta=venta, tipo_proceso__codigo=TipoProceso.CodigoProceso.PROMESA).exists():
        raise ValidationError('La venta ya tiene un proceso de Promesa.')

    tipo = TipoProceso.objects.filter(codigo=TipoProceso.CodigoProceso.PROMESA, activo=True).first()
    if not tipo:
        raise ValidationError('Configure un Tipo de proceso PROMESA activo antes de formalizar.')
    plantilla = PlantillaProceso.objects.filter(tipo_proceso=tipo, tipo_venta=venta.tipo_venta, activa=True).first()
    if not plantilla:
        raise ValidationError('Configure una plantilla activa de Promesa para este tipo de venta.')
    hitos = list(HitoPlantilla.objects.filter(plantilla=plantilla, activo=True).order_by('orden'))
    if not hitos:
        raise ValidationError('La plantilla de Promesa debe contener al menos un hito activo.')

    proceso = ProcesoVenta(venta=venta, tipo_proceso=tipo, plantilla=plantilla,
                           estado=ProcesoVenta.EstadoProceso.EN_PROCESO,
                           fecha_inicio_real=fecha_firma, creado_por=usuario)
    proceso.full_clean()
    proceso.save()
    for hito_plantilla in hitos:
        hito = VentaHito(
            proceso=proceso, hito_plantilla=hito_plantilla,
            codigo=hito_plantilla.codigo, nombre=hito_plantilla.nombre,
            descripcion=hito_plantilla.descripcion, orden=hito_plantilla.orden,
            obligatorio=hito_plantilla.obligatorio,
            permite_documentos=hito_plantilla.permite_documentos,
            requiere_documento=hito_plantilla.requiere_documento,
            requiere_fecha_programada=hito_plantilla.requiere_fecha_programada,
            requiere_fecha_real=hito_plantilla.requiere_fecha_real, creado_por=usuario,
        )
        hito.full_clean()
        hito.save()
        for campo in CampoHitoPlantilla.objects.filter(hito_plantilla=hito_plantilla, activo=True).order_by('orden'):
            valor = ValorHito(venta_hito=hito, campo_plantilla=campo,
                              codigo=campo.codigo, nombre=campo.nombre,
                              tipo_dato=campo.tipo_dato, orden=campo.orden,
                              obligatorio=campo.obligatorio, valor=campo.valor_predeterminado)
            valor.full_clean()
            valor.save()
        HistorialHito.objects.create(venta_hito=hito, tipo_cambio=HistorialHito.TipoCambio.CREACION,
                                    valor_nuevo={'estado': hito.estado}, realizado_por=usuario,
                                    motivo='Hito creado al formalizar la promesa.')

    venta.estado_venta = VentaCabecera.EstadoVenta.PROMESA
    venta.fecha_promesa_firmada = fecha_firma
    venta.full_clean()
    venta.save(update_fields=['estado_venta', 'fecha_promesa_firmada', 'fecha_actualizacion'])
    HistorialEstadoVenta.objects.create(venta=venta, estado_anterior=VentaCabecera.EstadoVenta.RESERVA,
        estado_nuevo=VentaCabecera.EstadoVenta.PROMESA,
        motivo='Promesa firmada. Proceso operacional creado.', realizado_por=usuario)
    return proceso
