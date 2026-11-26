# Despliegue EC2

Configuración documentada el 26 de noviembre de 2026. Describe la instalación existente y no constituye una comprobación de disponibilidad en tiempo real.

- URL registrada: http://3.217.227.197/
- Código: `/home/ubuntu/portal-eva3`.
- Servicio: `portal-eva3.service`; Gunicorn con dos workers en `127.0.0.1:8002`.
- Apache: proxy HTTP en puerto 80.
- MariaDB: base `eva2_backend`; conexión privada en `.env`.
- Estáticos: `/var/www/portal-static`.
- Medios subidos: `/var/www/portal-media`.
- Plantillas: `deploy/apache-portal.conf` y `deploy/portal-eva3.service`.

## Actualización

Respaldar base, código, `.env`, medios y configuración Apache antes de actualizar. Transferir código revisado conservando los datos y configuración del servidor. Mantener los respaldos privados fuera del repositorio.

```bash
cd /home/ubuntu/portal-eva3
source venv/bin/activate
pip install -r requirements-ec2.txt
python manage.py check
python manage.py migrate
python manage.py configurar_roles
python manage.py collectstatic --noinput
```

Sincronizar `staticfiles/` con `/var/www/portal-static/` conservando los medios. Después:

```bash
sudo apache2ctl configtest
sudo systemctl restart portal-eva3
sudo systemctl status portal-eva3 --no-pager
```

Las exclusiones `/phpmyadmin`, `/media/` y `/static/` deben preceder al proxy general `/`. Definir `MEDIA_ROOT=/var/www/portal-media`, con escritura para Django y lectura para Apache. No ejecutar cargas JSON de demostración durante una actualización habitual.

## Configuración privada

Mantener `DEBUG=False`, hosts y claves Django/JWT en `.env`. La recuperación SMTP funcionó en una revisión anterior. Una instalación nueva requiere configurar su remitente y contraseña de aplicación. No publicar contraseñas, PEM ni tokens.

## Diagnóstico y mantenimiento

```bash
sudo journalctl -u portal-eva3 -n 80 --no-pager
sudo apache2ctl configtest
sudo systemctl status apache2 mariadb --no-pager
python manage.py flushexpiredtokens
```

Si cambia la IP pública, revisar hosts, orígenes CSRF, ServerName y URL. El despliegue registrado utiliza HTTP; HTTPS permanece sin configurar.

## Evidencias y pendientes

Se registraron 36 pruebas automatizadas y comprobaciones HTTP/JWT en EC2. Los resultados históricos están en `docs/Verificacion_HTTP_EC2.json` y `docs/Verificacion_JWT_EC2.json`. Al finalizar la última revisión de notificaciones hubo fallos de conectividad; verificar el estado antes de una demostración.

Quedan capturas visuales de AWS, SSH y Swagger para completar evidencias académicas. También debe comprobarse si permanece la categoría temporal de nombre exacto `Prueba visual de notificación 20261124`; eliminar solo tras verificar su identidad.

El contexto completo y los límites conocidos están en [CONTINUIDAD_PROYECTO.txt](docs/CONTINUIDAD_PROYECTO.txt).
