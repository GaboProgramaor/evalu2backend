import re
from datetime import timedelta
from django.test import TestCase,Client
from django.contrib.auth.models import User,Group
from django.core.management import call_command
from django.utils import timezone
from django.core import mail
from cine.models import Genero,Pelicula
from noticias.models import Categoria,Noticia
from .models import Funcion,Reserva
class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('configurar_roles')
        cls.users={}
        for role in ['Administrador','Supervisor','Administrativo']:
            u=User.objects.create_user(role,role+'@example.com','Clave239Segura!')
            u.groups.add(Group.objects.get(name=role)); cls.users[role]=u
        cls.genero=Genero.objects.create(nombre='Drama')
        cls.pelicula=Pelicula.objects.create(titulo='Prueba',director='Director',genero=cls.genero,anio=2026,calificacion=8,sinopsis='Texto')
        cls.categoria=Categoria.objects.create(nombre='Tecnologia')
        cls.noticia=Noticia.objects.create(titulo='Noticia',categoria=cls.categoria,fecha='2026-11-01',resumen='Resumen',contenido='Contenido')
        cls.funcion=Funcion.objects.create(pelicula=cls.pelicula,fecha=timezone.now()+timedelta(days=2),cupos=3,precio=5000)
    def login(self,role='Administrador'):
        self.client.force_login(self.users[role])
    def test_paginas_y_roles(self):
        self.assertEqual(self.client.get('/noticias/').status_code,302)
        for role in self.users:
            self.login(role)
            self.assertContains(self.client.get('/'),'Panel '+role)
            for url in ['/noticias/','/cine/',f'/noticias/{self.noticia.pk}/',f'/cine/{self.pelicula.pk}/','/gestion/reservas/','/gestion/reservas/crear/']:
                self.assertEqual(self.client.get(url).status_code,200,url)
            self.assertEqual(self.client.get('/gestion/usuarios/').status_code,200 if role=='Administrador' else 403)
        self.assertEqual(self.client.post('/gestion/noticias/crear/',{}).status_code,403)
        self.assertEqual(self.client.get('/admin/').status_code,404)
    def test_crud_y_relaciones(self):
        self.login()
        for slug in ['categorias','generos','noticias','peliculas','funciones']:
            self.assertEqual(self.client.get('/gestion/'+slug+'/').status_code,200)
            self.assertEqual(self.client.get('/gestion/'+slug+'/crear/').status_code,200)
        for slug,model in [('categorias',Categoria),('generos',Genero)]:
            self.assertEqual(self.client.post('/gestion/'+slug+'/crear/',{'nombre':'Nueva','descripcion':'Texto'}).status_code,302)
            obj=model.objects.get(nombre='Nueva')
            self.assertContains(self.client.get('/gestion/'+slug+'/?q=Nueva'),'Nueva')
            self.assertEqual(self.client.post(f'/gestion/{slug}/{obj.pk}/modificar/',{'nombre':'Cambio','descripcion':'Texto'}).status_code,302)
            self.assertEqual(self.client.post(f'/gestion/{slug}/{obj.pk}/eliminar/').status_code,302)
            self.assertFalse(model.objects.filter(pk=obj.pk).exists())
        self.assertContains(self.client.post(f'/gestion/generos/{self.genero.pk}/eliminar/'),'existen registros relacionados')
    def test_reservas_cupos_cancelacion(self):
        self.login('Administrativo')
        url='/gestion/reservas/crear/'
        self.assertEqual(self.client.post(url,{'funcion':self.funcion.pk,'cantidad':2}).status_code,302)
        self.assertContains(self.client.post(url,{'funcion':self.funcion.pk,'cantidad':2}),'Solo quedan 1 cupos')
        self.assertEqual(Reserva.objects.count(),1)
        r=Reserva.objects.get()
        self.assertEqual(self.client.post(f'/gestion/reservas/{r.pk}/cancelar/').status_code,403)
        self.login('Supervisor')
        self.assertEqual(self.client.get(f'/gestion/reservas/{r.pk}/cancelar/').status_code,200)
        r.refresh_from_db(); self.assertFalse(r.cancelada)
        self.assertEqual(self.client.post(f'/gestion/reservas/{r.pk}/cancelar/').status_code,302)
        self.assertEqual(self.client.post(url,{'funcion':self.funcion.pk,'cantidad':3}).status_code,302)
    def test_validaciones(self):
        self.login()
        data={'titulo':'Mal','director':'Director','genero':self.genero.pk,'anio':2026,'calificacion':'11','sinopsis':'Texto'}
        self.assertContains(self.client.post('/gestion/peliculas/crear/',data),'entre 0 y 10')
        self.assertEqual(Pelicula.objects.count(),1)
        self.assertEqual(self.client.post('/gestion/reservas/crear/',{'funcion':self.funcion.pk,'cantidad':0}).status_code,200)
        self.assertEqual(Reserva.objects.count(),0)
    def test_usuarios(self):
        self.login()
        group=Group.objects.get(name='Administrativo')
        data={'username':'nuevo','email':'nuevo@example.com','grupo':group.pk,'password1':'Clave239Segura!','password2':'Clave239Segura!'}
        self.assertEqual(self.client.post('/gestion/usuarios/crear/',data).status_code,302)
        self.assertTrue(User.objects.get(username='nuevo').groups.filter(pk=group.pk).exists())
    def test_recuperacion(self):
        self.client.post('/cuentas/password_reset/',{'email':'Administrador@example.com'})
        self.assertEqual(len(mail.outbox),1)
        path=re.search(r'http://testserver([^\s]+)',mail.outbox[0].body).group(1)
        response=self.client.get(path)
        self.assertContains(self.client.get(response.url),'Nueva contraseña')
        self.assertEqual(self.client.post(response.url,{'new_password1':'Nueva239Segura!','new_password2':'Nueva239Segura!'}).status_code,302)
        self.assertTrue(self.client.login(username='Administrador',password='Nueva239Segura!'))
        self.assertContains(Client().get(path,follow=True),'venció')
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True);client.force_login(self.users['Administrador'])
        self.assertEqual(client.post('/gestion/categorias/crear/',{'nombre':'Sin token'}).status_code,403)


    def test_eliminar_usuarios(self):
        objetivo = User.objects.create_user('cuenta_eliminable')
        url = f'/gestion/usuarios/{objetivo.pk}/eliminar/'
        for rol in ['Supervisor', 'Administrativo']:
            self.login(rol)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url).status_code, 403)
        self.login()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(User.objects.filter(pk=objetivo.pk).exists())
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(User.objects.filter(pk=objetivo.pk).exists())
        propio = self.users['Administrador']
        self.assertEqual(self.client.post(f'/gestion/usuarios/{propio.pk}/eliminar/').status_code, 403)
        superusuario = User.objects.create_superuser('super_protegido', password='Clave239Segura!')
        self.assertEqual(self.client.post(f'/gestion/usuarios/{superusuario.pk}/eliminar/').status_code, 403)
        protegido = self.users['Administrativo']
        reserva = Reserva.objects.create(funcion=self.funcion, usuario=protegido, cantidad=1, precio_unitario=5000)
        response = self.client.post(f'/gestion/usuarios/{protegido.pk}/eliminar/', follow=True)
        self.assertContains(response, 'tiene reservas relacionadas')
        self.assertTrue(User.objects.filter(pk=protegido.pk).exists())
        self.assertTrue(Reserva.objects.filter(pk=reserva.pk).exists())
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(propio)
        self.assertEqual(csrf.post(f'/gestion/usuarios/{protegido.pk}/eliminar/').status_code, 403)


    def test_precios_y_total(self):
        self.login('Administrador')
        self.assertContains(self.client.get('/gestion/funciones/crear/'), 'Precio por entrada (CLP)')
        datos = {'pelicula':self.pelicula.pk, 'fecha':'2029-01-01T18:00', 'cupos':10}
        for precio in [None, 0, -1, '1.5']:
            envio = dict(datos)
            if precio is not None: envio['precio'] = precio
            self.assertEqual(self.client.post('/gestion/funciones/crear/', envio).status_code, 200)
            self.assertEqual(Funcion.objects.count(), 1)
        datos['precio'] = 7500
        self.assertEqual(self.client.post('/gestion/funciones/crear/', datos).status_code, 302)
        nueva = Funcion.objects.exclude(pk=self.funcion.pk).get()
        self.assertEqual(nueva.precio, 7500)
        self.login('Administrativo')
        self.assertContains(self.client.get('/gestion/reservas/crear/'), '$7.500 CLP')
        self.assertEqual(self.client.post('/gestion/reservas/crear/', {'funcion':nueva.pk, 'cantidad':2, 'precio_unitario':1}).status_code, 302)
        reserva = Reserva.objects.get()
        self.assertEqual(reserva.precio_unitario, 7500)
        self.assertEqual(reserva.total, 15000)
        nueva.precio = 9000
        nueva.save()
        reserva.refresh_from_db()
        self.assertEqual(reserva.total, 15000)
        self.assertContains(self.client.get('/gestion/reservas/'), '$15.000 CLP')


    def test_subida_imagenes(self):
        import tempfile
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        self.login()
        def imagen():
            contenido = BytesIO()
            Image.new('RGB', (12, 12), 'green').save(contenido, format='PNG')
            return SimpleUploadedFile('portada.png', contenido.getvalue(), content_type='image/png')
        with tempfile.TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            casos = [
                ('noticias', self.noticia, {'titulo':'Noticia','categoria':self.categoria.pk,'fecha':'2026-11-01','resumen':'Resumen','contenido':'Contenido'}),
                ('peliculas', self.pelicula, {'titulo':'Película','director':'Director','genero':self.genero.pk,'anio':2026,'calificacion':8,'sinopsis':'Texto'}),
            ]
            for slug, obj, datos in casos:
                url = f'/gestion/{slug}/{obj.pk}/modificar/'
                self.assertContains(self.client.get(url), 'multipart/form-data')
                self.assertEqual(self.client.post(url, {**datos, 'archivo_imagen':imagen()}).status_code, 302)
                obj.refresh_from_db()
                self.assertTrue(obj.archivo_imagen.storage.exists(obj.archivo_imagen.name))
                self.assertTrue(obj.imagen_url.startswith('/media/'))
                anterior = obj.archivo_imagen.name
                self.assertEqual(self.client.post(url, datos).status_code, 302)
                obj.refresh_from_db()
                self.assertEqual(obj.archivo_imagen.name, anterior)
                invalido = SimpleUploadedFile('malo.png', b'no es imagen', content_type='image/png')
                self.assertEqual(self.client.post(url, {**datos, 'archivo_imagen':invalido}).status_code, 200)
                obj.refresh_from_db()
                self.assertEqual(obj.archivo_imagen.name, anterior)
            self.login('Administrativo')
            self.assertEqual(self.client.post('/gestion/noticias/crear/', {'archivo_imagen':imagen()}).status_code, 403)
        self.assertTrue(Pelicula(titulo='Sin imagen').imagen_url.endswith('/static/img/cine/cine.png'))
        self.assertTrue(Noticia(imagen='noticias/django.jfif').imagen_url.endswith('/static/img/noticias/django.jfif'))

    def test_estado_funciones(self):
        self.login()
        pasada = Funcion.objects.create(pelicula=self.pelicula, fecha=timezone.now()-timedelta(days=1), cupos=10, precio=12000)
        self.assertContains(self.client.get('/gestion/funciones/'), '$12.000 CLP')
        self.assertContains(self.client.get('/gestion/funciones/?estado=finalizadas'), 'Finalizada')
        self.assertNotContains(self.client.get('/gestion/funciones/?estado=proximas'), '$12.000 CLP')
        self.assertNotContains(self.client.get('/gestion/reservas/crear/'), '$12.000 CLP')
        self.assertTrue(Funcion.objects.filter(pk=pasada.pk).exists())


    def test_seleccion_dinamica(self):
        self.login()
        html = self.client.get('/gestion/reservas/crear/')
        self.assertContains(html, 'type="radio"')
        self.assertContains(html, '3 entradas disponibles')
        datos = {'pelicula':self.pelicula.pk,'fecha_0':'2029-02-03','fecha_1':'18:30','cupos':20,'precio':6500}
        self.assertEqual(self.client.post('/gestion/funciones/crear/',datos).status_code,302)
        funcion = Funcion.objects.exclude(pk=self.funcion.pk).get()
        self.assertEqual(timezone.localtime(funcion.fecha).strftime('%Y-%m-%d %H:%M'),'2029-02-03 18:30')
        self.assertContains(self.client.get(f'/gestion/funciones/{funcion.pk}/modificar/'),'value="18:30"')
        Reserva.objects.create(funcion=self.funcion, usuario=self.users['Administrador'], cantidad=3, precio_unitario=5000)
        self.assertContains(self.client.get('/gestion/reservas/crear/'),'Sin cupos')
        self.assertEqual(self.client.post('/gestion/reservas/crear/',{'funcion':self.funcion.pk,'cantidad':1}).status_code,200)
        datos['fecha_0'] = 'fecha-invalida'
        self.assertEqual(self.client.post('/gestion/funciones/crear/',datos).status_code,200)
