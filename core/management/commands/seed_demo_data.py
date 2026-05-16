from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from core.models import (
    User, ClientProfile, MasterProfile, Specialization,
    HeritageCategory, Order, Tender, Bid, Estimate,
    WorkCategory, WorkItem, MaterialCategory, MaterialItem,
    ProjectBalance, Payment,
)


class Command(BaseCommand):
    help = 'Створення демо-даних'

    def handle(self, *args, **options):
        # Клієнт
        client_user, _ = User.objects.get_or_create(
            username='demo_client',
            defaults={'email': 'client@demo.local', 'role': 'client', 'is_verified': True}
        )
        client_user.set_password('demo1234')
        client_user.save()
        cp, _ = ClientProfile.objects.get_or_create(user=client_user)
        cp.entity_type = 'individual'
        cp.full_name = 'Іван Петренко'
        cp.is_profile_complete = True
        cp.save()

        # Майстер
        master_user, _ = User.objects.get_or_create(
            username='demo_master',
            defaults={'email': 'master@demo.local', 'role': 'master', 'is_verified': True}
        )
        master_user.set_password('demo1234')
        master_user.save()
        mp, _ = MasterProfile.objects.get_or_create(user=master_user)
        mp.full_name = 'Реставраційна майстерня "Граніт"'
        mp.legal_status = 'fop'
        mp.is_profile_complete = True
        mp.save()
        mp.specializations.add(Specialization.objects.get(code='plaster'))

        # Замовлення
        cat = HeritageCategory.objects.first()
        order, _ = Order.objects.get_or_create(
            code='ORD-2025-00001',
            defaults={
                'client': client_user,
                'title': 'Реставрація фасаду будинку на вул. Львівській',
                'description': '<p>Повна реставрація ліпного декору фасаду.</p>',
                'object_address': 'м. Львів, вул. Львівська, 15',
                'heritage_category': cat,
                'budget_min': Decimal('50000.00'),
                'budget_max': Decimal('150000.00'),
                'deadline': timezone.now().date() + timedelta(days=180),
                'status': 'submitted',
            }
        )

        # Тендер
        tender, _ = Tender.objects.get_or_create(
            code='TND-2025-00001',
            defaults={
                'order': order,
                'title': 'Тендер на реставрацію фасаду',
                'tech_specification': '<p>Технічне завдання...</p>',
                'evaluation_criteria': '<p>Ціна, досвід, терміни.</p>',
                'bids_open_at': timezone.now(),
                'bids_close_at': timezone.now() + timedelta(days=14),
                'expected_start_date': timezone.now().date() + timedelta(days=30),
                'expected_end_date': timezone.now().date() + timedelta(days=180),
                'status': 'open',
                'created_by': User.objects.filter(role='manager').first(),
            }
        )

        # Заявка
        bid, _ = Bid.objects.get_or_create(
            tender=tender, master=master_user,
            defaults={
                'cover_letter': '<p>Готові виконати роботи якісно.</p>',
                'proposed_start_date': timezone.now().date() + timedelta(days=30),
                'proposed_end_date': timezone.now().date() + timedelta(days=150),
                'status': 'submitted',
                'submitted_at': timezone.now(),
            }
        )

        # Кошторис
        est, _ = Estimate.objects.get_or_create(bid=bid)

        wc = WorkCategory.objects.get(code='plastering')
        WorkItem.objects.get_or_create(
            estimate=est, name='Реставрація ліпнини фасаду',
            defaults={
                'category': wc,
                'unit': 'м²',
                'quantity': Decimal('120.00'),
                'price_per_unit': Decimal('850.00'),
                'total_amount': Decimal('102000.00'),
            }
        )

        mc = MaterialCategory.objects.get(code='lime')
        MaterialItem.objects.get_or_create(
            estimate=est, name='Вапняна тинькувальна суміш',
            defaults={
                'category': mc,
                'brand': 'KEIM',
                'unit': 'кг',
                'quantity_planned': Decimal('500.00'),
                'price_per_unit': Decimal('45.00'),
                'total_amount': Decimal('22500.00'),
            }
        )

        bid.total_works_amount = Decimal('102000.00')
        bid.total_materials_amount = Decimal('22500.00')
        bid.total_amount = Decimal('124500.00')
        bid.save()

        # Баланс і платіж
        balance, _ = ProjectBalance.objects.get_or_create(order=order)
        Payment.objects.get_or_create(
            code='PAY-2025-00001',
            defaults={
                'payment_type': 'deposit',
                'from_user': client_user,
                'order': order,
                'amount': Decimal('124500.00'),
                'status': 'completed',
                'description': f'Поповнення балансу проєкту {order.code}',
            }
        )
        balance.deposited = Decimal('124500.00')
        balance.save()

        self.stdout.write(self.style.SUCCESS('Демо-дані створені'))
