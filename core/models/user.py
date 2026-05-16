from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Розширена модель користувача з рольовим розділенням."""

    class Role(models.TextChoices):
        CLIENT = 'client', 'Клієнт'
        MANAGER = 'manager', 'Менеджер'
        MASTER = 'master', 'Майстер'

    role = models.CharField(max_length=10, choices=Role.choices)
    phone = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
