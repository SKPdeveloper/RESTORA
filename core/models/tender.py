from django.db import models
from django.conf import settings
from django_ckeditor_5.fields import CKEditor5Field


class Tender(models.Model):
    """Тендер, створений Менеджером на основі Замовлення."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Чернетка'
        OPEN = 'open', 'Прийом заявок'
        CLOSED_FOR_BIDS = 'closed', 'Прийом завершено'
        UNDER_REVIEW = 'review', 'На розгляді'
        AWARDED = 'awarded', 'Присуджено'
        CANCELLED = 'cancelled', 'Скасовано'
        ARCHIVED = 'archived', 'Архів'

    order = models.OneToOneField('Order', on_delete=models.PROTECT,
                                  related_name='tender')
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=255)
    tech_specification = CKEditor5Field()
    evaluation_criteria = CKEditor5Field()

    bids_open_at = models.DateTimeField()
    bids_close_at = models.DateTimeField()
    expected_start_date = models.DateField()
    expected_end_date = models.DateField()

    status = models.CharField(max_length=10, choices=Status.choices,
                               default=Status.DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name='created_tenders',
                                    limit_choices_to={'role': 'manager'})
    awarded_bid = models.OneToOneField('Bid', on_delete=models.SET_NULL,
                                        null=True, blank=True,
                                        related_name='won_tender')

    blind_until_close = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.code} — {self.title}"


class Bid(models.Model):
    """Заявка Майстра на тендер."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Чернетка'
        SUBMITTED = 'submitted', 'Подано'
        ACCEPTED = 'accepted', 'Прийнято'
        REJECTED = 'rejected', 'Відхилено'
        WITHDRAWN = 'withdrawn', 'Відкликано'

    tender = models.ForeignKey(Tender, on_delete=models.PROTECT,
                                related_name='bids')
    master = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='bids',
                                limit_choices_to={'role': 'master'})

    cover_letter = CKEditor5Field()
    proposed_start_date = models.DateField()
    proposed_end_date = models.DateField()

    total_amount = models.DecimalField(max_digits=12, decimal_places=2,
                                        default=0)
    total_works_amount = models.DecimalField(max_digits=12, decimal_places=2,
                                              default=0)
    total_materials_amount = models.DecimalField(max_digits=12,
                                                  decimal_places=2, default=0)
    reserve_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=15,
    )
    inflation_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=7,
    )
    status = models.CharField(max_length=10, choices=Status.choices,
                               default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['tender', 'master']]
        ordering = ['-created_at']

    def __str__(self):
        return f"Заявка {self.master.username} на {self.tender.code}"
