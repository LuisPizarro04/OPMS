"""Admin de Ventas: borrador editable y confirmación explícita de reserva."""
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django import forms
from django.db import models as django_models
from django.db.models import Prefetch
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils import timezone
from OPMS.admin_ui import SARAMSVisualMixin
from unfold.admin import ModelAdmin, TabularInline

from .models import VentaCabecera, Reserva, Promesa, VentaDetalle, CompromisoUnidad, HistorialEstadoVenta, HistorialModificacionVenta
from .services import confirmar_reserva, registrar_desistimiento, registrar_promesa


class SARAMSModelAdmin(SARAMSVisualMixin, ModelAdmin):
    list_per_page = 30
    save_on_top = True

    def get_list_display(self, request):
        preferidos = [f.name for f in self.model._meta.fields if f.primary_key]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.DateField, django_models.DateTimeField)) and f.name not in preferidos]
        preferidos += [f.name for f in self.model._meta.fields if isinstance(f, django_models.ForeignKey) and f.name not in preferidos]
        return tuple(preferidos[:6]) or ('__str__',)

    def get_search_fields(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, (django_models.CharField, django_models.TextField)) and not f.choices)[:4]

    def get_list_filter(self, request):
        return tuple(f.name for f in self.model._meta.fields if isinstance(f, django_models.BooleanField) or (isinstance(f, django_models.CharField) and f.choices))[:4]

    def get_readonly_fields(self, request, obj=None):
        return tuple(f.name for f in self.model._meta.fields if not f.editable)


class VentaDetalleInline(TabularInline):
    model = VentaDetalle
    extra = 0
    show_change_link = True
    fields = ('tipo_unidad', 'departamento', 'bodega', 'estacionamiento', 'precio_lista_uf', 'descuento_uf', 'precio_pactado_uf')
    verbose_name = 'Unidad de la venta'
    verbose_name_plural = 'Unidades y valores de la venta'

    def _confirmada(self, obj):
        return bool(obj and CompromisoUnidad.objects.filter(venta=obj).exists())

    def has_add_permission(self, request, obj=None):
        return not self._confirmada(obj) and super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return not self._confirmada(obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._confirmada(obj) and super().has_delete_permission(request, obj)


class DesistimientoForm(forms.Form):
    fecha_desistimiento = forms.DateField(label='Fecha de desistimiento', initial=timezone.localdate, widget=forms.DateInput(attrs={'type': 'date'}))
    motivo = forms.CharField(label='Motivo del desistimiento', min_length=5, widget=forms.Textarea(attrs={'rows': 4}))


class PromesaForm(forms.Form):
    fecha_firma = forms.DateField(label='Fecha real de firma de promesa', initial=timezone.localdate, widget=forms.DateInput(attrs={'type': 'date'}))


class VentaCabeceraForm(forms.ModelForm):
    class Meta:
        model = VentaCabecera
        fields = '__all__'

    def clean_estado_venta(self):
        estado = self.cleaned_data['estado_venta']
        if self.instance.pk:
            anterior = VentaCabecera.objects.get(pk=self.instance.pk)
            if estado != anterior.estado_venta:
                raise forms.ValidationError('Los cambios de estado deben realizarse mediante las acciones del sistema.')
        return estado


@admin.register(VentaCabecera)
class VentaCabeceraAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_venta', 'cliente', 'tipo_venta', 'estado_venta', 'fecha_reserva', 'fecha_promesa_firmada')

    def has_module_permission(self, request):
        # Conservar URLs existentes, pero no mostrar la vista técnica duplicada.
        return False
    ui_list_filter = ('tipo_venta', 'estado_venta')
    ui_search_fields = ('id_venta',)
    ui_groups = (
        ('Identificación comercial', ('cliente', 'tipo_venta', 'estado_venta', 'ejecutivo', 'motivo_compra', 'atributos_valorados')),
        ('Condiciones y financiamiento', ('descuento_campagna_uf', 'bono_pie_uf', 'aplicacion_bono', 'credito_hipotecario_uf', 'recursos_propios_uf', 'subsidio_uf', 'saldo_contado_uf', 'gastos_operacionales_clp')),
        ('Fechas comerciales', ('fecha_reserva', 'fecha_promesa_programada', 'fecha_promesa_firmada', 'fecha_desistimiento')),
        ('Acciones comerciales', ('accion_confirmar_reserva', 'accion_registrar_promesa', 'accion_registrar_desistimiento')),
    )
    form = VentaCabeceraForm
    inlines = [VentaDetalleInline]

    def get_urls(self):
        urls = super().get_urls()
        # Pantalla informativa: no registra cotizaciones todavía.
        custom = [
            path('cotizaciones/', self.admin_site.admin_view(self.cotizaciones_view), name='gestion_ventas_cotizaciones'),
            path('<path:object_id>/confirmar-reserva/', self.admin_site.admin_view(self.confirmar_reserva_view), name='gestion_ventas_ventacabecera_confirmar_reserva'),
            path('<path:object_id>/registrar-desistimiento/', self.admin_site.admin_view(self.registrar_desistimiento_view), name='gestion_ventas_ventacabecera_registrar_desistimiento'),
            path('<path:object_id>/registrar-promesa/', self.admin_site.admin_view(self.registrar_promesa_view), name='gestion_ventas_ventacabecera_registrar_promesa'),
        ]
        return custom + urls

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj:
            fields.extend(['accion_confirmar_reserva', 'accion_registrar_desistimiento', 'accion_registrar_promesa'])
            if CompromisoUnidad.objects.filter(venta=obj).exists():
                fields.append('estado_venta')
            if obj.estado_venta == VentaCabecera.EstadoVenta.DESISTIDA:
                fields.append('fecha_desistimiento')
        return tuple(fields)

    @admin.display(description='Confirmación de reserva')
    def accion_confirmar_reserva(self, obj):
        if CompromisoUnidad.objects.filter(venta=obj).exists():
            return 'Reserva confirmada: las unidades están comprometidas.'
        if obj.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
            return 'Solo disponible para ventas en Reserva.'
        url = reverse('admin:gestion_ventas_ventacabecera_confirmar_reserva', args=[obj.pk])
        return format_html('<a class="button" href="{}">Confirmar reserva</a> (guarde primero los detalles)', url)

    @admin.display(description='Desistimiento de reserva')
    def accion_registrar_desistimiento(self, obj):
        if obj.estado_venta == VentaCabecera.EstadoVenta.DESISTIDA:
            return 'Venta desistida: compromisos liberados.'
        if obj.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
            return 'Disponible solo para reservas confirmadas.'
        if not CompromisoUnidad.objects.filter(venta=obj, estado=CompromisoUnidad.EstadoCompromiso.ACTIVO).exists():
            return 'Debe confirmar la reserva antes de desistir.'
        url = reverse('admin:gestion_ventas_ventacabecera_registrar_desistimiento', args=[obj.pk])
        return format_html('<a class="button" href="{}">Registrar desistimiento</a>', url)

    @admin.display(description='Formalización de promesa')
    def accion_registrar_promesa(self, obj):
        if obj.estado_venta == VentaCabecera.EstadoVenta.PROMESA:
            return 'Promesa formalizada: proceso operacional iniciado.'
        if obj.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
            return 'Disponible solo para reservas confirmadas.'
        if not CompromisoUnidad.objects.filter(venta=obj, estado=CompromisoUnidad.EstadoCompromiso.ACTIVO).exists():
            return 'Confirme primero la reserva.'
        url = reverse('admin:gestion_ventas_ventacabecera_registrar_promesa', args=[obj.pk])
        return format_html('<a class="button" href="{}">Registrar firma de promesa</a>', url)

    def cotizaciones_view(self, request):
        if not self.has_view_permission(request):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return TemplateResponse(request, 'admin/gestion_ventas/cotizaciones_pendientes.html', {
            **self.admin_site.each_context(request),
            'title': 'Cotizaciones', 'opts': self.model._meta,
        })

    def registrar_promesa_view(self, request, object_id):
        venta = self.get_object(request, object_id)
        if venta is None:
            from django.http import Http404
            raise Http404('Venta no encontrada')
        if not self.has_change_permission(request, venta):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        change_url = reverse('admin:gestion_ventas_ventacabecera_change', args=[venta.pk])
        if venta.estado_venta != VentaCabecera.EstadoVenta.RESERVA:
            self.message_user(request, 'La venta no está en Reserva.', level=messages.ERROR)
            return HttpResponseRedirect(change_url)
        form = PromesaForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            try:
                proceso = registrar_promesa(venta.pk, request.user, form.cleaned_data['fecha_firma'])
            except ValidationError as exc:
                for error in exc.messages:
                    self.message_user(request, error, level=messages.ERROR)
            else:
                self.message_user(request, f'Promesa formalizada. Proceso operacional #{proceso.pk} creado.', level=messages.SUCCESS)
            return HttpResponseRedirect(change_url)
        context = {**self.admin_site.each_context(request), 'title': 'Registrar promesa',
                   'venta': venta, 'form': form, 'change_url': change_url, 'opts': self.model._meta}
        return TemplateResponse(request, 'admin/gestion_ventas/registrar_promesa.html', context)

    def registrar_desistimiento_view(self, request, object_id):
        venta = self.get_object(request, object_id)
        if venta is None:
            from django.http import Http404
            raise Http404('Venta no encontrada')
        if not self.has_change_permission(request, venta):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        change_url = reverse('admin:gestion_ventas_ventacabecera_change', args=[venta.pk])
        if venta.estado_venta != VentaCabecera.EstadoVenta.RESERVA or not CompromisoUnidad.objects.filter(venta=venta, estado=CompromisoUnidad.EstadoCompromiso.ACTIVO).exists():
            self.message_user(request, 'Solo se pueden desistir reservas confirmadas.', level=messages.ERROR)
            return HttpResponseRedirect(change_url)
        form = DesistimientoForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            try:
                registrar_desistimiento(venta.pk, request.user, form.cleaned_data['motivo'], form.cleaned_data['fecha_desistimiento'])
            except ValidationError as exc:
                for error in exc.messages:
                    self.message_user(request, error, level=messages.ERROR)
            else:
                self.message_user(request, 'Desistimiento registrado. Unidades liberadas.', level=messages.SUCCESS)
            return HttpResponseRedirect(change_url)
        context = {
            **self.admin_site.each_context(request),
            'title': 'Registrar desistimiento',
            'venta': venta,
            'form': form,
            'compromisos': CompromisoUnidad.objects.filter(venta=venta, estado=CompromisoUnidad.EstadoCompromiso.ACTIVO),
            'change_url': change_url,
            'opts': self.model._meta,
        }
        return TemplateResponse(request, 'admin/gestion_ventas/registrar_desistimiento.html', context)

    def confirmar_reserva_view(self, request, object_id):
        venta = self.get_object(request, object_id)
        if venta is None:
            from django.http import Http404
            raise Http404('Venta no encontrada')
        if not self.has_change_permission(request, venta):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        change_url = reverse('admin:gestion_ventas_ventacabecera_change', args=[venta.pk])
        if request.method == 'POST':
            try:
                confirmar_reserva(venta.pk, request.user)
            except ValidationError as exc:
                for error in exc.messages:
                    self.message_user(request, error, level=messages.ERROR)
            else:
                self.message_user(request, 'Reserva confirmada: unidades comprometidas.', level=messages.SUCCESS)
            return HttpResponseRedirect(change_url)
        context = {
            **self.admin_site.each_context(request),
            'title': 'Confirmar reserva',
            'venta': venta,
            'detalles': venta.detalles.all(),
            'change_url': change_url,
            'opts': self.model._meta,
        }
        return TemplateResponse(request, 'admin/gestion_ventas/confirmar_reserva.html', context)


class VistaComercialAdmin(VentaCabeceraAdmin):
    def get_urls(self):
        # No duplicar las URLs de acciones comerciales registradas en VentaCabecera.
        return super(VentaCabeceraAdmin, self).get_urls()

    """Las dos pantallas trabajan sobre la misma tabla y los mismos servicios."""
    list_select_related = ('cliente', 'ejecutivo')
    ui_list_display = ('id_venta', 'cliente', 'ubicacion_proyecto', 'unidad_principal',
                       'tipo_venta', 'situacion_comercial', 'fecha_relevante', 'ejecutivo')
    ui_search_fields = ('id_venta',)
    ui_list_filter = ('tipo_venta',)

    # Reutilizar permisos existentes de VentaCabecera: no exige nuevos permisos proxy.
    def _perm(self, request, action):
        return request.user.has_perm(f'gestion_ventas.{action}_ventacabecera')

    def has_module_permission(self, request):
        return self._perm(request, 'view') or self._perm(request, 'change')

    def has_view_permission(self, request, obj=None):
        return self._perm(request, 'view') or self._perm(request, 'change')

    def has_add_permission(self, request):
        return self._perm(request, 'add')

    def has_change_permission(self, request, obj=None):
        return self._perm(request, 'change')

    def has_delete_permission(self, request, obj=None):
        return self._perm(request, 'delete')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        detalle_principal = VentaDetalle.objects.filter(
            tipo_unidad=VentaDetalle.TipoUnidad.DEPARTAMENTO
        ).select_related('departamento__torre__etapa__id_condominio')
        return qs.select_related('cliente', 'ejecutivo').prefetch_related(
            Prefetch('detalles', queryset=detalle_principal, to_attr='_principal_listado'),
            Prefetch('compromisos', queryset=CompromisoUnidad.objects.only('id_compromiso', 'venta_id', 'estado'), to_attr='_compromisos_listado'),
        )

    def _departamento(self, obj):
        detalles = getattr(obj, '_principal_listado', None)
        if detalles is None:
            detalles = obj.detalles.filter(tipo_unidad=VentaDetalle.TipoUnidad.DEPARTAMENTO).select_related(
                'departamento__torre__etapa__id_condominio')[:1]
        return detalles[0].departamento if detalles else None

    @admin.display(description='Proyecto / etapa')
    def ubicacion_proyecto(self, obj):
        departamento = self._departamento(obj)
        if not departamento:
            return 'Sin departamento'
        etapa = departamento.torre.etapa
        return f'{etapa.id_condominio} / {etapa}'

    @admin.display(description='Unidad principal')
    def unidad_principal(self, obj):
        departamento = self._departamento(obj)
        if not departamento:
            return 'Sin departamento'
        return f'{departamento.torre} / Depto. {departamento.numero_departamento}'

    @admin.display(description='Situación comercial')
    def situacion_comercial(self, obj):
        if obj.estado_venta == VentaCabecera.EstadoVenta.RESERVA:
            compromisos = getattr(obj, '_compromisos_listado', None)
            confirmada = (bool(compromisos) if compromisos is not None
                          else CompromisoUnidad.objects.filter(venta=obj).exists())
            return 'Confirmada' if confirmada else 'Pendiente de confirmación'
        return obj.get_estado_venta_display()

    @admin.display(description='Fecha')
    def fecha_relevante(self, obj):
        if obj.estado_venta in (VentaCabecera.EstadoVenta.PROMESA, VentaCabecera.EstadoVenta.CONCRETADA):
            return obj.fecha_promesa_firmada or '—'
        return obj.fecha_reserva or '—'

    def get_list_display(self, request):
        return self.ui_list_display

    def get_list_filter(self, request):
        return self.ui_list_filter

    def get_search_fields(self, request):
        # Construye búsquedas seguras con los campos de texto reales de Cliente.
        campos_cliente = [f'cliente__{f.name}' for f in VentaCabecera._meta.get_field('cliente').related_model._meta.fields
                          if isinstance(f, (django_models.CharField, django_models.TextField))][:4]
        return ('=id_venta', *campos_cliente)


@admin.register(Reserva)
class ReservaAdmin(VistaComercialAdmin):
    ui_list_filter = ('tipo_venta', 'estado_venta')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(estado_venta__in=[
            VentaCabecera.EstadoVenta.RESERVA, VentaCabecera.EstadoVenta.DESISTIDA,
        ])

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is None and 'estado_venta' not in fields:
            fields.append('estado_venta')
        return tuple(fields)

    def get_changeform_initial_data(self, request):
        data = super().get_changeform_initial_data(request)
        data['estado_venta'] = VentaCabecera.EstadoVenta.RESERVA
        return data


@admin.register(Promesa)
class PromesaAdmin(VistaComercialAdmin):
    ui_list_filter = ('tipo_venta', 'estado_venta')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(estado_venta__in=[
            VentaCabecera.EstadoVenta.PROMESA, VentaCabecera.EstadoVenta.CONCRETADA,
        ])

    def has_add_permission(self, request):
        # Las promesas solo nacen desde una reserva confirmada.
        return False



@admin.register(VentaDetalle)
class VentaDetalleAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_detalle', 'venta', 'tipo_unidad', 'departamento', 'bodega', 'estacionamiento', 'precio_pactado_uf')
    ui_list_filter = ('tipo_unidad',)
    ui_search_fields = ('venta__id_venta', 'departamento__numero_departamento', 'bodega__numero_bodega', 'estacionamiento__numero_estacionamiento')
    ui_groups = (('Venta y unidad', ('venta', 'tipo_unidad', 'departamento', 'bodega', 'estacionamiento')), ('Valores', ('precio_lista_uf', 'descuento_uf', 'precio_pactado_uf')))
    def save_model(self, request, obj, form, change):
        if CompromisoUnidad.objects.filter(venta=obj.venta).exists():
            raise ValidationError('No se pueden modificar detalles de una reserva confirmada.')
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        if obj and CompromisoUnidad.objects.filter(venta=obj.venta).exists():
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and CompromisoUnidad.objects.filter(venta=obj.venta).exists():
            return False
        return super().has_delete_permission(request, obj)


@admin.register(CompromisoUnidad)
class CompromisoUnidadAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_compromiso', 'venta', 'departamento', 'bodega', 'estacionamiento', 'estado')
    ui_list_filter = ('estado',)
    ui_search_fields = ('venta__id_venta',)
    ui_groups = (('Venta y unidad comprometida', ('venta', 'detalle', 'departamento', 'bodega', 'estacionamiento')), ('Vigencia', ('estado', 'fecha_compromiso', 'fecha_liberacion', 'motivo_liberacion')))
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistorialEstadoVenta)
class HistorialEstadoVentaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_historial', 'venta', 'estado_anterior', 'estado_nuevo', 'fecha_cambio')
    ui_list_filter = ('estado_nuevo',)
    ui_search_fields = ('venta__id_venta',)
    ui_groups = (('Cambio de estado', ('venta', 'estado_anterior', 'estado_nuevo', 'motivo')), ('Auditoría', ('realizado_por', 'fecha_cambio')))
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistorialModificacionVenta)
class HistorialModificacionVentaAdmin(SARAMSModelAdmin):
    ui_list_display = ('id_modificacion', 'venta', 'tipo_modificacion', 'campo_modificado', 'fecha_modificacion')
    ui_list_filter = ('tipo_modificacion',)
    ui_search_fields = ('venta__id_venta', 'campo_modificado')
    ui_groups = (('Referencia', ('venta', 'detalle', 'tipo_modificacion')), ('Cambio registrado', ('campo_modificado', 'valor_anterior', 'valor_nuevo', 'motivo')), ('Auditoría', ('realizado_por', 'fecha_modificacion')))
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
