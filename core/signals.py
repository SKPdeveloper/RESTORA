from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, ClientProfile, MasterProfile, ProjectBalance, Order


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        if instance.role == User.Role.CLIENT:
            ClientProfile.objects.get_or_create(user=instance)
        elif instance.role == User.Role.MASTER:
            MasterProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=Order)
def create_project_balance(sender, instance, created, **kwargs):
    if created:
        ProjectBalance.objects.get_or_create(order=instance)
