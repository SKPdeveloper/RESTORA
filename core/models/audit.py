from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    """Журнал критичних подій."""

    class Event(models.TextChoices):
        LOGIN = 'login', 'Вхід в систему'
        BID_SUBMITTED = 'bid_submit', 'Подано заявку'
        TENDER_AWARDED = 'tender_award', 'Присуджено тендер'
        WORK_ACCEPTED = 'work_accept', 'Прийнято роботу'
        WORK_REWORK = 'work_rework', 'Відправлено на переробку'
        PAYMENT_COMPLETED = 'pay_done', 'Виконано платіж'
        ESTIMATE_REVISED = 'est_revise', 'Переглянуто кошторис'

    event = models.CharField(max_length=15, choices=Event.choices)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    object_repr = models.CharField(max_length=255)
    payload = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['event']),
        ]

    def __str__(self):
        return f"{self.get_event_display()} — {self.object_repr}"
