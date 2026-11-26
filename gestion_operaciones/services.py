"""Transiciones auditadas de hitos operacionales. Compatible con SQLite."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import VentaHito, ValorHito, HistorialHito


def _usuario_valido(usuario):
    if not usuario or not usuario.is_authenticated or not usuario.is_active:
        raise ValidationError("Se requiere un usuario autenticado y activo.")


@transaction.atomic
def completar_hito(hito_id, usuario, fecha_real=None):
    _usuario_valido(usuario)
    hito = VentaHito.objects.select_for_update().select_related('proceso').get(pk=hito_id)
    if hito.estado in (VentaHito.EstadoHito.COMPLETADO, VentaHito.EstadoHito.CANCELADO):
        raise ValidationError("Este hito no puede completarse desde su estado actual.")
    if hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'):
        raise ValidationError("El proceso no está habilitado para completar hitos.")
    if hito.requiere_documento:
        # No completar sin verificar versiones/documentos vigentes en gestión documental.
        raise ValidationError("Este hito requiere documento: falta integrar la validación documental.")
    valores = ValorHito.objects.filter(venta_hito=hito, obligatorio=True)
    for valor in valores:
        if valor.tipo_dato == 'DOCUMENTO':
            raise ValidationError(f"El campo documental '{valor.nombre}' requiere validación documental.")
        if valor.valor is None or valor.valor == '' or valor.valor == [] or valor.valor == {}:
            raise ValidationError(f"Complete el campo obligatorio: {valor.nombre}.")
        valor.full_clean()
    anterior = hito.estado
    if fecha_real is not None:
        hito.fecha_real = fecha_real
    if hito.fecha_inicio is None:
        hito.fecha_inicio = timezone.now()
    hito.fecha_finalizacion = timezone.now()
    hito.estado = VentaHito.EstadoHito.COMPLETADO
    hito.full_clean()
    hito.save(update_fields=['estado','fecha_real','fecha_inicio','fecha_finalizacion','fecha_actualizacion'])
    HistorialHito.objects.create(venta_hito=hito, tipo_cambio=HistorialHito.TipoCambio.ESTADO,
        campo_modificado='estado', valor_anterior=anterior, valor_nuevo=hito.estado,
        motivo='Hito completado.', realizado_por=usuario)
    return hito


@transaction.atomic
def reabrir_hito(hito_id, usuario, motivo):
    _usuario_valido(usuario)
    motivo = (motivo or '').strip()
    if not motivo:
        raise ValidationError("El motivo de reapertura es obligatorio.")
    hito = VentaHito.objects.select_for_update().select_related('proceso').get(pk=hito_id)
    if hito.estado != VentaHito.EstadoHito.COMPLETADO:
        raise ValidationError("Solo se pueden reabrir hitos completados.")
    if hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'):
        raise ValidationError("El proceso no permite reabrir hitos en su estado actual.")
    anterior = hito.estado
    # Se conserva fecha_real; fecha_finalizacion histórica queda en auditoría y se limpia para el nuevo ciclo.
    finalizacion_anterior = hito.fecha_finalizacion
    hito.estado = VentaHito.EstadoHito.EN_PROCESO
    hito.fecha_finalizacion = None
    hito.full_clean()
    hito.save(update_fields=['estado','fecha_finalizacion','fecha_actualizacion'])
    HistorialHito.objects.create(venta_hito=hito, tipo_cambio=HistorialHito.TipoCambio.ESTADO,
        campo_modificado='estado', valor_anterior={'estado': anterior, 'fecha_finalizacion': finalizacion_anterior.isoformat() if finalizacion_anterior else None},
        valor_nuevo={'estado': hito.estado, 'fecha_finalizacion': None}, motivo=motivo, realizado_por=usuario)
    return hito


@transaction.atomic
def guardar_valores_hito(hito_id, usuario, cambios):
    """Guarda campos dinámicos y su historial en una sola transacción."""
    _usuario_valido(usuario)
    hito = VentaHito.objects.select_for_update().select_related('proceso').get(pk=hito_id)
    if hito.estado in (VentaHito.EstadoHito.COMPLETADO, VentaHito.EstadoHito.CANCELADO):
        raise ValidationError('Reabra el hito antes de modificar sus campos.')
    if hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'):
        raise ValidationError('El proceso no permite modificar hitos.')
    valores = {v.pk: v for v in ValorHito.objects.select_for_update().filter(venta_hito=hito)}
    if set(cambios) - set(valores):
        raise ValidationError('Se recibieron campos que no pertenecen al hito.')
    modificados = 0
    for pk, nuevo in cambios.items():
        valor = valores[pk]
        anterior = valor.valor
        if anterior == nuevo:
            continue
        valor.valor = nuevo
        valor.actualizado_por = usuario
        valor.full_clean()
        valor.save(update_fields=['valor', 'actualizado_por', 'fecha_actualizacion'])
        HistorialHito.objects.create(
            venta_hito=hito, valor_hito=valor,
            tipo_cambio=HistorialHito.TipoCambio.VALOR_CAMPO,
            campo_modificado=valor.codigo, valor_anterior=anterior, valor_nuevo=nuevo,
            motivo='Actualización de campo operacional.', realizado_por=usuario,
        )
        modificados += 1
    return modificados


@transaction.atomic
def sincronizar_campos_hito(hito_id, usuario):
    """Incorpora campos activos nuevos de la plantilla sin alterar los existentes."""
    from .models import CampoHitoPlantilla

    _usuario_valido(usuario)
    hito = VentaHito.objects.select_for_update().select_related('proceso').get(pk=hito_id)
    if hito.estado in (VentaHito.EstadoHito.COMPLETADO, VentaHito.EstadoHito.CANCELADO):
        raise ValidationError('Reabra el hito antes de sincronizar sus campos.')
    if hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'):
        raise ValidationError('El proceso no permite modificar hitos.')
    if not hito.hito_plantilla_id or hito.extraordinario:
        raise ValidationError('Este hito no tiene una plantilla de origen.')

    actuales = list(ValorHito.objects.select_for_update().filter(venta_hito=hito))
    codigos = {v.codigo for v in actuales}
    ordenes = {v.orden for v in actuales}
    nuevos = list(CampoHitoPlantilla.objects.filter(
        hito_plantilla_id=hito.hito_plantilla_id, activo=True
    ).order_by('orden', 'pk'))
    # Comprobar conflictos antes de insertar para evitar sincronizaciones parciales.
    pendientes = [c for c in nuevos if c.codigo not in codigos]
    for campo in pendientes:
        if campo.orden in ordenes:
            raise ValidationError(
                f'No se puede agregar {campo.nombre}: el orden {campo.orden} ya está ocupado. '
                'Revise el orden de los campos en la plantilla y en el hito.'
            )
    for campo in pendientes:
        valor = ValorHito(
            venta_hito=hito, campo_plantilla=campo, codigo=campo.codigo,
            nombre=campo.nombre, tipo_dato=campo.tipo_dato, orden=campo.orden,
            obligatorio=campo.obligatorio, valor=campo.valor_predeterminado,
        )
        valor.full_clean()
        valor.save()
        HistorialHito.objects.create(
            venta_hito=hito, valor_hito=valor,
            tipo_cambio=HistorialHito.TipoCambio.CREACION,
            campo_modificado=campo.codigo, valor_anterior=None,
            valor_nuevo={'campo': campo.codigo, 'valor': valor.valor},
            motivo='Campo incorporado desde plantilla.', realizado_por=usuario,
        )
    return len(pendientes)


@transaction.atomic
def actualizar_seguimiento_hito(hito_id, usuario, *, fecha_programada, responsable, observaciones, motivo):
    """Actualiza planificación con auditoría por atributo, sin cambiar el estado."""
    _usuario_valido(usuario)
    motivo = (motivo or '').strip()
    if not motivo:
        raise ValidationError('Indique el motivo de la actualización.')
    hito = VentaHito.objects.select_for_update().select_related('proceso').get(pk=hito_id)
    if hito.estado in (VentaHito.EstadoHito.COMPLETADO, VentaHito.EstadoHito.CANCELADO):
        raise ValidationError('Reabra el hito antes de modificar su seguimiento.')
    if hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'):
        raise ValidationError('El proceso no permite modificar el seguimiento.')
    if responsable is not None and (not responsable.is_active or not responsable.is_staff):
        raise ValidationError('Seleccione un responsable activo con acceso al administrador.')
    observaciones = (observaciones or '').strip()
    cambios = []
    for campo, nuevo, tipo in (
        ('fecha_programada', fecha_programada, HistorialHito.TipoCambio.FECHA),
        ('responsable_id', responsable.pk if responsable else None, HistorialHito.TipoCambio.RESPONSABLE),
        ('observaciones', observaciones, HistorialHito.TipoCambio.OBSERVACION),
    ):
        anterior = getattr(hito, campo)
        if anterior != nuevo:
            cambios.append((campo, anterior.isoformat() if hasattr(anterior, 'isoformat') else anterior,
                            nuevo.isoformat() if hasattr(nuevo, 'isoformat') else nuevo, tipo))
            setattr(hito, campo, nuevo)
    if not cambios:
        return 0
    hito.full_clean()
    hito.save(update_fields=['fecha_programada', 'responsable', 'observaciones', 'fecha_actualizacion'])
    for campo, anterior, nuevo, tipo in cambios:
        HistorialHito.objects.create(
            venta_hito=hito, tipo_cambio=tipo, campo_modificado=campo,
            valor_anterior=anterior, valor_nuevo=nuevo, motivo=motivo, realizado_por=usuario,
        )
    return len(cambios)
