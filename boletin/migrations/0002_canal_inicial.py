from django.db import migrations


def crear_canal(apps, schema_editor):
    apps.get_model('boletin', 'Canal').objects.get_or_create(
        nombre='Canal de noticias', defaults={'descripcion': 'Actualidad, tecnología y las novedades del portal.'})


class Migration(migrations.Migration):
    dependencies = [('boletin', '0001_initial')]
    operations = [migrations.RunPython(crear_canal, migrations.RunPython.noop)]
