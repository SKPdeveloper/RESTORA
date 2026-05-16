from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, date
from decimal import Decimal
import random
import uuid

from core.models import (
    User, ClientProfile, MasterProfile, Specialization,
    HeritageCategory, Order, Tender, Bid, Estimate,
    WorkCategory, WorkItem, MaterialCategory, MaterialItem,
    WorkMaterialUsage, ProjectBalance, Payment, AuditLog,
)


# ─── Довідникові дані ───────────────────────────────────────────────────────

CITIES = [
    'м. Київ', 'м. Львів', 'м. Харків', 'м. Одеса', 'м. Чернівці',
    'м. Полтава', 'м. Вінниця', 'м. Ужгород', 'м. Луцьк', 'м. Кам\'янець-Подільський',
]
STREETS = [
    'вул. Хрещатик', 'вул. Соборна', 'вул. Грушевського', 'вул. Франка',
    'вул. Шевченка', 'вул. Лесі Українки', 'провулок Ковальський',
    'площа Ринок', 'вул. Замкова', 'вул. Валова',
]
ORDER_TITLES = [
    'Реставрація фасадного ліпного декору',
    'Відновлення мозаїчного підлогового покриття',
    'Реставрація вітражних вікон собору',
    'Консервація кам\'яної різьби порталу',
    'Відтворення позолочених куполів церкви',
    'Реставрація фрескового живопису інтер\'єру',
    'Відновлення дерев\'яних різьблених іконостасів',
    'Реставрація металевих огорож та решіток',
    'Відтворення покрівлі з натуральної черепиці',
    'Консолідація цегляної кладки фасаду',
    'Реставрація сецесійних керамічних оздоб',
    'Відновлення штукатурних орнаментів стелі',
    'Реставрація мармурових сходів та підвіконь',
    'Консервація настінних розписів підвалу',
    'Відтворення барокового ліпного картушу',
]
MASTER_COMPANIES = [
    'Реставраційна майстерня "Граніт"',
    'Художні реставрації "Відродження"',
    'ФОП Коваленко В.М.',
    'Реставраційне підприємство "Спадщина"',
    'ФОП Сидоренко О.П.',
    'Студія реставрації "Antiqua"',
    'ФОП Бондаренко Т.Д.',
    'Реставраційний центр "Маестро"',
    'Компанія "АртРестор"',
    'ФОП Мельник І.В.',
]
CLIENT_NAMES = [
    'Іван Петренко', 'Олена Кравченко', 'Микола Шевченко',
    'Тетяна Бондаренко', 'Василь Лисенко', 'Ірина Гончаренко',
    'Степан Мартиненко', 'Наталія Романенко',
]
WORK_DESCRIPTIONS = [
    '<p>Виконати реставрацію відповідно до технічного завдання та проєктної документації.</p>',
    '<p>Роботи виконуються з урахуванням вимог щодо збереження автентичності об\'єкта культурної спадщини.</p>',
    '<p>Усі матеріали повинні відповідати реставраційним стандартам і бути погоджені з замовником.</p>',
]


class Command(BaseCommand):
    help = 'Засів бази даних розгорнутими тестовими даними'

    def handle(self, *args, **options):
        self.stdout.write('Починаємо засів...')

        manager = self._ensure_manager()
        heritage_cats = list(HeritageCategory.objects.all())
        work_cats = list(WorkCategory.objects.all())
        material_cats = list(MaterialCategory.objects.all())
        specs = list(Specialization.objects.all())

        if not heritage_cats or not work_cats or not material_cats:
            self.stdout.write(self.style.ERROR('Спочатку запустіть seed_dictionaries'))
            return

        clients = self._create_clients()
        masters = self._create_masters(specs)

        self.stdout.write(f'  Клієнтів: {len(clients)}, Майстрів: {len(masters)}')

        order_counter = Order.objects.count()
        tender_counter = Tender.objects.count()
        pay_counter = Payment.objects.count()

        # ── Сценарій 1: завершені проєкти (4 шт.) ──────────────────────────
        for i in range(4):
            order_counter += 1
            order = self._make_order(
                clients[i % len(clients)], heritage_cats, order_counter,
                status='completed', days_ago=random.randint(90, 180)
            )
            tender_counter += 1
            tender = self._make_tender(
                order, manager, work_cats, material_cats, tender_counter,
                status='awarded', awarded_master=masters[i % len(masters)]
            )
            pay_counter = self._make_payments_completed(
                order, clients[i % len(clients)], masters[i % len(masters)],
                tender, pay_counter
            )

        # ── Сценарій 2: у виконанні (5 шт.) ───────────────────────────────
        for i in range(5):
            order_counter += 1
            order = self._make_order(
                clients[(i + 2) % len(clients)], heritage_cats, order_counter,
                status='in_progress', days_ago=random.randint(20, 60)
            )
            tender_counter += 1
            tender = self._make_tender(
                order, manager, work_cats, material_cats, tender_counter,
                status='awarded', awarded_master=masters[(i + 2) % len(masters)]
            )
            pay_counter = self._make_payments_in_progress(
                order, clients[(i + 2) % len(clients)],
                masters[(i + 2) % len(masters)], tender, pay_counter
            )

        # ── Сценарій 3: тендери відкриті (6 шт.) ──────────────────────────
        for i in range(6):
            order_counter += 1
            order = self._make_order(
                clients[i % len(clients)], heritage_cats, order_counter,
                status='in_tender', days_ago=random.randint(5, 20)
            )
            tender_counter += 1
            tender = self._make_tender(
                order, manager, work_cats, material_cats, tender_counter,
                status='open'
            )
            # 1-3 заявки від різних майстрів
            num_bids = random.randint(1, 3)
            for j in range(num_bids):
                master = masters[(i * 3 + j) % len(masters)]
                self._make_bid(tender, master, work_cats, material_cats,
                               submitted=(j < num_bids))

        # ── Сценарій 4: тендери на присудженні (3 шт.) ────────────────────
        for i in range(3):
            order_counter += 1
            order = self._make_order(
                clients[(i + 4) % len(clients)], heritage_cats, order_counter,
                status='in_tender', days_ago=random.randint(15, 30)
            )
            tender_counter += 1
            tender = self._make_tender(
                order, manager, work_cats, material_cats, tender_counter,
                status='closed'
            )
            for j in range(random.randint(2, 4)):
                master = masters[(i * 4 + j) % len(masters)]
                self._make_bid(tender, master, work_cats, material_cats, submitted=True)

        # ── Сценарій 5: подані замовлення без тендера (4 шт.) ─────────────
        for i in range(4):
            order_counter += 1
            self._make_order(
                clients[(i + 1) % len(clients)], heritage_cats, order_counter,
                status='submitted', days_ago=random.randint(1, 10)
            )

        # ── Сценарій 6: чернетки замовлень (3 шт.) ────────────────────────
        for i in range(3):
            order_counter += 1
            self._make_order(
                clients[i % len(clients)], heritage_cats, order_counter,
                status='draft', days_ago=0
            )

        total_orders = Order.objects.count()
        total_tenders = Tender.objects.count()
        total_bids = Bid.objects.count()
        total_payments = Payment.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f'Готово! Замовлень: {total_orders}, Тендерів: {total_tenders}, '
            f'Заявок: {total_bids}, Платежів: {total_payments}'
        ))

    # ── Допоміжні методи ────────────────────────────────────────────────────

    def _ensure_manager(self):
        mgr, created = User.objects.get_or_create(
            username='manager',
            defaults={'email': 'manager@restora.local', 'role': 'manager',
                      'is_verified': True, 'is_staff': True}
        )
        if created:
            mgr.set_password('manager123')
            mgr.save()
        return mgr

    def _create_clients(self):
        clients = []
        entity_types = ['individual', 'legal', 'municipal', 'individual',
                        'individual', 'legal', 'individual', 'municipal']
        for i, name in enumerate(CLIENT_NAMES):
            uname = f'client_{i+1:02d}'
            user, _ = User.objects.get_or_create(
                username=uname,
                defaults={'email': f'{uname}@restora.test', 'role': 'client',
                          'is_verified': True}
            )
            user.set_password('test1234')
            user.save()
            prof, _ = ClientProfile.objects.get_or_create(user=user)
            prof.full_name = name
            prof.entity_type = entity_types[i]
            prof.contact_phone = f'+380{random.randint(670000000, 679999999)}'
            prof.contact_email = f'{uname}@restora.test'
            prof.is_profile_complete = True
            prof.save()
            clients.append(user)
        return clients

    def _create_masters(self, specs):
        masters = []
        legal_statuses = ['fop', 'fop', 'self', 'company', 'fop',
                          'fop', 'self', 'company', 'fop', 'fop']
        for i, company in enumerate(MASTER_COMPANIES):
            uname = f'master_{i+1:02d}'
            user, _ = User.objects.get_or_create(
                username=uname,
                defaults={'email': f'{uname}@restora.test', 'role': 'master',
                          'is_verified': True}
            )
            user.set_password('test1234')
            user.save()
            prof, _ = MasterProfile.objects.get_or_create(
                user=user,
                defaults={'full_name': company, 'legal_status': legal_statuses[i]}
            )
            prof.full_name = company
            prof.legal_status = legal_statuses[i]
            prof.years_experience = random.randint(3, 25)
            prof.rating = Decimal(str(round(random.uniform(3.5, 5.0), 2)))
            prof.contact_phone = f'+380{random.randint(670000000, 679999999)}'
            prof.region = random.choice(CITIES).replace('м. ', '') + ' обл.'
            prof.is_profile_complete = True
            prof.save()
            # 2-4 спеціалізації
            chosen_specs = random.sample(specs, min(random.randint(2, 4), len(specs)))
            prof.specializations.set(chosen_specs)
            masters.append(user)
        return masters

    def _make_order(self, client, heritage_cats, counter, status, days_ago=0):
        code = f'ORD-2025-{counter:05d}'
        if Order.objects.filter(code=code).exists():
            return Order.objects.get(code=code)
        city = random.choice(CITIES)
        street = random.choice(STREETS)
        num = random.randint(1, 120)
        budget_min = Decimal(str(random.randint(30, 150) * 1000))
        budget_max = budget_min + Decimal(str(random.randint(20, 100) * 1000))
        order = Order.objects.create(
            client=client,
            code=code,
            title=random.choice(ORDER_TITLES),
            description=random.choice(WORK_DESCRIPTIONS),
            object_address=f'{city}, {street}, {num}',
            object_built_year=random.randint(1780, 1950),
            heritage_category=random.choice(heritage_cats),
            object_area_sqm=Decimal(str(random.randint(80, 2000))),
            budget_min=budget_min,
            budget_max=budget_max,
            deadline=date.today() + timedelta(days=random.randint(60, 365)),
            status=status,
        )
        return order

    def _make_tender(self, order, manager, work_cats, material_cats,
                     counter, status, awarded_master=None):
        code = f'TND-2025-{counter:05d}'
        if Tender.objects.filter(code=code).exists():
            t = Tender.objects.get(code=code)
            return t
        now = timezone.now()
        open_at = now - timedelta(days=random.randint(5, 20))
        close_at = now + timedelta(days=random.randint(3, 30))
        if status in ('awarded', 'closed'):
            close_at = now - timedelta(days=random.randint(1, 10))

        tender = Tender.objects.create(
            order=order,
            code=code,
            title=f'Тендер: {order.title}',
            tech_specification='<p>Роботи виконуються згідно з ДСТУ та методичними вказівками.</p>',
            evaluation_criteria='<p>Ціна 60%, кваліфікація 25%, терміни 15%.</p>',
            bids_open_at=open_at,
            bids_close_at=close_at,
            expected_start_date=date.today() + timedelta(days=30),
            expected_end_date=date.today() + timedelta(days=210),
            status=status,
            created_by=manager,
            blind_until_close=True,
        )

        if status == 'awarded' and awarded_master:
            bid = self._make_bid(tender, awarded_master, work_cats, material_cats,
                                 submitted=True, accepted=True)
            tender.awarded_bid = bid
            tender.save()
            order.status = 'in_progress' if order.status == 'in_progress' else order.status
            order.save()

        return tender

    def _make_bid(self, tender, master, work_cats, material_cats,
                  submitted=False, accepted=False):
        bid, created = Bid.objects.get_or_create(
            tender=tender,
            master=master,
            defaults={
                'cover_letter': '<p>Наша компанія має великий досвід у реставраційних роботах.</p>',
                'proposed_start_date': date.today() + timedelta(days=30),
                'proposed_end_date': date.today() + timedelta(days=180),
                'status': 'draft',
            }
        )
        if not created:
            return bid

        estimate, _ = Estimate.objects.get_or_create(bid=bid)

        total_works = Decimal('0')
        total_mats = Decimal('0')

        for _ in range(random.randint(3, 7)):
            qty = Decimal(str(random.randint(10, 300)))
            price = Decimal(str(random.randint(200, 2500)))
            total = qty * price
            total_works += total
            WorkItem.objects.create(
                estimate=estimate,
                category=random.choice(work_cats),
                name=self._random_work_name(),
                unit=random.choice(['м²', 'м.п.', 'шт.', 'компл.']),
                quantity=qty,
                price_per_unit=price,
                total_amount=total,
                status='planned',
            )

        for _ in range(random.randint(2, 5)):
            qty = Decimal(str(random.randint(50, 800)))
            price = Decimal(str(random.randint(30, 500)))
            total = qty * price
            total_mats += total
            MaterialItem.objects.create(
                estimate=estimate,
                category=random.choice(material_cats),
                name=self._random_material_name(),
                unit=random.choice(['кг', 'л', 'шт.', 'м²', 'уп.']),
                quantity_planned=qty,
                price_per_unit=price,
                total_amount=total,
                status='planned',
            )

        bid.total_works_amount = total_works
        bid.total_materials_amount = total_mats
        bid.total_amount = total_works + total_mats

        if submitted or accepted:
            bid.status = 'submitted'
            bid.submitted_at = timezone.now() - timedelta(days=random.randint(1, 10))
        if accepted:
            bid.status = 'accepted'

        bid.save()
        return bid

    def _make_payments_completed(self, order, client, master, tender, pay_counter):
        balance, _ = ProjectBalance.objects.get_or_create(order=order)
        deposit_amount = order.budget_max
        pay_counter += 1
        Payment.objects.get_or_create(
            code=f'PAY-2025-{pay_counter:05d}',
            defaults={
                'payment_type': 'deposit',
                'from_user': client,
                'order': order,
                'amount': deposit_amount,
                'status': 'completed',
                'description': f'Поповнення балансу {order.code}',
            }
        )
        balance.deposited = deposit_amount
        balance.paid_out = deposit_amount * Decimal('0.9')
        balance.save()

        if tender.awarded_bid:
            for work in tender.awarded_bid.estimate.work_items.all():
                work.status = 'accepted'
                work.started_at = timezone.now() - timedelta(days=60)
                work.completed_by_master_at = timezone.now() - timedelta(days=10)
                work.accepted_at = timezone.now() - timedelta(days=5)
                work.save()
                pay_counter += 1
                Payment.objects.get_or_create(
                    code=f'PAY-2025-{pay_counter:05d}',
                    defaults={
                        'payment_type': 'tranche',
                        'to_user': master,
                        'order': order,
                        'work_item': work,
                        'amount': work.total_amount,
                        'status': 'completed',
                        'description': f'Транш за роботу: {work.name}',
                    }
                )
        order.status = 'completed'
        order.save()
        return pay_counter

    def _make_payments_in_progress(self, order, client, master, tender, pay_counter):
        balance, _ = ProjectBalance.objects.get_or_create(order=order)
        deposit_amount = order.budget_max * Decimal('0.5')
        pay_counter += 1
        Payment.objects.get_or_create(
            code=f'PAY-2025-{pay_counter:05d}',
            defaults={
                'payment_type': 'deposit',
                'from_user': client,
                'order': order,
                'amount': deposit_amount,
                'status': 'completed',
                'description': f'Перший внесок {order.code}',
            }
        )
        balance.deposited = deposit_amount
        balance.save()

        if tender.awarded_bid:
            works = list(tender.awarded_bid.estimate.work_items.all())
            # Половина робіт — прийнята, інша — у процесі
            for idx, work in enumerate(works):
                if idx < len(works) // 2:
                    work.status = 'accepted'
                    work.started_at = timezone.now() - timedelta(days=30)
                    work.completed_by_master_at = timezone.now() - timedelta(days=5)
                    work.accepted_at = timezone.now() - timedelta(days=2)
                    work.save()
                    pay_counter += 1
                    Payment.objects.get_or_create(
                        code=f'PAY-2025-{pay_counter:05d}',
                        defaults={
                            'payment_type': 'tranche',
                            'to_user': master,
                            'order': order,
                            'work_item': work,
                            'amount': work.total_amount,
                            'status': 'completed',
                            'description': f'Транш: {work.name}',
                        }
                    )
                    balance.paid_out += work.total_amount
                elif idx == len(works) // 2:
                    work.status = 'done_master'
                    work.started_at = timezone.now() - timedelta(days=10)
                    work.completed_by_master_at = timezone.now() - timedelta(days=1)
                    work.save()
                else:
                    work.status = 'in_progress'
                    work.started_at = timezone.now() - timedelta(days=5)
                    work.save()
            balance.save()
        return pay_counter

    def _random_work_name(self):
        names = [
            'Демонтаж старої штукатурки', 'Нанесення вапняного тинку',
            'Ліпнина — відновлення карнизу', 'Розчищення поверхні від нашарувань',
            'Консолідація аварійних ділянок', 'Тонування реставраційних ділянок',
            'Позолочення декоративних елементів', 'Очищення кам\'яної поверхні',
            'Відновлення орнаменту розписів', 'Армування і заповнення тріщин',
            'Антисептична обробка дерева', 'Реставрація різьбленого декору',
            'Відновлення металевих кронштейнів', 'Укріплення барельєфу',
            'Нанесення захисного покриття',
        ]
        return random.choice(names)

    def _random_material_name(self):
        names = [
            'Вапняна тинькувальна суміш KEIM', 'Мінеральна фарба KEIM Granit',
            'Гідравлічне вапно NHL 3.5', 'Природний пісок річковий 0-2мм',
            'Консолідант Paraloid B72', 'Пігмент охра жовта',
            'Пігмент умбра натуральна', 'Сусальне золото 23.75 кар.',
            'Ґрунтовка мінеральна Consolid', 'Мастика реставраційна епоксидна',
            'Антисептик для дерева Osmo', 'Акрилова смола Primal',
            'Цегла реставраційна ручного формування', 'Вапняне молоко',
            'Захисний просочувач для каменю',
        ]
        return random.choice(names)
