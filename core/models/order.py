from django.db import models
from django.conf import settings
from django_ckeditor_5.fields import CKEditor5Field


class HeritageCategory(models.Model):
    """Довідник категорій пам'яток."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name = 'Категорія пам\'ятки'
        verbose_name_plural = 'Категорії пам\'яток'
        ordering = ['name']

    def __str__(self):
        return self.name


class Order(models.Model):
    """Замовлення на реставраційні роботи."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Чернетка'
        SUBMITTED = 'submitted', 'Подано'
        IN_TENDER = 'in_tender', 'На тендері'
        ASSIGNED = 'assigned', 'Призначено майстра'
        IN_PROGRESS = 'in_progress', 'Виконується'
        COMPLETED = 'completed', 'Завершено'
        CANCELLED = 'cancelled', 'Скасовано'

    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='orders',
                                limit_choices_to={'role': 'client'})
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=255)
    description = CKEditor5Field()

    object_address = models.CharField(max_length=500)
    object_built_year = models.PositiveIntegerField(null=True, blank=True)
    heritage_category = models.ForeignKey(HeritageCategory,
                                           on_delete=models.PROTECT)
    object_area_sqm = models.DecimalField(max_digits=10, decimal_places=2,
                                           null=True, blank=True)

    budget_min = models.DecimalField(max_digits=12, decimal_places=2)
    budget_max = models.DecimalField(max_digits=12, decimal_places=2)
    deadline = models.DateField()

    status = models.CharField(max_length=15, choices=Status.choices,
                               default=Status.DRAFT)
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                 null=True, blank=True,
                                 related_name='managed_orders',
                                 limit_choices_to={'role': 'manager'})
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.code} — {self.title}"


class OrderAttachment(models.Model):
    """Вкладення до замовлення (фото 'як є')."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE,
                               related_name='attachments')
    file = models.FileField(upload_to='orders/attachments/')
    caption = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Вкладення до {self.order.code}"
