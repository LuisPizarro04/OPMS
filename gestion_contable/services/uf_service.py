"""Consulta y sincronización de UF diaria del Banco Central de Chile."""
from datetime import datetime
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from gestion_contable.models import ValorUF

BCCH_URL = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
UF_SERIES_ID = "F073.UFF.PRE.Z.D"


def obtener_uf_banco_central(fecha_inicio, fecha_fin=None):
    fecha_fin = fecha_fin or fecha_inicio
    token = getattr(settings, "BCCH_API_TOKEN", "")
    if not token:
        raise ValueError("Falta configurar BCCH_API_TOKEN.")
    params = {"token": token, "function": "GetSeries", "timeseries": UF_SERIES_ID,
              "firstdate": fecha_inicio.strftime("%Y-%m-%d"), "lastdate": fecha_fin.strftime("%Y-%m-%d")}
    response = requests.get(BCCH_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    if str(data.get("Codigo")) != "0":
        raise ValueError(f"Error Banco Central: {data.get('Descripcion', 'respuesta no válida')}")
    return data


def sincronizar_uf(fecha_inicio, fecha_fin=None):
    data = obtener_uf_banco_central(fecha_inicio, fecha_fin)
    observaciones = (data.get("Series") or {}).get("Obs") or []
    resultados = []
    for observacion in observaciones:
        if observacion.get("statusCode") != "OK":
            continue
        try:
            fecha = datetime.strptime(observacion["indexDateString"], "%d-%m-%Y").date()
            valor = Decimal(str(observacion["value"]))
            if not valor.is_finite() or valor <= 0:
                raise ValueError("Valor UF no positivo o no finito")
            valor = valor.quantize(Decimal("0.01"))
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise ValueError(f"Observación UF inválida: {observacion!r}") from exc
        with transaction.atomic():
            registro = ValorUF.objects.select_for_update().filter(fecha=fecha).first()
            if registro is None:
                registro = ValorUF(fecha=fecha, valor_clp=valor, origen=ValorUF.OrigenValor.BANCO_CENTRAL)
                registro.full_clean()
                registro.save()
                creado, actualizado = True, False
            elif registro.valor_clp == valor:
                creado, actualizado = False, False
            else:
                if registro.pagos.exists():
                    raise ValidationError(f"No se puede modificar UF del {fecha}: existen pagos asociados.")
                registro.valor_clp = valor
                registro.origen = ValorUF.OrigenValor.BANCO_CENTRAL
                registro.full_clean()
                registro.save(update_fields=["valor_clp", "origen", "fecha_actualizacion"])
                creado, actualizado = False, True
        resultados.append({"fecha": fecha, "valor": valor, "creado": creado, "actualizado": actualizado})
    return resultados
