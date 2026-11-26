from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from gestion.models import Funcion, Reserva
from boletin.models import Suscripcion


@transaction.atomic
def guardar_reserva(usuario, funcion_id, cantidad, reserva_id=None):
    reserva = Reserva.objects.select_for_update().get(pk=reserva_id) if reserva_id else None
    if reserva and reserva.cancelada:
        raise ValidationError({'detail': 'Una reserva cancelada no puede modificarse.'})
    ids = sorted({funcion_id, reserva.funcion_id} if reserva else {funcion_id})
    funciones = {f.pk: f for f in Funcion.objects.select_for_update().filter(pk__in=ids).order_by('pk')}
    funcion = funciones.get(funcion_id)
    if not funcion:
        raise ValidationError({'funcion': 'La función ya no está disponible.'})
    if funcion.fecha <= timezone.now():
        raise ValidationError({'funcion': 'La función ya comenzó.'})
    if reserva and funciones[reserva.funcion_id].fecha <= timezone.now():
        raise ValidationError({'funcion': 'No se puede modificar una reserva de una función que ya comenzó.'})
    if cantidad < 1:
        raise ValidationError({'cantidad': 'La cantidad debe ser al menos 1.'})
    otras = Reserva.objects.filter(funcion=funcion, cancelada=False)
    if reserva:
        otras = otras.exclude(pk=reserva.pk)
    ocupados = otras.aggregate(n=Sum('cantidad'))['n'] or 0
    if cantidad > funcion.cupos - ocupados:
        raise ValidationError({'cantidad': f'Solo quedan {max(0, funcion.cupos - ocupados)} cupos.'})
    if not reserva:
        reserva = Reserva(usuario=usuario, precio_unitario=funcion.precio)
    elif reserva.funcion_id != funcion.pk:
        reserva.precio_unitario = funcion.precio
    reserva.funcion = funcion
    reserva.cantidad = cantidad
    reserva.save()
    return reserva


@transaction.atomic
def cancelar_reserva(reserva_id):
    reserva = Reserva.objects.select_for_update().get(pk=reserva_id)
    Funcion.objects.select_for_update().get(pk=reserva.funcion_id)
    reserva.cancelada = True
    reserva.save(update_fields=['cancelada'])


@transaction.atomic
def guardar_suscripcion(usuario, datos, instancia=None):
    User.objects.select_for_update().get(pk=usuario.pk)
    categorias = datos.pop('categorias', None)
    if instancia:
        instancia = Suscripcion.objects.select_for_update().get(pk=instancia.pk)
    canal = datos.get('canal', instancia.canal if instancia else None)
    if not canal or not canal.activo:
        raise ValidationError({'canal': 'El canal no está disponible.'})
    existentes = Suscripcion.objects.filter(usuario=usuario, canal=canal)
    if instancia:
        existentes = existentes.exclude(pk=instancia.pk)
    if existentes.exists():
        raise ValidationError({'canal': 'Ya existe una suscripción a este canal. Puedes reactivarla.'})
    if not instancia:
        instancia = Suscripcion(usuario=usuario)
    for nombre, valor in datos.items():
        setattr(instancia, nombre, valor)
    instancia.save()
    if categorias is not None:
        instancia.categorias.set(categorias)
    return instancia
