from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q, Sum, Value, F
from django.db.models.functions import Coalesce
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample, OpenApiResponse, PolymorphicProxySerializer
from rest_framework import viewsets, filters, serializers
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from noticias.models import Categoria, Noticia
from cine.models import Genero, Pelicula
from gestion.models import Funcion, Reserva
from boletin.models import Canal, Suscripcion
from .permissions import PermisosModelo, SoloAdministrador, TransaccionPropia, administrador, operador
from .serializers import (CategoriaSerializer, GeneroSerializer, NoticiaSerializer, PeliculaSerializer,
                          FuncionSerializer, ReservaSerializer, ReservaAdminSerializer, CanalSerializer,
                          SuscripcionSerializer, SuscripcionAdminSerializer, UsuarioSerializer)
from .services import guardar_reserva, cancelar_reserva, guardar_suscripcion


ERRORS = {400: OpenApiResponse(description='Datos inválidos: errores por campo en JSON.'),
          401: OpenApiResponse(description='Token ausente, inválido o vencido.'),
          403: OpenApiResponse(description='El perfil no tiene permiso para esta operación.'),
          404: OpenApiResponse(description='El recurso no existe o no está disponible para esta cuenta.'),
          409: OpenApiResponse(description='El registro tiene relaciones que impiden eliminarlo.')}


class MantenedorViewSet(viewsets.ModelViewSet):
    permission_classes = [PermisosModelo]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering_fields = ['id']
    ordering = ['id']


class CategoriaViewSet(MantenedorViewSet):
    """Categorías de noticias. Lectura para todos los perfiles; altas y cambios para operadores; bajas solo Administrador."""
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    search_fields = ['nombre', 'descripcion']


class NoticiaViewSet(MantenedorViewSet):
    """Noticias del canal. Admite JSON y multipart/form-data para subir portadas JPG, PNG o WebP (5 MB)."""
    queryset = Noticia.objects.select_related('categoria').all()
    serializer_class = NoticiaSerializer
    search_fields = ['titulo', 'resumen', 'categoria__nombre']
    ordering_fields = ['id', 'fecha', 'titulo']


class GeneroViewSet(MantenedorViewSet):
    """Géneros cinematográficos. DELETE respeta las películas relacionadas."""
    queryset = Genero.objects.all()
    serializer_class = GeneroSerializer
    search_fields = ['nombre']


class PeliculaViewSet(MantenedorViewSet):
    """Películas. Las funciones relacionadas impiden el borrado físico (409)."""
    queryset = Pelicula.objects.select_related('genero').all()
    serializer_class = PeliculaSerializer
    search_fields = ['titulo', 'director', 'genero__nombre']
    ordering_fields = ['id', 'titulo', 'anio']


@extend_schema_view(list=extend_schema(parameters=[OpenApiParameter('estado', str, enum=['proximas', 'finalizadas'])]))
class FuncionViewSet(MantenedorViewSet):
    """Funciones con precio en CLP y cupos disponibles. El cambio de precio no altera reservas anteriores."""
    queryset = Funcion.objects.all()
    serializer_class = FuncionSerializer
    search_fields = ['pelicula__titulo']
    ordering_fields = ['id', 'fecha', 'precio']
    ordering = ['fecha', 'id']

    def get_queryset(self):
        qs = Funcion.objects.select_related('pelicula').annotate(
            ocupados=Coalesce(Sum('reservas__cantidad', filter=Q(reservas__cancelada=False)), Value(0)),
        ).annotate(disponibles=F('cupos') - F('ocupados'))
        estado = self.request.query_params.get('estado')
        if estado == 'proximas':
            qs = qs.filter(fecha__gt=timezone.now())
        elif estado == 'finalizadas':
            qs = qs.filter(fecha__lte=timezone.now())
        return qs

    def perform_create(self, serializer):
        objeto = serializer.save()
        serializer.instance = self.get_queryset().get(pk=objeto.pk)

    @transaction.atomic
    def perform_update(self, serializer):
        actual = Funcion.objects.select_for_update().get(pk=serializer.instance.pk)
        ocupados = actual.reservas.filter(cancelada=False).aggregate(n=Sum('cantidad'))['n'] or 0
        if serializer.validated_data.get('cupos', actual.cupos) < ocupados:
            raise serializers.ValidationError({'cupos': 'No puede ser menor que las entradas ya reservadas.'})
        if ocupados and serializer.validated_data.get('pelicula', actual.pelicula).pk != actual.pelicula_id:
            raise serializers.ValidationError({'pelicula': 'No se puede cambiar la película de una función con reservas vigentes.'})
        objeto = serializer.save()
        serializer.instance = self.get_queryset().get(pk=objeto.pk)


class ReservaViewSet(viewsets.ModelViewSet):
    """Reservas: GET consulta, POST registra, PUT/PATCH modifica y DELETE cancela sin borrar el historial.

    Usuario normal: solo registros propios. Supervisor: operación sin datos personales.
    Administrador: incluye usuario y correo. El costo de la reserva propia es información operacional.
    """
    queryset = Reserva.objects.all()
    permission_classes = [TransaccionPropia]
    serializer_class = ReservaSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Reserva.objects.none()
        qs = Reserva.objects.select_related('funcion__pelicula', 'usuario').all()
        return qs if operador(self.request.user) else qs.filter(usuario=self.request.user)

    def get_serializer_class(self):
        return ReservaAdminSerializer if administrador(self.request.user) else ReservaSerializer

    def perform_create(self, serializer):
        datos = serializer.validated_data
        serializer.instance = guardar_reserva(self.request.user, datos['funcion'].pk, datos['cantidad'])

    def perform_update(self, serializer):
        r = serializer.instance
        serializer.instance = guardar_reserva(r.usuario, serializer.validated_data.get('funcion', r.funcion).pk,
                                              serializer.validated_data.get('cantidad', r.cantidad), r.pk)

    def perform_destroy(self, instance):
        cancelar_reserva(instance.pk)


class CanalViewSet(MantenedorViewSet):
    """Canal gratuito de noticias. Las suscripciones relacionadas protegen su historial."""
    queryset = Canal.objects.all()
    serializer_class = CanalSerializer
    search_fields = ['nombre', 'descripcion']

    def get_queryset(self):
        qs = super().get_queryset()
        return qs if operador(self.request.user) else qs.filter(activo=True)


class SuscripcionViewSet(viewsets.ModelViewSet):
    """Suscripción gratuita al canal de noticias y categorías de interés.

    POST inscribe la cuenta autenticada. PUT/PATCH modifica preferencias o reactiva.
    DELETE cancela (activa=false) y conserva el historial. No hay planes ni cobros.
    No se envían automáticamente correos al publicar una noticia.
    """
    queryset = Suscripcion.objects.all()
    serializer_class = SuscripcionSerializer
    permission_classes = [TransaccionPropia]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Suscripcion.objects.none()
        qs = Suscripcion.objects.select_related('usuario', 'canal').prefetch_related('categorias')
        return qs if operador(self.request.user) else qs.filter(usuario=self.request.user)

    def get_serializer_class(self):
        return SuscripcionAdminSerializer if administrador(self.request.user) else SuscripcionSerializer

    def perform_create(self, serializer):
        serializer.instance = guardar_suscripcion(self.request.user, dict(serializer.validated_data))

    def perform_update(self, serializer):
        serializer.instance = guardar_suscripcion(serializer.instance.usuario, dict(serializer.validated_data), serializer.instance)

    def perform_destroy(self, instance):
        instance.activa = False
        instance.save(update_fields=['activa', 'actualizada'])

    @extend_schema(responses={200: NoticiaSerializer(many=True), **ERRORS}, description='Noticias de las categorías de una suscripción activa. Sin categorías seleccionadas, devuelve todos los temas.')
    @action(detail=True, methods=['get'])
    def noticias(self, request, pk=None):
        suscripcion = self.get_object()
        if not suscripcion.activa or not suscripcion.canal.activo:
            raise serializers.ValidationError({'detail': 'La suscripción no está activa.'})
        qs = Noticia.objects.select_related('categoria').all()
        categorias = list(suscripcion.categorias.values_list('pk', flat=True))
        if categorias:
            qs = qs.filter(categoria_id__in=categorias)
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(NoticiaSerializer(page, many=True, context={'request': request}).data)


class UsuarioViewSet(viewsets.ModelViewSet):
    """Cuentas y perfiles, exclusivamente para Administrador. Las contraseñas son solo de escritura: nunca se retornan ni se exponen hashes."""
    queryset = User.objects.prefetch_related('groups').order_by('id')
    serializer_class = UsuarioSerializer
    permission_classes = [SoloAdministrador]

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save()

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        if instance.pk == self.request.user.pk or instance.is_superuser:
            raise PermissionDenied('No puedes eliminar tu propia cuenta ni un superusuario.')
        instance.delete()


class ObtenerToken(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'tokens'


class RenovarToken(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'tokens'


class RevocarToken(TokenBlacklistView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'tokens'


@extend_schema(exclude=True)
@api_view(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([AllowAny])
def ruta_inexistente(request, ruta):
    return Response({'detail': 'Endpoint no encontrado.'}, status=404)


# Respuestas y ejemplos comunes documentados sin sustituir los serializers reales.
for clase in [CategoriaViewSet, GeneroViewSet, NoticiaViewSet, PeliculaViewSet, FuncionViewSet, CanalViewSet,
              ReservaViewSet, SuscripcionViewSet, UsuarioViewSet]:
    extend_schema_view(
        list=extend_schema(responses={200: clase.serializer_class(many=True), **ERRORS}),
        retrieve=extend_schema(responses={200: clase.serializer_class, **ERRORS}),
        create=extend_schema(responses={201: clase.serializer_class, **ERRORS}),
        update=extend_schema(responses={200: clase.serializer_class, **ERRORS}),
        partial_update=extend_schema(responses={200: clase.serializer_class, **ERRORS}),
        destroy=extend_schema(responses={204: OpenApiResponse(description='Eliminado o cancelado; respuesta sin cuerpo.'), **ERRORS}),
    )(clase)


for clase, publico, privado, nombre in [(ReservaViewSet, ReservaSerializer, ReservaAdminSerializer, 'ReservaPorPerfil'),
                                      (SuscripcionViewSet, SuscripcionSerializer, SuscripcionAdminSerializer, 'SuscripcionPorPerfil')]:
    extend_schema_view(
        list=extend_schema(responses={200: PolymorphicProxySerializer(component_name=nombre, serializers=[publico, privado], resource_type_field_name=None, many=True), **ERRORS}),
        retrieve=extend_schema(responses={200: PolymorphicProxySerializer(component_name=nombre, serializers=[publico, privado], resource_type_field_name=None), **ERRORS}),
    )(clase)
