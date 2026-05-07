from PIL import Image
import io
from django.core.files.base import ContentFile

def process_uploaded_image(image_file):
    """Process and optimize uploaded prescription image"""
    try:
        img = Image.open(image_file)
       
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
       
        # Resize if too large (max 2000px width)
        max_size = 2000
        if img.width > max_size:
            ratio = max_size / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_size, new_height), Image.Resampling.LANCZOS)
       
        # Save to buffer
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)
       
        return ContentFile(buffer.read(), name=image_file.name.replace('.png', '.jpg').replace('.PNG', '.jpg'))
    except Exception as e:
        return image_file