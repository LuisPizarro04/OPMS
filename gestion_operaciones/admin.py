"""Administración SARAMS 2.0. Campos seleccionados mediante metadatos del modelo."""
from django.contrib import admin, messages
from django import forms
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.shortcuts import render
from django.urls import path, reverse
from django.utils.html import format_html
from .services import completar_hito, reabrir_hito, guardar_valores_hito, sincronizar_campos_hito, actualizar_seguimiento_hito
from django.db import models as django_models
from datetime import date, datetime
from decimal import Decimal
from OPMS.admin_ui import SARAMSVisualMixin
from unfold.admin import ModelAdmin
from .models import TipoProceso, PlantillaProceso, HitoPlantilla, CampoHitoPlantilla, OpcionCampoHito, ProcesoVenta, VentaHito, ValorHito, HistorialHito, CompromisoPago


class SARAMSModelAdmin(SARAMSVisualMixin, ModelAdmin):
    list_per_page = 30
    save_on_top = True

    def get_list_display(self, request):
        campos = [f.name for f in self.model._meta.fields if not isinstance(f, django_models.FileField)]
        preferidos = [f.name for f in self.model._meta.fields if f.primary_key]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.DateField, django_models.DateTimeField)) and f.name not in preferidos]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, django_models.ForeignKey) and f.name not in preferidos]
        return tuple(preferidos[:6]) or ("__str__",)

    def get_search_fields(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.TextField)) and not f.choices)[:4]

    def get_list_filter(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, django_models.BooleanField) or (isinstance(f, django_models.CharField) and f.choices))[:4]

    def get_readonly_fields(self, request, obj=None):
        return tuple(f.name for f in self.model._meta.fields if not f.editable)


@admin.register(TipoProceso)
class TipoProcesoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_tipo_proceso', 'codigo', 'nombre', 'activo', 'orden')
    ui_list_filter = ('activo',)
    ui_search_fields = ('codigo', 'nombre')
    ui_groups = (('Identificación', ('codigo', 'nombre', 'descripcion')), ('Configuración', ('activo', 'orden')))
    pass


@admin.register(PlantillaProceso)
class PlantillaProcesoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_plantilla', 'nombre', 'tipo_proceso', 'tipo_venta', 'version', 'activa')
    ui_list_filter = ('tipo_proceso', 'tipo_venta', 'activa')
    ui_search_fields = ('nombre', 'tipo_proceso__nombre')
    ui_groups = (('Identificación', ('nombre', 'tipo_proceso', 'tipo_venta', 'descripcion')), ('Versión y vigencia', ('version', 'activa')))
    pass


@admin.register(HitoPlantilla)
class HitoPlantillaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_hito_plantilla', 'codigo', 'nombre', 'plantilla', 'orden', 'obligatorio', 'activo')
    ui_list_filter = ('plantilla', 'obligatorio', 'activo')
    ui_search_fields = ('codigo', 'nombre', 'plantilla__nombre')
    ui_groups = (('Plantilla y definición', ('plantilla', 'codigo', 'nombre', 'descripcion', 'orden')), ('Reglas de ejecución', ('obligatorio', 'activo', 'permite_documentos', 'requiere_documento', 'requiere_fecha_programada', 'requiere_fecha_real')))
    pass


@admin.register(CampoHitoPlantilla)
class CampoHitoPlantillaAdmin(SARAMSModelAdmin):
    @admin.display(description="Plantilla asociada", ordering="hito_plantilla__plantilla__nombre")
    def plantilla_asociada(self, obj):
        return obj.hito_plantilla.plantilla

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('hito_plantilla__plantilla')

    ui_list_display = ('id_campo_plantilla', 'codigo', 'nombre', 'hito_plantilla', 'plantilla_asociada', 'tipo_dato', 'obligatorio', 'activo')
    ui_list_filter = ('hito_plantilla', 'hito_plantilla__plantilla', 'tipo_dato', 'activo')
    ui_search_fields = ('codigo', 'nombre', 'hito_plantilla__nombre', 'hito_plantilla__plantilla__nombre')
    ui_groups = (('Hito y definición del campo', ('hito_plantilla', 'codigo', 'nombre', 'descripcion', 'tipo_dato')), ('Configuración del campo', ('orden', 'obligatorio', 'activo', 'valor_predeterminado', 'texto_ayuda')))
    pass


@admin.register(OpcionCampoHito)
class OpcionCampoHitoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_opcion', 'codigo', 'etiqueta', 'campo', 'orden', 'activo')
    ui_list_filter = ('campo', 'activo')
    ui_search_fields = ('codigo', 'etiqueta', 'campo__nombre', 'campo__hito_plantilla__nombre')
    ui_groups = (('Campo de origen', ('campo', 'codigo', 'etiqueta')), ('Configuración', ('orden', 'activo')))
    pass


@admin.register(ProcesoVenta)
class ProcesoVentaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_proceso_venta', 'venta', 'tipo_proceso', 'plantilla', 'estado', 'responsable')
    ui_list_filter = ('tipo_proceso', 'estado', 'responsable')
    ui_search_fields = ('venta__id_venta', 'plantilla__nombre')
    ui_groups = (('Venta y proceso', ('venta', 'tipo_proceso', 'plantilla', 'estado')), ('Planificación', ('fecha_inicio_programada', 'fecha_inicio_real', 'fecha_termino_programada', 'fecha_termino_real')), ('Seguimiento', ('responsable', 'observaciones')))
    pass


class TransicionHitoForm(forms.Form):
    fecha_real = forms.DateField(label="Fecha real", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    motivo = forms.CharField(label="Motivo de reapertura", required=False, widget=forms.Textarea(attrs={"rows": 3}))


class SeguimientoHitoForm(forms.Form):
    fecha_programada = forms.DateField(label='Fecha programada', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    responsable = forms.ModelChoiceField(label='Responsable', queryset=get_user_model().objects.filter(is_active=True, is_staff=True).order_by('username'), required=False)
    observaciones = forms.CharField(label='Observaciones', required=False, widget=forms.Textarea(attrs={'rows': 4}))
    motivo = forms.CharField(label='Motivo del cambio', required=True, widget=forms.Textarea(attrs={'rows': 2}))


@admin.register(VentaHito)
class VentaHitoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_venta_hito', 'nombre', 'proceso', 'estado', 'fecha_programada', 'responsable', 'situacion_plazo', 'accion_operacional')
    ui_list_filter = ('proceso__tipo_proceso', 'estado', 'responsable')
    ui_search_fields = ('codigo', 'nombre', 'proceso__venta__id_venta')
    ui_groups = (('Hito y proceso', ('proceso', 'hito_plantilla', 'codigo', 'nombre', 'descripcion', 'orden', 'estado')), ('Programación y seguimiento', ('fecha_programada', 'fecha_real', 'fecha_inicio', 'fecha_finalizacion', 'responsable', 'observaciones')), ('Reglas del hito', ('obligatorio', 'extraordinario', 'permite_documentos', 'requiere_documento', 'requiere_fecha_programada', 'requiere_fecha_real')), ('Acciones', ('accion_operacional',)))
    # Acciones visibles sin depender de los bloques HTML de Unfold.
    def get_readonly_fields(self, request, obj=None):
        campos = list(super().get_readonly_fields(request, obj))
        if obj is not None:
            # Los cambios de estado y seguimiento deben pasar por servicios auditados.
            campos.extend((
                "accion_operacional", "estado", "fecha_programada",
                "fecha_real", "fecha_inicio", "fecha_finalizacion",
                "responsable", "observaciones",
            ))
        return tuple(dict.fromkeys(campos))

    @admin.display(description="Acción operacional")
    def accion_operacional(self, obj):
        if not obj or obj.estado == "CANCELADO":
            return "No disponible"
        if obj.estado == "COMPLETADO":
            url = reverse("admin:gestion_operaciones_ventahito_reabrir", args=[obj.pk])
            texto = "Reabrir hito"
        else:
            url = reverse("admin:gestion_operaciones_ventahito_completar", args=[obj.pk])
            texto = "Completar hito"
        editar = reverse("admin:gestion_operaciones_ventahito_valores", args=[obj.pk])
        seguimiento = reverse("admin:gestion_operaciones_ventahito_seguimiento", args=[obj.pk])
        return format_html('<a class="button" href="{}">{}</a> &nbsp; <a href="{}">Campos dinámicos</a> &nbsp; <a href="{}">Seguimiento</a>', url, texto, editar, seguimiento)

    @admin.display(description='Plazo')
    def situacion_plazo(self, obj):
        if obj.estado == VentaHito.EstadoHito.COMPLETADO:
            return 'Completado'
        if obj.estado == VentaHito.EstadoHito.CANCELADO:
            return 'Cancelado'
        if not obj.fecha_programada:
            return 'Sin programación'
        dias = (obj.fecha_programada - timezone.localdate()).days
        if dias < 0:
            return f'Vencido ({-dias} día(s))'
        if dias == 0:
            return 'Vence hoy'
        if dias <= 7:
            return f'Próximo ({dias} día(s))'
        return 'Programado'

    def panel_operacional_view(self, request):
        from datetime import timedelta
        from django.core.exceptions import PermissionDenied
        from gestion_propiedad.models import Condominio, Etapa

        if not self.has_view_permission(request):
            raise PermissionDenied

        hoy = timezone.localdate()
        activos = (ProcesoVenta.EstadoProceso.PENDIENTE, ProcesoVenta.EstadoProceso.EN_PROCESO)
        abiertos = (VentaHito.EstadoHito.PENDIENTE, VentaHito.EstadoHito.EN_PROCESO,
                    VentaHito.EstadoHito.OBSERVADO)
        base = VentaHito.objects.filter(proceso__estado__in=activos)
        estado = request.GET.get('estado', '')
        responsable = request.GET.get('responsable', '')
        plazo = request.GET.get('plazo', '')
        condominio = request.GET.get('condominio', '')
        etapa = request.GET.get('etapa', '')
        tipo_proceso = request.GET.get('tipo_proceso', '')
        venta = request.GET.get('venta', '').strip()

        # Solo el detalle DEPARTAMENTO determina el proyecto de la venta.
        # Exists evita multiplicar hitos cuando la venta incluye unidades adicionales.
        from django.db.models import Exists, OuterRef
        from gestion_ventas.models import VentaDetalle
        detalle_depto = VentaDetalle.objects.filter(
            venta_id=OuterRef('proceso__venta_id'),
            tipo_unidad=VentaDetalle.TipoUnidad.DEPARTAMENTO,
            departamento__isnull=False,
        )
        if condominio.isdecimal() and Condominio.objects.filter(pk=int(condominio)).exists():
            detalle_depto = detalle_depto.filter(departamento__torre__etapa__id_condominio_id=int(condominio))
        else:
            condominio = ''
        if etapa.isdecimal() and Etapa.objects.filter(pk=int(etapa)).exists():
            detalle_depto = detalle_depto.filter(departamento__torre__etapa_id=int(etapa))
        else:
            etapa = ''
        if condominio or etapa:
            base = base.filter(Exists(detalle_depto))

        if tipo_proceso.isdecimal() and TipoProceso.objects.filter(pk=int(tipo_proceso)).exists():
            base = base.filter(proceso__tipo_proceso_id=int(tipo_proceso))
        else:
            tipo_proceso = ''
        if venta:
            if venta.lstrip('#').isdigit():
                venta = venta.lstrip('#')
                base = base.filter(proceso__venta_id=int(venta))
            else:
                venta = ''

        if estado in {codigo for codigo, _ in VentaHito.EstadoHito.choices}:
            base = base.filter(estado=estado)
        else:
            estado = ''
        if responsable == 'sin_asignar':
            base = base.filter(responsable__isnull=True)
        elif responsable.isdecimal():
            base = base.filter(responsable_id=int(responsable))
        else:
            responsable = ''
        if plazo == 'vencidos':
            base = base.filter(estado__in=abiertos, fecha_programada__lt=hoy)
        elif plazo == 'hoy':
            base = base.filter(estado__in=abiertos, fecha_programada=hoy)
        elif plazo == 'proximos':
            base = base.filter(estado__in=abiertos, fecha_programada__gt=hoy,
                               fecha_programada__lte=hoy + timedelta(days=7))
        elif plazo == 'sin_fecha':
            base = base.filter(estado__in=abiertos, fecha_programada__isnull=True)
        elif plazo == 'completados':
            base = base.filter(estado=VentaHito.EstadoHito.COMPLETADO)
        else:
            plazo = ''

        indicadores = {
            'procesos_activos': base.values('proceso_id').distinct().count(),
            'hitos_pendientes': base.filter(estado__in=abiertos).count(),
            'hitos_vencidos': base.filter(estado__in=abiertos, fecha_programada__lt=hoy).count(),
            'proximos_7_dias': base.filter(estado__in=abiertos, fecha_programada__gte=hoy,
                                          fecha_programada__lte=hoy + timedelta(days=7)).count(),
            'sin_programar': base.filter(estado__in=abiertos, fecha_programada__isnull=True).count(),
            'completados': base.filter(estado=VentaHito.EstadoHito.COMPLETADO).count(),
        }
        queryset = base.select_related('proceso', 'proceso__tipo_proceso', 'responsable').order_by(
            'fecha_programada', 'proceso__venta_id', 'orden', 'pk'
        )
        pagina = Paginator(queryset, 25).get_page(request.GET.get('page'))
        usuarios = get_user_model().objects.filter(is_active=True, is_staff=True).order_by('username')
        etapas = Etapa.objects.select_related('id_condominio').order_by('id_condominio__nombre_condominio', 'nombre_etapa')
        if condominio:
            etapas = etapas.filter(id_condominio_id=int(condominio))
        filtros = request.GET.copy()
        filtros.pop('page', None)
        context = dict(self.admin_site.each_context(request),
                       title='Panel de gestión operacional', opts=self.model._meta,
                       indicadores=indicadores, pagina=pagina, estado=estado,
                       responsable=responsable, plazo=plazo, condominio=condominio,
                       etapa=etapa, tipo_proceso=tipo_proceso, venta=venta,
                       condominios=Condominio.objects.order_by('nombre_condominio'),
                       etapas=etapas, tipos_proceso=TipoProceso.objects.order_by('orden', 'nombre'),
                       estados=VentaHito.EstadoHito.choices, usuarios=usuarios,
                       hoy=hoy, filtros_query=filtros.urlencode())
        return render(request, 'admin/gestion_operaciones/panel_operacional.html', context)

    def ficha_venta_view(self, request, venta_id):
        from django.core.exceptions import PermissionDenied
        from django.shortcuts import get_object_or_404
        from gestion_ventas.models import VentaCabecera
        from gestion_propiedad.models import Departamento
        from gestion_ventas.models import VentaDetalle

        if not self.has_view_permission(request):
            raise PermissionDenied
        venta = get_object_or_404(VentaCabecera, pk=venta_id)
        procesos = list(ProcesoVenta.objects.filter(venta=venta)
                        .select_related('tipo_proceso', 'responsable')
                        .order_by('tipo_proceso__orden', 'pk'))
        hitos = list(VentaHito.objects.filter(proceso__venta=venta)
                     .select_related('proceso', 'proceso__tipo_proceso', 'responsable')
                     .order_by('proceso__tipo_proceso__orden', 'proceso_id', 'orden', 'pk'))
        abiertos = {'PENDIENTE', 'EN_PROCESO', 'OBSERVADO'}
        hoy = timezone.localdate()
        total = len(hitos)
        completados = sum(h.estado == 'COMPLETADO' for h in hitos)
        vencidos = sum(h.estado in abiertos and h.fecha_programada is not None
                       and h.fecha_programada < hoy for h in hitos)
        for proceso in procesos:
            proceso.hitos_ficha = [h for h in hitos if h.proceso_id == proceso.pk]
        # El departamento principal identifica el inmueble; no se multiplican filas
        # por bodegas o estacionamientos de la misma venta.
        detalle = (VentaDetalle.objects.filter(venta=venta,
                    tipo_unidad=VentaDetalle.TipoUnidad.DEPARTAMENTO,
                    departamento__isnull=False).select_related('departamento').first())
        context = dict(self.admin_site.each_context(request),
                       title=f'Ficha operacional · Venta #{venta.pk}',
                       opts=self.model._meta, venta=venta, procesos=procesos,
                       total_hitos=total, completados=completados, vencidos=vencidos,
                       porcentaje=round(completados * 100 / total) if total else 0,
                       hoy=hoy,
                       detalle_principal=detalle,
                       puede_editar=self.has_change_permission(request))
        return render(request, 'admin/gestion_operaciones/ficha_venta.html', context)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('ficha-venta/<int:venta_id>/', self.admin_site.admin_view(self.ficha_venta_view),
                 name='gestion_operaciones_ficha_venta'),
            path('panel-operacional/', self.admin_site.admin_view(self.panel_operacional_view),
                 name='gestion_operaciones_panel_operacional'),

            path('<path:object_id>/seguimiento/', self.admin_site.admin_view(self.seguimiento_view), name='gestion_operaciones_ventahito_seguimiento'),
            path("<path:object_id>/valores/", self.admin_site.admin_view(self.valores_view), name="gestion_operaciones_ventahito_valores"),
            path("<path:object_id>/completar/", self.admin_site.admin_view(self.transicion_view), {"accion": "completar"}, name="gestion_operaciones_ventahito_completar"),
            path("<path:object_id>/reabrir/", self.admin_site.admin_view(self.transicion_view), {"accion": "reabrir"}, name="gestion_operaciones_ventahito_reabrir"),
        ]
        return custom + urls

    def seguimiento_view(self, request, object_id):
        from django.core.exceptions import PermissionDenied
        from django.http import Http404
        hito = self.get_object(request, object_id)
        if hito is None:
            raise Http404('Hito inexistente')
        if not self.has_change_permission(request, hito):
            raise PermissionDenied
        form = SeguimientoHitoForm(request.POST or None, initial={
            'fecha_programada': hito.fecha_programada,
            'responsable': hito.responsable_id,
            'observaciones': hito.observaciones,
        })
        if request.method == 'POST' and form.is_valid():
            try:
                cantidad = actualizar_seguimiento_hito(
                    hito.pk, request.user,
                    fecha_programada=form.cleaned_data['fecha_programada'],
                    responsable=form.cleaned_data['responsable'],
                    observaciones=form.cleaned_data['observaciones'],
                    motivo=form.cleaned_data['motivo'],
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                self.message_user(request, f'Seguimiento actualizado: {cantidad} cambio(s) auditado(s).', level=messages.SUCCESS)
                return HttpResponseRedirect(reverse('admin:gestion_operaciones_ventahito_change', args=[hito.pk]))
        context = dict(self.admin_site.each_context(request), opts=self.model._meta, original=hito,
                       title='Seguimiento operacional', hito=hito, form=form,
                       bloqueado=hito.estado in ('COMPLETADO', 'CANCELADO') or hito.proceso.estado in ('CANCELADO', 'SUSPENDIDO', 'COMPLETADO'))
        return render(request, 'admin/gestion_operaciones/seguimiento_hito.html', context)

    def valores_view(self, request, object_id):
        from django.core.exceptions import PermissionDenied
        from django.http import Http404
        hito = self.get_object(request, object_id)
        if hito is None:
            raise Http404('Hito inexistente')
        if not self.has_change_permission(request, hito):
            raise PermissionDenied
        if request.method == 'POST' and 'sincronizar_campos' in request.POST:
            try:
                cantidad = sincronizar_campos_hito(hito.pk, request.user)
            except ValidationError as exc:
                self.message_user(request, '; '.join(exc.messages), level=messages.ERROR)
            else:
                self.message_user(request, f'Sincronización realizada: {cantidad} campo(s) nuevo(s).', level=messages.SUCCESS)
            return HttpResponseRedirect(reverse('admin:gestion_operaciones_ventahito_valores', args=[hito.pk]))
        valores = list(ValorHito.objects.filter(venta_hito=hito).order_by('orden'))
        campos = {}
        for valor in valores:
            if valor.tipo_dato == CampoHitoPlantilla.TipoDato.DOCUMENTO:
                continue  # Los archivos se gestionarán mediante gestión documental.
            inicial = valor.valor
            if valor.tipo_dato == 'ENTERO':
                campo = forms.IntegerField(required=False)
            elif valor.tipo_dato == 'DECIMAL':
                campo = forms.DecimalField(required=False)
            elif valor.tipo_dato == 'FECHA':
                campo = forms.DateField(required=False, widget=forms.DateInput(attrs={'type':'date'}))
            elif valor.tipo_dato == 'FECHA_HORA':
                campo = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={'type':'datetime-local'}, format='%Y-%m-%dT%H:%M'), input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S'])
            elif valor.tipo_dato == 'BOOLEANO':
                campo = forms.TypedChoiceField(required=False, choices=[('', 'Sin responder'), ('true', 'Sí'), ('false', 'No')], coerce=lambda x: {'true': True, 'false': False}.get(x, None))
                inicial = '' if inicial is None else ('true' if inicial else 'false')
            elif valor.tipo_dato == 'SELECCION':
                opciones = OpcionCampoHito.objects.filter(campo_id=valor.campo_plantilla_id, activo=True).order_by('orden') if valor.campo_plantilla_id else []
                choices = [('', 'Sin seleccionar')] + [(o.codigo, o.etiqueta) for o in opciones]
                # Permite conservar una opción histórica que ya no está activa.
                if inicial and inicial not in dict(choices):
                    choices.append((inicial, f'{inicial} (opción histórica)'))
                campo = forms.ChoiceField(required=False, choices=choices)
            elif valor.tipo_dato == 'TEXTO_LARGO':
                campo = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows':3}))
            else:
                campo = forms.CharField(required=False)
            campo.label = valor.nombre + (' (obligatorio al completar)' if valor.obligatorio else '')
            campos[f'campo_{valor.pk}'] = campo
            campo.initial = inicial
        Formulario = type('FormularioValoresHito', (forms.Form,), campos)
        form = Formulario(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            cambios = {}
            for valor in valores:
                clave = f'campo_{valor.pk}'
                if clave not in form.cleaned_data:
                    continue
                dato = form.cleaned_data[clave]
                if dato == '':
                    dato = None
                if isinstance(dato, (date, datetime)):
                    dato = dato.isoformat()
                elif isinstance(dato, Decimal):
                    dato = str(dato)
                cambios[valor.pk] = dato
            try:
                modificados = guardar_valores_hito(hito.pk, request.user, cambios)
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                self.message_user(request, f'{modificados} campo(s) actualizado(s) y auditado(s).', level=messages.SUCCESS)
                return HttpResponseRedirect(reverse('admin:gestion_operaciones_ventahito_change', args=[hito.pk]))
        context = dict(self.admin_site.each_context(request), opts=self.model._meta, original=hito,
                       title='Campos dinámicos del hito', hito=hito, form=form,
                       bloqueado=hito.estado in ('COMPLETADO', 'CANCELADO'),
                       documentales=[v for v in valores if v.tipo_dato == 'DOCUMENTO'])
        return render(request, 'admin/gestion_operaciones/valores_hito.html', context)

    def transicion_view(self, request, object_id, accion):
        hito = self.get_object(request, object_id)
        if hito is None:
            from django.http import Http404
            raise Http404("Hito inexistente")
        if not self.has_change_permission(request, hito):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        form = TransicionHitoForm(request.POST or None, initial={"fecha_real": hito.fecha_real})
        if request.method == "POST" and form.is_valid():
            try:
                if accion == "completar":
                    completar_hito(hito.pk, request.user, fecha_real=form.cleaned_data['fecha_real'])
                else:
                    reabrir_hito(hito.pk, request.user, form.cleaned_data['motivo'])
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                self.message_user(request, "Hito actualizado y auditado correctamente.", level=messages.SUCCESS)
                return HttpResponseRedirect(reverse("admin:gestion_operaciones_ventahito_change", args=[hito.pk]))
        context = dict(self.admin_site.each_context(request), opts=self.model._meta, original=hito,
                       title=("Completar hito" if accion == "completar" else "Reabrir hito"),
                       accion=accion, hito=hito, form=form)
        return render(request, "admin/gestion_operaciones/transicion_hito.html", context)



@admin.register(ValorHito)
class ValorHitoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_valor_hito', 'venta_hito', 'campo_plantilla', 'codigo', 'nombre', 'valor')
    ui_list_filter = ('venta_hito',)
    ui_search_fields = ('codigo', 'nombre', 'venta_hito__nombre', 'venta_hito__proceso__venta__id_venta')
    ui_groups = (('Hito y campo', ('venta_hito', 'campo_plantilla', 'codigo', 'nombre', 'tipo_dato')), ('Valor', ('valor', 'obligatorio', 'extraordinario', 'orden')))
    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistorialHito)
class HistorialHitoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_historial', 'venta_hito', 'tipo_cambio', 'campo_modificado', 'realizado_por', 'fecha_cambio')
    ui_list_filter = ('tipo_cambio',)
    ui_search_fields = ('venta_hito__nombre', 'venta_hito__proceso__venta__id_venta', 'campo_modificado')
    ui_groups = (('Hito y cambio', ('venta_hito', 'valor_hito', 'tipo_cambio', 'campo_modificado')), ('Valores y motivo', ('valor_anterior', 'valor_nuevo', 'motivo')), ('Auditoría', ('realizado_por', 'fecha_cambio')))
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CompromisoPago)
class CompromisoPagoAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_compromiso_pago', 'venta', 'venta_hito', 'concepto', 'monto_uf', 'fecha_vencimiento', 'estado')
    ui_list_filter = ('estado', 'tipo_compromiso')
    ui_search_fields = ('venta__id_venta', 'concepto')
    ui_groups = (('Venta y origen', ('venta', 'venta_hito', 'tipo_compromiso', 'concepto', 'numero_cuota')), ('Monto y fechas', ('monto_uf', 'fecha_vencimiento', 'fecha_compromiso')), ('Estado y observaciones', ('estado', 'observaciones', 'motivo_anulacion', 'fecha_anulacion')))
    pass

