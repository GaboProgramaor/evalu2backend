from pathlib import Path
from django.db.models.fields.files import FieldFile
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from django.core.exceptions import ValidationError

def ruta_imagen(instance, filename):
    return f'{instance._meta.app_label}/{uuid4().hex}{Path(filename).suffix.lower()}'

def validar_imagen(archivo):
    if archivo.size > 5 * 1024 * 1024:
        raise ValidationError('La imagen no puede superar los 5 MB.')
    if Path(archivo.name).suffix.lower() not in ['.jpg', '.jpeg', '.png', '.webp']:
        raise ValidationError('Selecciona una imagen JPG, PNG o WebP.')
    cerrar = isinstance(archivo, FieldFile) and archivo.closed
    try:
        archivo.seek(0)
        with Image.open(archivo) as img:
            if img.format not in ['JPEG', 'PNG', 'WEBP']:
                raise ValidationError('Selecciona una imagen JPG, PNG o WebP.')
            img.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValidationError('El archivo no es una imagen válida.') from error
    finally:
        if cerrar:
            archivo.close()
        else:
            archivo.seek(0)
