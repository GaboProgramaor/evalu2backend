from datetime import timedelta
from django.contrib.auth.models import User, Group
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from noticias.models import Categoria, Noticia
from cine.models import Genero, Pelicula
from gestion.models import Funcion, Reserva
from boletin.models import Canal, Suscripcion


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('configurar_roles')
        cls.users = {}
        for nombre, rol in [('adminapi', 'Administrador'), ('superapi', 'Supervisor'), ('usuarioapi', 'Administrativo'), ('otroapi', 'Administrativo')]:
            u = User.objects.create_user(nombre, nombre + '@example.com', 'SeguraApi2026!')
            u.groups.add(Group.objects.get(name=rol))
            cls.users[nombre] = u
        cls.categoria = Categoria.objects.create(nombre='Tecnología')
        cls.noticia = Noticia.objects.create(titulo='API lista', categoria=cls.categoria, fecha=timezone.localdate(), resumen='Resumen', contenido='Contenido')
        cls.genero = Genero.objects.create(nombre='Drama')
        cls.pelicula = Pelicula.objects.create(titulo='Película API', genero=cls.genero, director='Dirección', anio=2026, calificacion=8, sinopsis='Texto')
        cls.funcion = Funcion.objects.create(pelicula=cls.pelicula, fecha=timezone.now()+timedelta(days=5), cupos=4, precio=5000)
        cls.canal = Canal.objects.first()

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def login(self, nombre='adminapi'):
        response = self.client.post('/api/token/', {'username': nombre, 'password': 'SeguraApi2026!'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + response.data['access'])
        return response.data

    def test_endpoints_sin_token(self):
        for ruta in ['categorias', 'noticias', 'generos', 'peliculas', 'funciones', 'reservas', 'canales', 'suscripciones', 'usuarios']:
            response = self.client.get('/api/' + ruta + '/')
            self.assertEqual(response.status_code, 401, ruta)
            self.assertEqual(response['Content-Type'], 'application/json')

    def test_tokens_refresh_rotacion_revocacion(self):
        tokens = self.login()
        response = self.client.post('/api/token/refresh/', {'refresh':tokens['refresh']}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh':tokens['refresh']}, format='json').status_code, 401)
        nuevo = response.data['refresh']
        self.assertEqual(self.client.post('/api/token/revoke/', {'refresh':nuevo}, format='json').status_code, 200)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh':nuevo}, format='json').status_code, 401)

    def test_token_invalido_vencido_y_cuenta_inactiva(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalido')
        self.assertEqual(self.client.get('/api/noticias/').status_code, 401)
        token = AccessToken.for_user(self.users['usuarioapi'])
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(token))
        self.assertEqual(self.client.get('/api/noticias/').status_code, 401)
        self.login('usuarioapi')
        User.objects.filter(pk=self.users['usuarioapi'].pk).update(is_active=False)
        self.assertEqual(self.client.get('/api/noticias/').status_code, 401)
        self.assertEqual(self.client.post('/api/token/', {'username':'usuarioapi','password':'SeguraApi2026!'}, format='json').status_code, 401)

    def test_crud_categorias_y_canales(self):
        self.login()
        for recurso, datos in [('categorias', {'nombre':'Nueva','descripcion':'Texto'}), ('canales', {'nombre':'Canal prueba','descripcion':'Texto','activo':True})]:
            r = self.client.post('/api/'+recurso+'/', datos, format='json')
            self.assertEqual(r.status_code, 201, r.content)
            url = f'/api/{recurso}/{r.data["id"]}/'
            self.assertEqual(self.client.get(url).status_code, 200)
            self.assertEqual(self.client.put(url, {**datos,'nombre':'Cambio'}, format='json').status_code, 200)
            self.assertEqual(self.client.delete(url).status_code, 204)
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_crud_noticias_y_peliculas(self):
        self.login()
        casos = [('noticias', {'titulo':'Nueva','categoria':self.categoria.pk,'fecha':'2026-11-24','resumen':'Texto','contenido':'Texto'}),
                 ('peliculas', {'titulo':'Nueva','director':'Dirección','genero':self.genero.pk,'anio':2026,'calificacion':'8.5','sinopsis':'Texto'})]
        for recurso, datos in casos:
            r = self.client.post('/api/'+recurso+'/', datos, format='json')
            self.assertEqual(r.status_code, 201, r.content)
            url = f'/api/{recurso}/{r.data["id"]}/'
            self.assertEqual(self.client.put(url, {**datos,'titulo':'Cambiada'}, format='json').status_code, 200)
            self.assertEqual(self.client.delete(url).status_code, 204)

    def test_roles_mantenedores(self):
        self.login('superapi')
        datos = {'nombre':'Tema supervisor','descripcion':'Texto'}
        r = self.client.post('/api/categorias/', datos, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.patch(f'/api/categorias/{r.data["id"]}/', {'nombre':'Editada'}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/categorias/{r.data["id"]}/').status_code, 403)
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 403)
        self.login('usuarioapi')
        for recurso in ['categorias','noticias','peliculas','funciones','canales']:
            self.assertEqual(self.client.get('/api/'+recurso+'/').status_code, 200)
            self.assertEqual(self.client.post('/api/'+recurso+'/', {}, format='json').status_code, 403)
        self.assertEqual(self.client.get('/api/usuarios/').status_code, 403)

    def test_validaciones_y_relaciones_protegidas(self):
        self.login()
        self.assertEqual(self.client.delete(f'/api/peliculas/{self.pelicula.pk}/').status_code, 409)
        self.assertEqual(self.client.delete(f'/api/categorias/{self.categoria.pk}/').status_code, 409)
        datos = {'pelicula':self.pelicula.pk,'fecha':(timezone.now()+timedelta(days=2)).isoformat(),'cupos':2}
        self.assertEqual(self.client.post('/api/funciones/', datos, format='json').status_code, 400)
        self.assertEqual(self.client.patch(f'/api/peliculas/{self.pelicula.pk}/', {'calificacion':11}, format='json').status_code, 400)
        self.assertEqual(self.client.patch(f'/api/peliculas/{self.pelicula.pk}/', {'anio':100}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/reservas/', {'funcion':999999,'cantidad':1}, format='json').status_code, 400)

    def test_reserva_crear_modificar_cancelar_y_precio(self):
        self.login('usuarioapi')
        r = self.client.post('/api/reservas/', {'funcion':self.funcion.pk,'cantidad':2,'precio_unitario':1,'usuario':self.users['otroapi'].pk}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        reserva = Reserva.objects.get(pk=r.data['id'])
        self.assertEqual(reserva.usuario_id, self.users['usuarioapi'].pk)
        self.assertEqual(r.data['total'], 10000)
        url = f'/api/reservas/{reserva.pk}/'
        Funcion.objects.filter(pk=self.funcion.pk).update(precio=8000)
        r = self.client.put(url, {'funcion':self.funcion.pk,'cantidad':3}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['total'], 15000)
        self.assertEqual(self.client.patch(url, {'cantidad':5}, format='json').status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 204)
        reserva.refresh_from_db()
        self.assertTrue(reserva.cancelada)
        self.assertEqual(self.client.patch(url, {'cantidad':1}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/reservas/', {'funcion':self.funcion.pk,'cantidad':4}, format='json').status_code, 201)

    def test_cambio_funcion_recalcula_precio(self):
        otra = Funcion.objects.create(pelicula=self.pelicula, fecha=timezone.now()+timedelta(days=3), cupos=10, precio=7500)
        self.login('usuarioapi')
        r = self.client.post('/api/reservas/', {'funcion':self.funcion.pk,'cantidad':1}, format='json')
        r = self.client.patch(f'/api/reservas/{r.data["id"]}/', {'funcion':otra.pk,'cantidad':2}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['total'], 15000)

    def test_reservas_ajenas_y_datos_sensibles(self):
        reserva = Reserva.objects.create(usuario=self.users['otroapi'], funcion=self.funcion, cantidad=1, precio_unitario=5000)
        self.login('usuarioapi')
        self.assertEqual(self.client.get('/api/reservas/').data['count'], 0)
        url = f'/api/reservas/{reserva.pk}/'
        for metodo in ['get','patch','delete']:
            self.assertEqual(getattr(self.client, metodo)(url).status_code, 404)
        self.login('superapi')
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        for campo in ['usuario','usuario_nombre','usuario_correo','password','email']:
            self.assertNotIn(campo, r.data)
        self.login()
        self.assertEqual(self.client.get(url).data['usuario_correo'], 'otroapi@example.com')
        self.assertNotIn('password', self.client.get('/api/usuarios/').data['results'][0])

    def test_cupos_funcion_no_bajan_sobre_reservas(self):
        Reserva.objects.create(usuario=self.users['usuarioapi'], funcion=self.funcion, cantidad=3, precio_unitario=5000)
        self.login()
        self.assertEqual(self.client.patch(f'/api/funciones/{self.funcion.pk}/', {'cupos':2}, format='json').status_code, 400)
        self.assertEqual(self.client.get('/api/funciones/').data['results'][0]['disponibles'], 1)

    def test_suscripcion_ciclo_y_aislamiento(self):
        self.login('usuarioapi')
        r = self.client.post('/api/suscripciones/', {'canal':self.canal.pk,'categorias':[self.categoria.pk],'usuario':self.users['otroapi'].pk}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        obj = Suscripcion.objects.get(pk=r.data['id'])
        self.assertEqual(obj.usuario_id, self.users['usuarioapi'].pk)
        self.assertNotIn('usuario_correo', r.data)
        self.assertEqual(self.client.post('/api/suscripciones/', {'canal':self.canal.pk}, format='json').status_code, 400)
        url = f'/api/suscripciones/{obj.pk}/'
        self.assertEqual(self.client.put(url, {'canal':self.canal.pk,'categorias':[],'activa':True}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        obj.refresh_from_db();self.assertFalse(obj.activa)
        self.assertEqual(self.client.patch(url, {'activa':True}, format='json').status_code, 200)
        self.login('otroapi')
        self.assertEqual(self.client.get('/api/suscripciones/').data['count'], 0)
        self.assertEqual(self.client.patch(url, {'activa':False}, format='json').status_code, 404)
        self.login()
        self.assertEqual(self.client.delete(f'/api/canales/{self.canal.pk}/').status_code, 409)
        self.assertIn('usuario_correo', self.client.get(url).data)

    def test_suscripcion_canal_inactivo(self):
        self.login('usuarioapi')
        Canal.objects.filter(pk=self.canal.pk).update(activo=False)
        self.assertEqual(self.client.get('/api/canales/').data['count'], 0)
        self.assertEqual(self.client.post('/api/suscripciones/', {'canal':self.canal.pk}, format='json').status_code, 400)

    def test_web_suscripcion_y_csrf(self):
        self.client.force_login(self.users['usuarioapi'])
        self.assertEqual(self.client.get('/suscripcion/').status_code, 200)
        self.assertEqual(self.client.post('/suscripcion/', {'accion':'guardar','categorias':[self.categoria.pk]}).status_code, 302)
        self.assertTrue(Suscripcion.objects.get(usuario=self.users['usuarioapi']).activa)
        self.assertEqual(self.client.post('/suscripcion/', {'accion':'cancelar'}).status_code, 302)
        self.assertFalse(Suscripcion.objects.get(usuario=self.users['usuarioapi']).activa)
        self.assertEqual(self.client.get('/suscripcion/suscriptores/').status_code, 403)
        csrf = APIClient(enforce_csrf_checks=True)
        csrf.force_login(self.users['usuarioapi'])
        self.assertEqual(csrf.post('/suscripcion/', {'accion':'guardar'}).status_code, 403)

    def test_swagger_schema_json_y_busqueda(self):
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)
        r = self.client.get('/api/schema/', HTTP_ACCEPT='application/json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('jwtAuth', r.data['components']['securitySchemes'])
        self.assertIn('/api/token/refresh/', r.data['paths'])
        self.assertIn('delete', r.data['paths']['/api/suscripciones/{id}/'])
        self.login('usuarioapi')
        self.assertEqual(self.client.get('/api/noticias/?search=inexistente').data['count'], 0)
        self.assertEqual(self.client.get('/api/no-existe/').status_code, 404)
        self.assertEqual(self.client.get('/api/no-existe/')['Content-Type'], 'application/json')

    def test_usuario_admin_crear_modificar_proteger(self):
        self.login()
        r = self.client.post('/api/usuarios/', {'username':'nuevoapi','email':'nuevo@example.com','password':'ClaveRobusta239!','perfil':'Administrativo','is_superuser':True}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        u = User.objects.get(pk=r.data['id'])
        self.assertTrue(u.check_password('ClaveRobusta239!'))
        self.assertFalse(u.is_superuser)
        self.assertNotIn('password', r.data)
        self.assertEqual(self.client.patch(f'/api/usuarios/{u.pk}/', {'is_active':False}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/usuarios/{self.users["adminapi"].pk}/').status_code, 403)
        self.assertEqual(self.client.delete(f'/api/usuarios/{u.pk}/').status_code, 204)

    def test_json_malformado(self):
        self.login()
        r = self.client.post('/api/categorias/', data='{mal', content_type='application/json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r['Content-Type'], 'application/json')


    def test_sesion_web_no_reemplaza_jwt(self):
        self.client.force_login(self.users['adminapi'])
        self.assertEqual(self.client.get('/api/categorias/').status_code, 401)

    def test_cambio_password_invalida_access(self):
        self.login('usuarioapi')
        u = User.objects.get(pk=self.users['usuarioapi'].pk)
        u.set_password('ClaveDistinta2026!')
        u.save()
        self.assertEqual(self.client.get('/api/noticias/').status_code, 401)

    def test_limitacion_solicitudes_token(self):
        for i in range(30):
            self.assertEqual(self.client.post('/api/token/', {'username':'nadie','password':'incorrecta'}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/token/', {'username':'nadie','password':'incorrecta'}, format='json').status_code, 429)

    def test_error_interno_sin_detalles_privados(self):
        from unittest.mock import patch
        self.login()
        with patch('api.views.CategoriaViewSet.get_queryset', side_effect=RuntimeError('detalle interno reservado')):
            with self.assertLogs('api.exceptions', level='ERROR'):
                response = self.client.get('/api/categorias/')
        self.assertEqual(response.status_code, 500)
        self.assertNotIn('reservado', response.content.decode())
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_subida_imagen_por_api(self):
        import tempfile
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        self.login()
        with tempfile.TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            b = BytesIO()
            Image.new('RGB', (12,12), 'green').save(b, format='PNG')
            archivo = SimpleUploadedFile('portada.png', b.getvalue(), content_type='image/png')
            response = self.client.patch(f'/api/noticias/{self.noticia.pk}/', {'archivo_imagen':archivo}, format='multipart')
            self.assertEqual(response.status_code, 200, response.content)
            self.assertTrue(response.data['imagen_url'].startswith('/media/'))
            archivo = SimpleUploadedFile('malo.png', b'no es una imagen', content_type='image/png')
            self.assertEqual(self.client.patch(f'/api/noticias/{self.noticia.pk}/', {'archivo_imagen':archivo}, format='multipart').status_code, 400)


    def test_disponibilidad_en_respuesta_funcion(self):
        self.login()
        response = self.client.post('/api/funciones/', {'pelicula':self.pelicula.pk,'fecha':(timezone.now()+timedelta(days=4)).isoformat(),'cupos':12,'precio':8000}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['disponibles'], 12)
        response = self.client.patch(f'/api/funciones/{response.data["id"]}/', {'cupos':20}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['disponibles'], 20)


    def test_noticias_de_suscripcion(self):
        otra = Categoria.objects.create(nombre='Otra categoría')
        Noticia.objects.create(titulo='Noticia no elegida', categoria=otra, fecha=timezone.localdate(), resumen='Texto', contenido='Texto')
        self.login('usuarioapi')
        r = self.client.post('/api/suscripciones/', {'canal':self.canal.pk,'categorias':[self.categoria.pk]}, format='json')
        url = f'/api/suscripciones/{r.data["id"]}/noticias/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.client.force_login(self.users['usuarioapi'])
        self.assertContains(self.client.get('/suscripcion/mis-noticias/'), 'API lista')
        self.assertNotContains(self.client.get('/suscripcion/mis-noticias/'), 'Noticia no elegida')
        self.assertEqual(self.client.delete(f'/api/suscripciones/{r.data["id"]}/').status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 400)
