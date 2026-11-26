from django.db import migrations, models
import gestion.imagenes
class Migration(migrations.Migration):
    dependencies = [('noticias', '0001_initial')]
    operations = [migrations.AddField(model_name='noticia', name='archivo_imagen', field=models.ImageField(blank=True, upload_to=gestion.imagenes.ruta_imagen, validators=[gestion.imagenes.validar_imagen], verbose_name='Imagen desde el computador', help_text='JPG, PNG o WebP. Máximo 5 MB.'))]
