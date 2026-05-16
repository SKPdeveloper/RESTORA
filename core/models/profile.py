from django.db import models
from django.conf import settings
from django_ckeditor_5.fields import CKEditor5Field


class ClientProfile(models.Model):
    """Профіль клієнта — замовника робіт."""

    class EntityType(models.TextChoices):
        INDIVIDUAL = 'individual', 'Фізична особа'
        LEGAL = 'legal', 'Юридична особа'
        MUNICIPAL = 'municipal', 'Муніципальна установа'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name='client_profile')
    entity_type = models.CharField(max_length=15, choices=EntityType.choices)

    full_name = models.CharField(max_length=255, blank=True)
    passport_series = models.CharField(max_length=10, blank=True)
    passport_number = models.CharField(max_length=20, blank=True)
    inn = models.CharField(max_length=12, blank=True)

    company_name = models.CharField(max_length=255, blank=True)
    edrpou = models.CharField(max_length=10, blank=True)
    legal_address = models.CharField(max_length=500, blank=True)
    director_name = models.CharField(max_length=255, blank=True)

    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)

    bio = CKEditor5Field(blank=True, config_name='extends')
    is_profile_complete = models.BooleanField(default=False)

    def __str__(self):
        return f"Профіль клієнта: {self.user.username}"


class MasterProfile(models.Model):
    """Профіль майстра — виконавця робіт."""

    class LegalStatus(models.TextChoices):
        FOP = 'fop', 'ФОП'
        SELF_EMPLOYED = 'self', 'Самозайнята особа'
        COMPANY = 'company', 'Юридична особа'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name='master_profile')
    full_name = models.CharField(max_length=255)
    inn = models.CharField(max_length=12, blank=True)

    legal_status = models.CharField(max_length=10, choices=LegalStatus.choices)
    company_name = models.CharField(max_length=255, blank=True)
    edrpou = models.CharField(max_length=10, blank=True)

    specializations = models.ManyToManyField('Specialization', related_name='masters')
    years_experience = models.PositiveIntegerField(default=0)
    bio = CKEditor5Field(config_name='extends')
    contact_phone = models.CharField(max_length=20, blank=True)
    region = models.CharField(max_length=100, blank=True)

    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    completed_projects_count = models.PositiveIntegerField(default=0)
    is_profile_complete = models.BooleanField(default=False)

    def __str__(self):
        return f"Профіль майстра: {self.full_name}"


class Specialization(models.Model):
    """Довідник спеціалізацій майстра."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=200)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
