from django.db import migrations, models
from django.core.validators import MinValueValidator

class Migration(migrations.Migration):
    dependencies = [('gestion', '0001_initial')]
    operations = [
        migrations.AddField(model_name='funcion', name='precio', field=models.PositiveIntegerField(default=5000, validators=[MinValueValidator(1)], verbose_name='Precio por entrada (CLP)'), preserve_default=False),
        migrations.AddField(model_name='reserva', name='precio_unitario', field=models.PositiveIntegerField(default=5000, validators=[MinValueValidator(1)], verbose_name='Precio por entrada (CLP)'), preserve_default=False),
    ]
