# Portal de noticias y cine — Evaluación Sumativa N°4

Proyecto Django que continúa la aplicación de la Evaluación N°2, con **persistencia en base de datos relacional**, gestión mediante **interfaces propias**, autenticación y permisos diferenciados.

## Descripción

El sistema está compuesto por los módulos originales:

- **Noticias:** gestión de noticias tecnológicas agrupadas por categoría.
- **Cine:** gestión de una cartelera de películas agrupadas por género.

La continuación incorpora **Gestión** (dashboards, perfiles, funciones y reservas), **Boletín** (suscripción gratuita al canal de noticias y categorías de interés) y una **API REST** con JWT y Swagger/OpenAPI.

Los mantenedores de categorías, noticias, géneros, películas y funciones permiten agregar, buscar, listar, modificar y eliminar registros mediante Django Templates, formularios Django y Bootstrap local. La ruta de Django Admin está deshabilitada.

## Arquitectura

```
Proyecto/
├── manage.py
├── requirements.txt
├── .env.example            # Plantilla de variables de entorno
├── .gitignore
├── mi_proyecto/            # Configuración del proyecto
│   ├── settings.py         # Configuración desde .env con python-decouple
│   ├── urls.py
│   └── test_settings.py    # Base aislada para pruebas
├── noticias/               # Categoria, Noticia, listados y detalles
├── cine/                   # Genero, Pelicula y cartelera
├── api/                    # Serializers, ViewSets, permisos JWT y servicios
├── boletin/                # Canal, suscripciones y preferencias
├── gestion/                # Funciones, reservas, usuarios y perfiles
│   ├── models.py           # Funcion, Reserva
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── tests.py
│   ├── migrations/
│   └── management/commands/configurar_roles.py
├── templates/
│   ├── base.html           # Plantilla base con Bootstrap local
│   ├── gestion/            # Dashboards y formularios
│   └── registration/       # Login y recuperación de contraseña
├── static/                 # CSS, JS e imágenes
├── data/                   # JSON originales para carga de demostración
└── docs/                   # Informe técnico
```

## Modelo de Datos

| Entidad | Campos principales | Relación |
| :--- | :--- | :--- |
| `Categoria` | nombre, descripcion | 1 → N `Noticia` |
| `Noticia` | titulo, categoria, fecha, resumen, contenido, destacado, imagen | FK a `Categoria` |
| `Genero` | nombre, descripcion | 1 → N `Pelicula` |
| `Pelicula` | titulo, director, genero, anio, calificacion, sinopsis, estreno, imagen | FK a `Genero` |
| `Funcion` | pelicula, fecha, cupos, precio | FK a `Pelicula` |
| `Reserva` | funcion, usuario, cantidad, precio_unitario, creada, cancelada | FK a `Funcion` y `User` |

El modelo incorpora además `Canal` y `Suscripcion`: cada cuenta puede mantener una suscripción por canal y elegir categorías de interés. La cancelación conserva el registro. La suscripción es gratuita y no realiza envíos automáticos por correo.

Las relaciones del dominio utilizan `PROTECT`. Los usuarios, grupos y permisos corresponden al sistema de autenticación de Django.

La reserva exige una cantidad positiva, una función futura y disponibilidad de cupos. El guardado utiliza `transaction.atomic` y `select_for_update` en MariaDB. La cancelación conserva el registro y libera disponibilidad. Esta operación no procesa pagos.

## Perfiles de usuario

| Operación | Administrador | Supervisor | Administrativo |
| :--- | :---: | :---: | :---: |
| Consultar contenidos y funciones | Sí | Sí | Sí |
| Crear y modificar mantenedores | Sí | Sí | No |
| Eliminar mantenedores | Sí | No | No |
| Registrar reservas | Sí | Sí | Sí |
| Cancelar reservas | Sí | Sí | No |
| Gestionar usuarios y perfiles | Sí | No | No |

Cada perfil dispone de un dashboard. Los permisos se comprueban en el servidor, además de condicionar las opciones visibles. El dashboard Administrativo muestra sus reservas recientes; el listado web y la API restringen las cuentas normales a sus propias reservas. En la API pueden modificar y cancelar sus propias reservas; los operadores gestionan las transacciones. Los correos privados solo se serializan para Administrador.

## Puesta en marcha

```bash
# 1. Clonar el repositorio
git clone https://github.com/GaboProgramaor/evalu2backend.git
cd evalu2backend

# 2. Crear y activar el entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/macOS
# Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Windows: copy .env.example .env
# Configurar SECRET_KEY, DEBUG, ALLOWED_HOSTS y DB_ENGINE

# 5. Aplicar migraciones, configurar perfiles y crear superusuario
python manage.py migrate
python manage.py configurar_roles
python manage.py createsuperuser

# 6. Cargar datos de demostración en una instalación nueva
python manage.py cargar_noticias
python manage.py cargar_peliculas

# 7. Ejecutar el servidor
python manage.py runserver
```

- Panel de inicio: http://127.0.0.1:8000/
- Noticias: http://127.0.0.1:8000/noticias/
- Cine: http://127.0.0.1:8000/cine/
- Recuperación: http://127.0.0.1:8000/cuentas/password_reset/

Los módulos requieren autenticación. La creación de cuentas se realiza desde Usuarios, con un perfil autorizado. Los datos existentes deben respaldarse antes de ejecutar cargas de demostración.

## Variables de entorno

Toda la configuración sensible se mantiene en `.env`, excluido del repositorio:

| Variable | Descripción |
| :--- | :--- |
| `SECRET_KEY` | Clave secreta de Django |
| `DEBUG` | `True` en desarrollo, `False` en producción |
| `ALLOWED_HOSTS` | Hosts permitidos, separados por coma |
| `CSRF_TRUSTED_ORIGINS` | Orígenes de confianza para CSRF |
| `DB_ENGINE` | `sqlite` para desarrollo o `mysql` para EC2 |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión MySQL/MariaDB |
| `EMAIL_BACKEND` | Backend de consola local o SMTP |
| `EMAIL_HOST`, `EMAIL_PORT` | Servidor y puerto de correo |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Cuenta y credencial SMTP |
| `EMAIL_USE_TLS` | Conexión SMTP mediante STARTTLS |
| `DEFAULT_FROM_EMAIL` | Dirección remitente |

Para Gmail se utilizan `smtp.gmail.com`, puerto `587`, `EMAIL_USE_TLS=True` y una contraseña de aplicación. La recuperación por correo se verificó en EC2. Los tokens vencen en una hora y se invalidan al cambiar la contraseña. El backend de consola no envía correos reales.

Las contraseñas, archivos .env, llaves PEM y enlaces activos de recuperación no se publican.

## Despliegue en AWS EC2

La aplicación está disponible en http://3.217.227.197/ y utiliza MariaDB, Apache y Gunicorn.

- Código: `/home/ubuntu/portal-eva3`.
- Servicio: `portal-eva3.service`, habilitado al inicio de la instancia.
- Gunicorn: dos workers en `127.0.0.1:8002`.
- Apache: proxy en el puerto 80 y estáticos en `/var/www/portal-static`.

```bash
# Actualización después de respaldar código, configuración y base
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py configurar_roles
python manage.py collectstatic --noinput
# Sincronizar staticfiles/ con /var/www/portal-static/
sudo systemctl restart portal-eva3

# Comprobaciones
sudo systemctl status portal-eva3 --no-pager
sudo apache2ctl configtest
```

Una instalación nueva requiere instalar y configurar Gunicorn, el servicio systemd y el proxy de Apache. La configuración .env del servidor y la base MariaDB se conservan durante las actualizaciones. HTTPS permanece pendiente; la URL actual utiliza HTTP. Si cambia la IP pública, deben actualizarse los hosts permitidos y la configuración web.

## Pruebas

```bash
python manage.py check
python manage.py test --settings=mi_proyecto.test_settings
python manage.py spectacular --file docs/openapi.yml --validate --fail-on-warn
```

Las 36 pruebas cubren web, JWT, renovación y revocación, CRUD, permisos, datos sensibles, reservas, precios, cupos, suscripciones, imágenes, recuperación de contraseña, CSRF, errores y Swagger. Se ejecutan con SQLite aislado; el entorno desplegado utiliza MariaDB.

## Documentación

La [documentación de continuidad](docs/CONTINUIDAD_PROYECTO.txt) reúne arquitectura, modelos, reglas, permisos, API, instalación, correo, despliegue, pruebas y pendientes para retomar el proyecto en otro entorno. El [inventario de archivos](docs/INVENTARIO_ARCHIVOS.txt) explica las responsabilidades y las funciones compartidas o repetidas.

El [informe técnico](docs/Informe_Evaluacion4.pdf) documenta arquitectura, API, seguridad, transacciones, pruebas y despliegue. La [guía de demostración](docs/Guia_Demostracion_Evaluacion4.pdf) incluye el recorrido de validación desde Swagger. El esquema exportado se encuentra en `docs/openapi.yml`.


## API REST y Swagger

- Swagger: http://3.217.227.197/api/docs/
- OpenAPI: http://3.217.227.197/api/schema/
- Mi suscripción: http://3.217.227.197/suscripcion/
- JWT: `POST /api/token/`, `POST /api/token/refresh/`, `POST /api/token/revoke/`.

Los recursos `categorias`, `noticias`, `canales`, `generos`, `peliculas`, `funciones`, `reservas`, `suscripciones` y `usuarios` están disponibles bajo `/api/`. Los mantenedores aceptan GET/POST/PUT/PATCH/DELETE según los permisos del perfil. Las listas están paginadas (20 registros). Los mantenedores admiten `?search=texto` y las funciones `?estado=proximas` o `?estado=finalizadas`.

Para usar Swagger: obtener un par de tokens en `/api/token/`, copiar **solo el access** y pegarlo en **Authorize → jwtAuth**. Swagger añade `Bearer` automáticamente. El inicio de sesión de la web no autentica la API.

```json
{"funcion": 1, "cantidad": 2}
```

El ejemplo anterior registra una reserva mediante `POST /api/reservas/` (reemplazar el ID por una función futura existente). El usuario y el precio se determinan en el servidor. PUT/PATCH permite cambiar cantidad o función; cambiar solo cantidad conserva el precio contratado. Cambiar de función aplica la tarifa de destino. DELETE cancela sin borrar el historial.

```json
{"canal": 1, "categorias": [], "activa": true}
```

`POST /api/suscripciones/` inscribe la cuenta autenticada. PUT/PATCH modifica preferencias o reactiva; DELETE cancela. El servidor impide duplicar la suscripción por cuenta/canal. Una selección vacía de categorías incluye todos los temas. `GET /api/suscripciones/{id}/noticias/` entrega las noticias correspondientes a una suscripción activa; la web ofrece la misma consulta mediante Leer mis noticias. Noticias, categorías y canal constituyen tres mantenedores relacionados con este módulo.

### Seguridad de la API

El access dura 15 minutos y el refresh 1 día. La renovación rota y revoca el refresh anterior; `/api/token/revoke/` recibe `{"refresh":"TOKEN"}`. Un access ya emitido sigue vigente hasta su vencimiento, salvo inactivación de la cuenta o cambio de contraseña. No se guardan tokens en la documentación ni en el repositorio. `JWT_SIGNING_KEY` permite separar la firma JWT de `SECRET_KEY`.

La API exige JWT, entrega JSON, valida los campos y restringe la cuenta normal a transacciones propias. Supervisor no recibe correos privados. Administrador recibe datos de cuentas, pero nunca contraseñas ni hashes. Los intentos sobre registros ajenos se responden como 404. Los errores internos no exponen trazas. Las relaciones protegidas devuelven 409. Un DELETE correcto responde 204 sin cuerpo.

Los límites son 30 solicitudes de token por minuto, 60 anónimas y 300 autenticadas. La caché predeterminada es local a cada proceso: estos límites ayudan a reducir abusos y no sustituyen un control compartido de tráfico.

### Despliegue reproducible

`deploy/` contiene las configuraciones de Apache y systemd sin secretos. En EC2 se instalan dependencias con `pip install -r requirements-ec2.txt`. Los medios se sirven desde `/var/www/portal-media` y `MEDIA_ROOT` se define en `.env`. Apache excluye `/phpmyadmin`, `/media/` y `/static/` del proxy general. La actualización no debe sobrescribir `.env`, medios ni la base de datos.

La limpieza periódica de tokens vencidos se realiza con `python manage.py flushexpiredtokens`. Se debe mantener la instancia encendida durante el período de evaluación y comprobar su IP pública antes de la demostración.

Las operaciones web muestran notificaciones SweetAlert2 locales al completarse, y conservan los errores de validación junto al formulario. La distribución y su licencia están en static/vendor/sweetalert2/.
