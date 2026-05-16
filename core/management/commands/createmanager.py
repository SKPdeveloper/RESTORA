from django.core.management.base import BaseCommand
from core.models import User


class Command(BaseCommand):
    help = 'Створення облікового запису менеджера'

    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, required=True)
        parser.add_argument('--password', type=str, required=True)
        parser.add_argument('--username', type=str, default=None)

    def handle(self, *args, **options):
        username = options['username'] or options['email']
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'Користувач {username} вже існує'))
            return
        user = User.objects.create_user(
            username=username,
            email=options['email'],
            password=options['password'],
            role=User.Role.MANAGER,
            is_verified=True,
            is_staff=True,
        )
        self.stdout.write(self.style.SUCCESS(f'Менеджер {user.username} створений'))
