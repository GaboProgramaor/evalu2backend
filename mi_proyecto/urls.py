from django.urls import path,include
from gestion.views import inicio
urlpatterns=[path('api/',include('api.urls')),path('suscripcion/',include('boletin.urls')),path('',inicio,name='inicio'),path('cuentas/',include('django.contrib.auth.urls')),path('gestion/',include('gestion.urls')),path('noticias/',include('noticias.urls')),path('cine/',include('cine.urls'))]

from django.conf import settings
from django.conf.urls.static import static
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
