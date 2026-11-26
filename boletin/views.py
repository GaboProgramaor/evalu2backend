from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from .forms import PreferenciasForm
from .models import Canal, Suscripcion


@login_required
def mi_suscripcion(request):
    canal = Canal.objects.filter(activo=True).first()
    suscripcion = Suscripcion.objects.filter(usuario=request.user, canal=canal).first() if canal else None
    form = PreferenciasForm(request.POST if request.method == 'POST' else None,
                            initial={'categorias': suscripcion.categorias.all() if suscripcion else []})
    if request.method == 'POST' and canal and form.is_valid():
        accion = request.POST.get('accion')
        if accion not in ['guardar', 'cancelar']:
            messages.error(request, 'Acción no válida.')
        else:
            with transaction.atomic():
                # Serializa solicitudes simultáneas de la misma cuenta.
                User.objects.select_for_update().get(pk=request.user.pk)
                if accion == 'cancelar':
                    Suscripcion.objects.filter(usuario=request.user, canal=canal).update(activa=False)
                    messages.success(request, 'Suscripción cancelada. Puedes reactivarla cuando quieras.')
                else:
                    suscripcion, _ = Suscripcion.objects.update_or_create(
                        usuario=request.user, canal=canal, defaults={'activa': True})
                    suscripcion.categorias.set(form.cleaned_data['categorias'])
                    messages.success(request, 'Tu suscripción al canal de noticias está activa.')
            return redirect('boletin:mi_suscripcion')
    return render(request, 'boletin/suscripcion.html', {'canal': canal, 'suscripcion': suscripcion, 'form': form})


@login_required
@permission_required('boletin.view_suscripcion', raise_exception=True)
def suscriptores(request):
    if not (request.user.has_perm('boletin.change_canal') or request.user.is_superuser):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    qs = Suscripcion.objects.select_related('usuario', 'canal').prefetch_related('categorias')
    from django.core.paginator import Paginator
    return render(request, 'boletin/suscriptores.html', {'page_obj': Paginator(qs, 20).get_page(request.GET.get('page'))})


@login_required
def mis_noticias(request):
    suscripcion = Suscripcion.objects.filter(usuario=request.user, activa=True, canal__activo=True).first()
    if not suscripcion:
        messages.info(request, 'Activa tu suscripción para consultar tus temas favoritos.')
        return redirect('boletin:mi_suscripcion')
    from noticias.models import Noticia
    from django.db.models import Q
    noticias = Noticia.objects.select_related('categoria').all()
    categorias = list(suscripcion.categorias.values_list('pk', flat=True))
    if categorias:
        noticias = noticias.filter(categoria_id__in=categorias)
    query = request.GET.get('q', '').strip()
    if query:
        noticias = noticias.filter(Q(titulo__icontains=query) | Q(resumen__icontains=query))
    return render(request, 'noticias/inicio.html', {'noticias': noticias, 'query': query, 'titulo_portada': 'Mis noticias'})
