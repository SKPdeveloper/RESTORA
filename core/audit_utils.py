import logging

from core.models import AuditLog

logger = logging.getLogger(__name__)


def log_event(event, user, object_repr, request=None, **payload):
    ip = None
    if request is not None:
        ip = request.META.get('HTTP_X_FORWARDED_FOR')
        if ip:
            ip = ip.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
    try:
        AuditLog.objects.create(
            event=event,
            user=user,
            object_repr=object_repr[:255],
            payload=payload if payload else {},
            ip_address=ip,
        )
    except Exception as e:
        logger.error('AuditLog write failed for event %s: %s', event, e)
