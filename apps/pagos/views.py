from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.pedidos.models import DevolucionItem, Pedido
from apps.usuarios.decorators import role_required

from .models import PagoPedido, PagoPreventista


CENTAVO = Decimal("0.01")


def _preventistas():
    return User.objects.filter(perfil__rol="preventista").select_related("perfil").order_by(
        "first_name", "last_name", "username"
    )


def _obtener_rango(raw_desde, raw_hasta):
    fecha_desde = parse_date(raw_desde) if raw_desde else None
    fecha_hasta = parse_date(raw_hasta) if raw_hasta else None
    if not raw_desde and not raw_hasta:
        return None, None, ""
    if not fecha_desde or not fecha_hasta:
        return fecha_desde, fecha_hasta, "Selecciona una fecha de inicio y una fecha de fin válidas."
    if fecha_desde > fecha_hasta:
        return fecha_desde, fecha_hasta, "La fecha de inicio no puede ser posterior a la fecha de fin."
    return fecha_desde, fecha_hasta, ""


def _periodo_ya_pagado(preventista_id, fecha_desde, fecha_hasta):
    return PagoPreventista.objects.filter(
        preventista_id=preventista_id,
        fecha_desde__lte=fecha_hasta,
        fecha_hasta__gte=fecha_desde,
    ).exists()


def _ventas_netas(pedidos):
    pedido_ids = [pedido.pk for pedido in pedidos]
    devuelto_por_pedido = defaultdict(lambda: Decimal("0.00"))

    if pedido_ids:
        devoluciones = DevolucionItem.objects.filter(
            detalle_pedido__pedido_id__in=pedido_ids,
            detalle_pedido__isnull=False,
        ).select_related("detalle_pedido", "devolucion")
        for item in devoluciones:
            monto_devuelto = (item.detalle_pedido.precio_unitario or Decimal("0.00")) * Decimal(
                int(item.cantidad_devuelta or 0)
            )
            devuelto_por_pedido[item.detalle_pedido.pedido_id] += monto_devuelto

    ventas = []
    for pedido in pedidos:
        venta_neta = (pedido.total or Decimal("0.00")) - devuelto_por_pedido[pedido.pk]
        pedido.venta_neta = venta_neta.quantize(CENTAVO, rounding=ROUND_HALF_UP)
        ventas.append(pedido)
    return ventas


def _url_consulta(preventista_id, fecha_desde, fecha_hasta):
    url = reverse("nuevo_pago")
    parametros = {}
    if preventista_id:
        parametros["preventista"] = preventista_id
    if fecha_desde:
        parametros["fecha_desde"] = fecha_desde.isoformat()
    if fecha_hasta:
        parametros["fecha_hasta"] = fecha_hasta.isoformat()
    return url + (f"?{urlencode(parametros)}" if parametros else "")


def _url_historial(preventista_id=None, fecha_pago=None):
    parametros = {}
    if preventista_id:
        parametros["preventista"] = preventista_id
    if fecha_pago:
        parametros["fecha_desde"] = fecha_pago.isoformat()
        parametros["fecha_hasta"] = fecha_pago.isoformat()
    url = reverse("admin_pagos")
    return url + (f"?{urlencode(parametros)}" if parametros else "")


@role_required("administrador")
def nuevo_pago(request):
    if request.method == "POST":
        preventista_id = (request.POST.get("preventista") or "").strip()
        raw_desde = (request.POST.get("fecha_desde") or "").strip()
        raw_hasta = (request.POST.get("fecha_hasta") or "").strip()
        fecha_pago_raw = (request.POST.get("fecha_pago") or "").strip()
        porcentaje_raw = (request.POST.get("porcentaje") or "").strip()
        comentario = (request.POST.get("comentario") or "").strip()
        fecha_desde, fecha_hasta, error = _obtener_rango(raw_desde, raw_hasta)
        if len(comentario) > 2000 and not error:
            error = "El comentario no puede superar los 2000 caracteres."

        if not preventista_id.isdigit():
            error = "Selecciona un preventista válido."
        elif not fecha_desde or not fecha_hasta or error:
            error = error or "Indica el período que deseas pagar."

        preventista = _preventistas().filter(pk=preventista_id).first() if preventista_id.isdigit() else None
        if not preventista and not error:
            error = "El preventista seleccionado ya no está disponible."

        fecha_pago = parse_date(fecha_pago_raw) if fecha_pago_raw else None
        if not fecha_pago and not error:
            error = "Indica una fecha de pago válida."

        try:
            porcentaje = Decimal(porcentaje_raw)
            if not porcentaje.is_finite() or porcentaje <= 0 or porcentaje > 100:
                raise InvalidOperation
            porcentaje = porcentaje.quantize(CENTAVO, rounding=ROUND_HALF_UP)
            if porcentaje <= 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            porcentaje = Decimal("0.00")
            if not error:
                error = "El porcentaje debe ser mayor que 0 y no puede superar el 100%."

        if error:
            messages.error(request, error)
            return redirect(_url_consulta(preventista_id, fecha_desde, fecha_hasta))

        with transaction.atomic():
            preventista = User.objects.select_for_update().filter(
                pk=preventista.pk,
                perfil__rol="preventista",
            ).first()
            if not preventista:
                messages.error(request, "El preventista seleccionado ya no está disponible.")
                return redirect(_url_consulta(preventista_id, fecha_desde, fecha_hasta))

            if _periodo_ya_pagado(preventista.pk, fecha_desde, fecha_hasta):
                messages.error(
                    request,
                    "Este período se cruza con otro ya pagado para el preventista seleccionado.",
                )
                return redirect(_url_consulta(preventista_id, fecha_desde, fecha_hasta))

            pedidos = list(
                Pedido.objects.filter(
                    preventista=preventista,
                    estado=Pedido.ESTADO_VENDIDO,
                    fecha_vendido__date__gte=fecha_desde,
                    fecha_vendido__date__lte=fecha_hasta,
                    detalle_pago_preventista__isnull=True,
                )
                .select_related("cliente")
                .order_by("fecha_vendido", "id")
            )
            pedidos = _ventas_netas(pedidos)
            total_ventas = sum((pedido.venta_neta for pedido in pedidos), Decimal("0.00"))
            total_ventas = total_ventas.quantize(CENTAVO, rounding=ROUND_HALF_UP)

            if not pedidos:
                messages.error(request, "No hay preventas entregadas y pendientes de pago en ese período.")
                return redirect(_url_consulta(preventista_id, fecha_desde, fecha_hasta))
            if total_ventas <= 0:
                messages.error(request, "El total neto de las preventas debe ser mayor que cero.")
                return redirect(_url_consulta(preventista_id, fecha_desde, fecha_hasta))

            monto_pagado = (total_ventas * porcentaje / Decimal("100")).quantize(
                CENTAVO, rounding=ROUND_HALF_UP
            )
            pago = PagoPreventista.objects.create(
                preventista=preventista,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                total_ventas=total_ventas,
                porcentaje=porcentaje,
                monto_pagado=monto_pagado,
                fecha_pago=fecha_pago,
                comentario=comentario,
                registrado_por=request.user,
            )
            PagoPedido.objects.bulk_create(
                [
                    PagoPedido(pago=pago, pedido=pedido, venta_neta=pedido.venta_neta)
                    for pedido in pedidos
                ]
            )

        messages.success(
            request,
            f"Pago registrado: Bs {monto_pagado:.2f} para {preventista.get_full_name() or preventista.username}.",
        )
        return redirect(_url_historial(preventista.pk, fecha_pago))

    preventistas = _preventistas()
    preventista_id = (request.GET.get("preventista") or "").strip()
    preventista = preventistas.filter(pk=preventista_id).first() if preventista_id.isdigit() else None
    fecha_desde, fecha_hasta, error_fechas = _obtener_rango(
        (request.GET.get("fecha_desde") or "").strip(),
        (request.GET.get("fecha_hasta") or "").strip(),
    )
    hay_rango = bool(fecha_desde and fecha_hasta and not error_fechas)
    periodo_pagado = bool(
        preventista and hay_rango and _periodo_ya_pagado(preventista.pk, fecha_desde, fecha_hasta)
    )

    pedidos = []
    total_ventas = Decimal("0.00")
    if preventista and hay_rango and not periodo_pagado:
        pedidos = list(
            Pedido.objects.filter(
                preventista=preventista,
                estado=Pedido.ESTADO_VENDIDO,
                fecha_vendido__date__gte=fecha_desde,
                fecha_vendido__date__lte=fecha_hasta,
                detalle_pago_preventista__isnull=True,
            )
            .select_related("cliente")
            .order_by("-fecha_vendido", "-id")
        )
        pedidos = _ventas_netas(pedidos)
        total_ventas = sum((pedido.venta_neta for pedido in pedidos), Decimal("0.00"))
        total_ventas = total_ventas.quantize(CENTAVO, rounding=ROUND_HALF_UP)

    rangos_pagados = []
    if preventista:
        rangos_pagados = list(
            PagoPreventista.objects.filter(preventista=preventista).values(
                "fecha_desde", "fecha_hasta"
            )
        )
    rangos_json = [
        {
            "desde": rango["fecha_desde"].isoformat(),
            "hasta": rango["fecha_hasta"].isoformat(),
            "desde_display": rango["fecha_desde"].strftime("%d/%m/%Y"),
            "hasta_display": rango["fecha_hasta"].strftime("%d/%m/%Y"),
        }
        for rango in rangos_pagados
    ]

    context = {
        "preventistas": preventistas,
        "preventista": preventista,
        "preventista_id": preventista_id,
        "fecha_desde": request.GET.get("fecha_desde", ""),
        "fecha_hasta": request.GET.get("fecha_hasta", ""),
        "fecha_desde_display": fecha_desde.strftime("%d/%m/%Y") if fecha_desde else "",
        "fecha_hasta_display": fecha_hasta.strftime("%d/%m/%Y") if fecha_hasta else "",
        "fecha_pago_hoy": timezone.localdate().isoformat(),
        "error_fechas": error_fechas,
        "periodo_pagado": periodo_pagado,
        "pedidos": pedidos,
        "total_ventas": total_ventas,
        "rangos_pagados_json": rangos_json,
        "puede_registrar": bool(pedidos and total_ventas > 0),
    }
    return render(request, "pagos/nuevo_pago.html", context)


@role_required("administrador")
def admin_pagos(request):
    preventistas = _preventistas()
    preventista_id = (request.GET.get("preventista") or "").strip()
    preventista = (
        preventistas.filter(pk=preventista_id).first()
        if preventista_id.isdigit()
        else None
    )
    raw_desde = (request.GET.get("fecha_desde") or "").strip()
    raw_hasta = (request.GET.get("fecha_hasta") or "").strip()
    fecha_desde = parse_date(raw_desde) if raw_desde else None
    fecha_hasta = parse_date(raw_hasta) if raw_hasta else None
    error_fechas = ""
    if (raw_desde and not fecha_desde) or (raw_hasta and not fecha_hasta):
        error_fechas = "Indica fechas válidas para filtrar el historial."
    elif fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        error_fechas = "La fecha inicial no puede ser posterior a la fecha final."

    q = (request.GET.get("q") or "").strip()
    pagos = PagoPreventista.objects.select_related(
        "preventista",
        "registrado_por",
    )
    if preventista:
        pagos = pagos.filter(preventista=preventista)
    if fecha_desde:
        pagos = pagos.filter(fecha_pago__gte=fecha_desde)
    if fecha_hasta:
        pagos = pagos.filter(fecha_pago__lte=fecha_hasta)
    if q:
        pagos = pagos.filter(
            Q(comentario__icontains=q)
            | Q(preventista__username__icontains=q)
            | Q(preventista__first_name__icontains=q)
            | Q(preventista__last_name__icontains=q)
        )

    resumen = pagos.aggregate(total=Sum("monto_pagado"))
    paginator = Paginator(pagos, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "preventistas": preventistas,
        "preventista": preventista,
        "preventista_id": preventista_id,
        "fecha_desde": raw_desde,
        "fecha_hasta": raw_hasta,
        "q": q,
        "error_fechas": error_fechas,
        "page_obj": page_obj,
        "total_pagado": resumen["total"] or Decimal("0.00"),
        "cantidad_pagos": paginator.count,
    }
    return render(request, "pagos/pagos.html", context)
