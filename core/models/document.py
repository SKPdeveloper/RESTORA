from django.db import models
from django.conf import settings


class Document(models.Model):
    """Згенерований PDF-документ."""

    class Type(models.TextChoices):
        ESTIMATE_PDF = 'estimate', 'Кошторис'
        WORK_ACT = 'work_act', 'Акт виконаних робіт'
        HIDDEN_WORK_ACT = 'hidden_act', 'Акт прихованих робіт'
        MATERIAL_SPEC = 'material_spec', 'Специфікація матеріалів'
        PAYMENT_RECEIPT = 'receipt', 'Платіжна квитанція'
        CONTRACT = 'contract', 'Договір підряду'
        FINAL_REPORT = 'final_report', 'Підсумковий звіт по об\'єкту'

    document_type = models.CharField(max_length=15, choices=Type.choices)
    code = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=255)

    order = models.ForeignKey('Order', on_delete=models.PROTECT,
                                null=True, blank=True,
                                related_name='documents')
    tender = models.ForeignKey('Tender', on_delete=models.PROTECT,
                                 null=True, blank=True)
    bid = models.ForeignKey('Bid', on_delete=models.PROTECT,
                              null=True, blank=True)
    work_item = models.ForeignKey('WorkItem', on_delete=models.PROTECT,
                                    null=True, blank=True)
    payment = models.ForeignKey('Payment', on_delete=models.PROTECT,
                                  null=True, blank=True)

    file = models.FileField(upload_to='documents/%Y/%m/')
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                       related_name='generated_documents')
    generated_at = models.DateTimeField(auto_now_add=True)

    is_signed_by_client = models.BooleanField(default=False)
    is_signed_by_master = models.BooleanField(default=False)
    is_signed_by_manager = models.BooleanField(default=False)
    signed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-generated_at']

    def __str__(self):
        return f"{self.code} — {self.get_document_type_display()}"
