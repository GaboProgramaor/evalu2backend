from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample
from noticias.models import Categoria, Noticia
from cine.models import Genero, Pelicula
from gestion.models import Funcion, Reserva
from boletin.models import Canal, Suscripcion
from .permissions import administrador


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion']


class GeneroSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genero
        fields = ['id', 'nombre', 'descripcion']


@extend_schema_serializer(examples=[OpenApiExample('Crear noticia', value={'titulo':'Novedades del portal','categoria':1,'fecha':'2026-11-24','resumen':'Nueva publicación','contenido':'Contenido de la noticia','destacado':False}, request_only=True)])
class NoticiaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    imagen_url = serializers.CharField(read_only=True)

    class Meta:
        model = Noticia
        fields = ['id', 'titulo', 'categoria', 'categoria_nombre', 'fecha', 'resumen', 'contenido', 'destacado', 'archivo_imagen', 'imagen_url']


class PeliculaSerializer(serializers.ModelSerializer):
    genero_nombre = serializers.CharField(source='genero.nombre', read_only=True)
    imagen_url = serializers.CharField(read_only=True)

    class Meta:
        model = Pelicula
        fields = ['id', 'titulo', 'director', 'genero', 'genero_nombre', 'anio', 'calificacion', 'sinopsis', 'estreno', 'archivo_imagen', 'imagen_url']

    def validate_calificacion(self, valor):
        if not 0 <= valor <= 10:
            raise serializers.ValidationError('La calificación debe estar entre 0 y 10.')
        return valor

    def validate_anio(self, valor):
        if not 1888 <= valor <= timezone.now().year + 5:
            raise serializers.ValidationError('El año debe estar entre 1888 y los próximos cinco años.')
        return valor


class FuncionSerializer(serializers.ModelSerializer):
    pelicula_titulo = serializers.CharField(source='pelicula.titulo', read_only=True)
    disponibles = serializers.IntegerField(read_only=True)
    finalizada = serializers.BooleanField(read_only=True)

    class Meta:
        model = Funcion
        fields = ['id', 'pelicula', 'pelicula_titulo', 'fecha', 'cupos', 'precio', 'disponibles', 'finalizada']


@extend_schema_serializer(examples=[OpenApiExample('Reservar dos entradas', value={'funcion':1,'cantidad':2}, request_only=True), OpenApiExample('Reserva registrada', value={'id':1,'funcion':1,'pelicula':'Película','cantidad':2,'precio_unitario':5000,'total':10000,'cancelada':False,'creada':'2026-11-24T12:00:00-03:00'}, response_only=True)])
class ReservaSerializer(serializers.ModelSerializer):
    pelicula = serializers.CharField(source='funcion.pelicula.titulo', read_only=True)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = Reserva
        fields = ['id', 'funcion', 'pelicula', 'cantidad', 'precio_unitario', 'total', 'cancelada', 'creada']
        read_only_fields = ['precio_unitario', 'cancelada', 'creada']


class ReservaAdminSerializer(ReservaSerializer):
    usuario = serializers.PrimaryKeyRelatedField(read_only=True)
    usuario_nombre = serializers.CharField(source='usuario.username', read_only=True)
    usuario_correo = serializers.EmailField(source='usuario.email', read_only=True)

    class Meta(ReservaSerializer.Meta):
        fields = ReservaSerializer.Meta.fields + ['usuario', 'usuario_nombre', 'usuario_correo']


class CanalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Canal
        fields = ['id', 'nombre', 'descripcion', 'activo']


@extend_schema_serializer(examples=[OpenApiExample('Suscribirse al canal', value={'canal':1,'categorias':[],'activa':True}, request_only=True)])
class SuscripcionSerializer(serializers.ModelSerializer):
    canal_nombre = serializers.CharField(source='canal.nombre', read_only=True)
    categorias = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.all(), many=True, required=False)

    class Meta:
        model = Suscripcion
        fields = ['id', 'canal', 'canal_nombre', 'categorias', 'activa', 'creada', 'actualizada']
        read_only_fields = ['creada', 'actualizada']
        validators = []


class SuscripcionAdminSerializer(SuscripcionSerializer):
    usuario = serializers.PrimaryKeyRelatedField(read_only=True)
    usuario_nombre = serializers.CharField(source='usuario.username', read_only=True)
    usuario_correo = serializers.EmailField(source='usuario.email', read_only=True)

    class Meta(SuscripcionSerializer.Meta):
        fields = SuscripcionSerializer.Meta.fields + ['usuario', 'usuario_nombre', 'usuario_correo']


class UsuarioSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)
    perfil = serializers.SlugRelatedField(slug_field='name', queryset=Group.objects.filter(name__in=['Administrador', 'Supervisor', 'Administrativo']), write_only=True)
    perfiles = serializers.SlugRelatedField(source='groups', slug_field='name', read_only=True, many=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'is_active', 'perfil', 'perfiles', 'password', 'is_staff', 'is_superuser', 'date_joined', 'last_login']
        read_only_fields = ['is_staff', 'is_superuser', 'date_joined', 'last_login']
        extra_kwargs = {'email': {'required': True, 'allow_blank': False}}

    def validate(self, attrs):
        if self.instance and (self.instance.is_superuser or self.instance.pk == self.context['request'].user.pk):
            raise serializers.ValidationError('No puedes modificar tu propia cuenta ni un superusuario.')
        if not self.instance and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'La contraseña es obligatoria al crear una cuenta.'})
        if 'password' in attrs:
            validate_password(attrs['password'], self.instance or User(username=attrs.get('username', ''), email=attrs.get('email', '')))
        return attrs

    def validate_email(self, email):
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError('Ya existe una cuenta con este correo.')
        return email.lower()

    def create(self, validated_data):
        perfil = validated_data.pop('perfil')
        usuario = User.objects.create_user(**validated_data)
        usuario.groups.set([perfil])
        return usuario

    def update(self, instance, validated_data):
        perfil = validated_data.pop('perfil', None)
        password = validated_data.pop('password', None)
        for nombre, valor in validated_data.items():
            setattr(instance, nombre, valor)
        if password:
            instance.set_password(password)
        instance.save()
        if perfil:
            instance.groups.set([perfil])
        return instance
