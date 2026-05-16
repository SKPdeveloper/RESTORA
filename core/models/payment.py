from django.db import models
from django.conf import settings


class Payment(models.Model):
    """Платіж — універсальний фінансовий рух у системі."""

    class Type(models.TextChoices):
        DEPOSIT = 'deposit', 'Поповнення балансу'
        TRANCHE = 'tranche', 'Транш виконавцю'
        COMMISSION = 'commission', 'Комісія платформи'
        REFUND = 'refund', 'Повернення'
        REVERSAL = 'reversal', 'Сторно'

    class Status(models.TextChoices):
        INITIATED = 'initiated', 'Ініційовано'
        PROCESSING = 'processing', 'В обробці'
        COMPLETED = 'completed', 'Виконано'
        FAILED = 'failed', 'Помилка'

    payment_type = models.CharField(max_length=15, choices=Type.choices)
    code = models.CharField(max_length=30, unique=True)

    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    null=True, blank=True,
                                    related_name='outgoing_payments')
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  null=True, blank=True,
                                  related_name='incoming_payments')

    order = models.ForeignKey('Order', on_delete=models.PROTECT,
                                null=True, blank=True,
                                related_name='payments')
    work_item = models.ForeignKey('WorkItem', on_delete=models.PROTECT,
                                    null=True, blank=True,
                                    related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices,
                                default=Status.INITIATED)

    simulated_gateway = models.CharField(max_length=50, default='Genome.eu')
    simulated_transaction_id = models.CharField(max_length=64, blank=True)

    initiated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    description = models.CharField(max_length=500, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-initiated_at']

    def __str__(self):
        return f"{self.code} — {self.get_payment_type_display()} ({self.amount})"


class ProjectBalance(models.Model):
    """Поточний ескроу-баланс проєкту (по Order)."""
    order = models.OneToOneField('Order', on_delete=models.CASCADE,
                                   related_name='balance')
    deposited = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_out = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    held = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    @property
    def available(self):
        return self.deposited - self.paid_out - self.held

    def __str__(self):
        return f"Баланс {self.order.code}: {self.available}"
