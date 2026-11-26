from django.conf import settings
from django.db import models


class Canal(models.Model):
    nombre = models.CharField(max_length=120, unique=True)
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name_plural = 'canales de noticias'

    def __str__(self):
        return self.nombre


class Suscripcion(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    canal = models.ForeignKey(Canal, on_delete=models.PROTECT, related_name='suscripciones')
    categorias = models.ManyToManyField('noticias.Categoria', blank=True)
    activa = models.BooleanField(default=True)
    creada = models.DateTimeField(auto_now_add=True)
    actualizada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-creada', '-pk']
        constraints = [models.UniqueConstraint(fields=['usuario', 'canal'], name='suscripcion_unica_usuario_canal')]

    def __str__(self):
        return f'Suscripción #{self.pk} · {self.canal}'
