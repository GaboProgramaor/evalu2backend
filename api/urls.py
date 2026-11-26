from django.urls import path, include, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework.permissions import AllowAny
from . import views

router = DefaultRouter()
for nombre, vista in [('categorias', views.CategoriaViewSet), ('noticias', views.NoticiaViewSet),
                      ('generos', views.GeneroViewSet), ('peliculas', views.PeliculaViewSet),
                      ('funciones', views.FuncionViewSet), ('reservas', views.ReservaViewSet),
                      ('canales', views.CanalViewSet), ('suscripciones', views.SuscripcionViewSet),
                      ('usuarios', views.UsuarioViewSet)]:
    router.register(nombre, vista, basename=nombre)

urlpatterns = [
    path('token/', views.ObtenerToken.as_view(), name='token_obtain_pair'),
    path('token/refresh/', views.RenovarToken.as_view(), name='token_refresh'),
    path('token/revoke/', views.RevocarToken.as_view(), name='token_revoke'),
    path('schema/', SpectacularAPIView.as_view(permission_classes=[AllowAny], authentication_classes=[]), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[AllowAny], authentication_classes=[]), name='swagger-ui'),
    path('', include(router.urls)),
    re_path(r'^(?P<ruta>.*)$', views.ruta_inexistente),
]
