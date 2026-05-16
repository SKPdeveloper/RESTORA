from django.db import models
from django_ckeditor_5.fields import CKEditor5Field


class Estimate(models.Model):
    """Кошторис у складі заявки."""
    bid = models.OneToOneField('Bid', on_delete=models.CASCADE,
                                related_name='estimate')
    notes = CKEditor5Field(blank=True)
    revision = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"Кошторис {self.bid} (рев. {self.revision})"


class WorkCategory(models.Model):
    """Довідник категорій робіт."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name = 'Категорія робіт'
        verbose_name_plural = 'Категорії робіт'
        ordering = ['name']

    def __str__(self):
        return self.name


class WorkItem(models.Model):
    """Позиція робіт у кошторисі."""

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Заплановано'
        IN_PROGRESS = 'in_progress', 'Виконується'
        DONE_BY_MASTER = 'done_master', 'Виконано (на прийомці)'
        ACCEPTED = 'accepted', 'Прийнято'
        REWORK = 'rework', 'Потребує переробки'

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE,
                                  related_name='work_items')
    category = models.ForeignKey(WorkCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    description = models.TextField(blank=True)

    unit = models.CharField(max_length=20)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=15, choices=Status.choices,
                               default=Status.PLANNED)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_by_master_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    rework_comment = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class WorkPhotoReport(models.Model):
    """Фотозвіт по роботі."""
    work_item = models.ForeignKey(WorkItem, on_delete=models.CASCADE,
                                   related_name='photos')
    photo = models.ImageField(upload_to='works/photos/%Y/%m/')
    caption = models.CharField(max_length=255, blank=True)
    is_hidden_work = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Фото {self.work_item.name}"


class MaterialCategory(models.Model):
    """Довідник категорій матеріалів."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name = 'Категорія матеріалів'
        verbose_name_plural = 'Категорії матеріалів'
        ordering = ['name']

    def __str__(self):
        return self.name


class MaterialItem(models.Model):
    """Позиція матеріалу у кошторисі."""

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Заплановано'
        ORDERED = 'ordered', 'Замовлено'
        DELIVERED = 'delivered', 'Доставлено'
        IN_USE = 'in_use', 'У використанні'
        CONSUMED = 'consumed', 'Витрачено повністю'

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE,
                                  related_name='material_items')
    category = models.ForeignKey(MaterialCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    brand = models.CharField(max_length=200, blank=True)
    technical_spec = models.TextField(blank=True)

    unit = models.CharField(max_length=20)
    quantity_planned = models.DecimalField(max_digits=10, decimal_places=2)
    quantity_consumed = models.DecimalField(max_digits=10, decimal_places=2,
                                              default=0)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    supplier = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices,
                               default=Status.PLANNED)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class WorkMaterialUsage(models.Model):
    """Зв'язок робіт і матеріалів — скільки матеріалу пішло на яку роботу."""
    work_item = models.ForeignKey(WorkItem, on_delete=models.CASCADE,
                                   related_name='material_usages')
    material_item = models.ForeignKey(MaterialItem, on_delete=models.CASCADE,
                                       related_name='usages')
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2)
    recorded_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = [['work_item', 'material_item']]

    def __str__(self):
        return f"{self.quantity_used} {self.material_item.unit} на {self.work_item.name}"
