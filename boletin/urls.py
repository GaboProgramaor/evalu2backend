from django.urls import path
from . import views
app_name = 'boletin'
urlpatterns = [path('mis-noticias/', views.mis_noticias, name='mis_noticias'), path('', views.mi_suscripcion, name='mi_suscripcion'), path('suscriptores/', views.suscriptores, name='suscriptores')]
