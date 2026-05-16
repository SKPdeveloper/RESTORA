from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.core.exceptions import ValidationError
from django_ckeditor_5.fields import CKEditor5Field


class PortfolioItem(models.Model):
    """Універсальний контейнер для різних типів медіа."""

    class ItemType(models.TextChoices):
        TEXT = 'text', 'Текст / опис кейсу'
        IMAGE = 'image', 'Зображення'
        VIDEO = 'video', 'Відеофайл'
        PDF = 'pdf', 'PDF документ'
        EMBED = 'embed', 'Зовнішнє відео (YouTube/Vimeo)'
        LINK = 'link', 'Зовнішнє посилання'

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    owner = GenericForeignKey('content_type', 'object_id')

    item_type = models.CharField(max_length=10, choices=ItemType.choices)
    title = models.CharField(max_length=255)
    description = CKEditor5Field(blank=True, config_name='extends')

    text_content = models.TextField(blank=True)
    image_file = models.ImageField(upload_to='portfolio/images/', blank=True, null=True)
    video_file = models.FileField(upload_to='portfolio/videos/', blank=True, null=True)
    pdf_file = models.FileField(upload_to='portfolio/pdfs/', blank=True, null=True)
    embed_url = models.URLField(blank=True)
    external_link = models.URLField(blank=True)

    project_year = models.PositiveIntegerField(null=True, blank=True)
    project_location = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def clean(self):
        required_fields = {
            'text': 'text_content',
            'image': 'image_file',
            'video': 'video_file',
            'pdf': 'pdf_file',
            'embed': 'embed_url',
            'link': 'external_link',
        }
        field = required_fields.get(self.item_type)
        if field and not getattr(self, field):
            raise ValidationError(
                f'Для типу "{self.get_item_type_display()}" '
                f'обов\'язкове поле "{field}"'
            )

    def __str__(self):
        return f"{self.title} ({self.get_item_type_display()})"
