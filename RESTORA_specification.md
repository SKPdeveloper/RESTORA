# RESTORA

## Інформаційна система обліку матеріалів і робіт у проєктах реставрації будівель

**Технічна специфікація · версія 1.0**

---

## 0. Резюме

RESTORA — веб-платформа для управління проєктами реставрації архітектурних об'єктів, що зв'язує трьох учасників ринку: замовника робіт (Клієнт — власник пам'ятки, забудовник, ОСББ, муніципалітет), оператора платформи (Менеджер) і виконавця (Майстер — реставратор-підрядник). Система реалізує повний цикл: замовлення → тендер → подача кошторисів → виконання → облік матеріалів і робіт → звітність → платежі.

Платформа орієнтована на специфіку реставраційних робіт: декомпозиція об'єкта на ділянки (фасад, інтер'єр, ліпнина, покрівля), позиційний кошторис із розділенням на роботу і матеріали, контроль витрат матеріалів у динаміці, фіксація прихованих робіт фотофіксацією, генерація закривних документів (акти, чеки, кошториси) у PDF з підтримкою кирилиці.

**Стек:** Django 5.0 LTS, SQLite, Bootstrap 5 + Tabler UI Kit, ReportLab + DejaVu Sans, CKEditor 5, django-storages.

**Естетика:** корпоративний індустріальний стиль — сталь, бетон, скло. Темно-сіра палітра з акцентами оксидованої міді, монолітні картки без зайвих радіусів, типографіка з характером (Inter для UI, JetBrains Mono для цифр і кодів).

---

## 1. Бізнес-контекст і обґрунтування

### 1.1. Проблематика галузі

Реставрація будівель — ніша на перетині будівництва, мистецтвознавства і пам'яткоохоронного законодавства. Особливості, які відрізняють її від звичайного будівельного підряду і визначають вимоги до ІС:

- **Унікальність робіт.** Кожен об'єкт — окремий випадок. Типові кошториси з ДБН не покривають специфіку (наприклад, відновлення штукатурки за технологією XIX століття або демонтаж пізніших шарів фарби). Кошторис будується позиційно, "знизу вгору".
- **Прихованість дефектів.** Реальний обсяг робіт стає зрозумілим тільки після розкриття конструкцій. Система має підтримувати ревізії кошторису з історією змін.
- **Контроль матеріалів.** Реставраційні матеріали (вапняна тинькувальна суміш, мінеральні фарби Keim, патина для металу) — дорогі і фіксовано постачаються. Облік за обсягом і фактичним витрачанням обов'язковий.
- **Документообіг.** Кожен крок повинен мати паперовий слід — акт прихованих робіт, акт виконаних робіт, специфікація матеріалів. Усе кирилицею, з можливістю друку.
- **Багатоучасні переговори.** Один замовник, кілька претендентів-майстрів, посередник-менеджер. Тендерна процедура з прозорістю ставок — обов'язкова.

### 1.2. Виправдання архітектурних рішень

| Рішення | Альтернатива | Чому так |
|---|---|---|
| Django + шаблони | Django REST + React SPA | Серверний рендеринг швидший у розробці, дешевший у супроводі, SEO-дружній. SPA для трьох ролей з документоцентричним UI — overengineering. |
| SQLite | PostgreSQL | До 50 одночасних користувачів і 10 ГБ даних SQLite дає еквівалентну продуктивність при нульових витратах на адміністрування. Міграція на PostgreSQL — питання `DATABASES` у `settings.py`. |
| Tabler UI | Bootstrap "з нуля" | Tabler — production-ready дашборд-кит на Bootstrap 5, з готовими паттернами для CRM/ERP. Економить 80% часу на верстку службових екранів. |
| ReportLab | WeasyPrint, xhtml2pdf | ReportLab — стандарт індустрії для генерації PDF з програмного коду. Прямий контроль над макетом, надійна підтримка TTF-шрифтів (DejaVu Sans для кирилиці), не потребує системних бібліотек GTK. |
| CKEditor 5 | TinyMCE, Quill | Безкоштовна Community-версія, добра інтеграція з Django через `django-ckeditor-5`, підтримує медіа-вставки, прийнятна локалізація. |
| Симуляція платежів | Stripe / LiqPay sandbox | Для академічного/MVP-проєкту реальна інтеграція додає узгодження KYC, webhook-інфраструктуру і CI/CD-секрети без додаткової бізнес-цінності. Симуляція покриває всі сценарії UI/UX. |

---

## 2. Ролі та модель доступу

### 2.1. Учасники системи

**Менеджер (Manager)** — оператор платформи. Створюється автоматично на етапі ініціалізації БД (команда `python manage.py createmanager`). Кілька менеджерів допускаються; роль не реєструється через публічну форму. Менеджер має доступ до всіх об'єктів системи; його видимість обмежена тільки явною фільтрацією у в'юшках "мої проєкти" (де менеджер призначений координатором).

**Клієнт (Client)** — замовник реставраційних робіт. Самостійна реєстрація через публічну форму з підтвердженням email. Обов'язково заповнює профіль (юридична інформація — для юросіб, паспортні дані — для фізосіб) перед створенням першого замовлення. Має портфоліо об'єктів (попередні роботи на пам'ятках, фотографії "до/після", сертифікати власника).

**Майстер (Master)** — підрядник, реставратор. Самостійна реєстрація з модерацією: після заповнення профілю і портфоліо акаунт ставиться в чергу на верифікацію Менеджером, до підтвердження не може брати участь у тендерах. Портфоліо для Майстра критичне — на ньому базується вибір переможця тендеру.

### 2.2. Матриця доступу

Скорочення: `C` — Create, `R` — Read, `U` — Update, `D` — Delete, `—` — без доступу, `R*` — читання тільки своїх записів, `R+` — читання всіх записів у тендерах, де бере участь.

| Сутність | Клієнт | Менеджер | Майстер |
|---|---|---|---|
| Власний профіль | CRUD | R (всіх) | CRUD |
| Профіль Клієнта (чужий) | — | R | R+ (замовника свого тендеру) |
| Профіль Майстра (чужий) | R (учасників своїх тендерів) | RU | R |
| Замовлення (Order) | CRUD (свої) | RU (всі) | R+ (з прийнятим тендером) |
| Тендер (Tender) | R (на основі своїх Order) | CRUD | R (всі активні) + R* (свої заявки) |
| Заявка (Bid) | R (на свої тендери після закриття) | R | CRUD (свої, до закриття тендеру) |
| Кошторис (Estimate) | R (прийнятий по своєму проєкту) | RU | CRUD (свій, у складі своєї Bid) |
| Робота (WorkItem) | RU (зміна статусу приймання) | RU | RU (зміна статусу виконання) |
| Матеріал (MaterialItem) | R | RU | RU (фіксація витрачання) |
| Платіж (Payment) | C (поповнення), R* | RU (всі) | R* |
| Документи (Document) | R* | CR | R* |
| Звіти | — | R | — |

### 2.3. Ключові інваріанти

- Майстер бачить тендер у списку активних, тільки якщо тендер у статусі `OPEN` і Майстер верифікований.
- Клієнт не бачить ставок (сум) у заявках до закриття тендеру — тільки факт подачі і профіль учасника. Принцип "сліпого тендеру" виключає змову.
- Менеджер бачить ставки одразу — він курує процес.
- Зміна статусу роботи "виконано" Майстром не закриває роботу — потрібне підтвердження Клієнта ("прийнято"). До підтвердження сума не списується з ескроу-балансу проєкту.
- Платежі ніколи не видаляються (`D` відсутня в матриці). Сторнування — окремий тип Payment з негативною сумою.

---

## 3. Потік даних і життєвий цикл сутностей

### 3.1. Сценарій end-to-end

```
[Клієнт]                [Менеджер]               [Майстер]
   |                        |                       |
   | Реєстрація             | (вже існує)           | Реєстрація
   | Заповнення профілю     |                       | Заповнення профілю
   |                        |                       | Заповнення портфоліо
   |                        |                       | Очікування верифікації
   |                        | <----------- Верифікація Майстра
   |                        |                       |
   | Створення Order        |                       |
   | (об'єкт, бюджет,       |                       |
   |  дедлайн, опис,        |                       |
   |  фото "як є")          |                       |
   |                        |                       |
   |                        | Розгляд Order         |
   |                        | Створення Tender      |
   |                        | (ТЗ, критерії,        |
   |                        |  дедлайн заявок)      |
   |                        | Публікація Tender     |
   |                        |                       |
   |                        |                       | Перегляд тендерів
   |                        |                       | Створення Bid
   |                        |                       | Формування Estimate
   |                        |                       |   - WorkItem
   |                        |                       |   - MaterialItem
   |                        |                       | Подача Bid
   |                        |                       |
   |                        | Закриття приймання    |
   |                        | Аналіз заявок         |
   |                        | Вибір переможця       |
   |                        |                       |
   | Поповнення балансу     |                       |
   | проєкту (ескроу)       |                       |
   |                        |                       |
   |                        |                       | Старт робіт
   |                        |                       | Зміна статусів
   |                        |                       |   WorkItem (in_progress
   |                        |                       |   → done)
   |                        |                       | Фіксація витрачання
   |                        |                       |   MaterialItem
   |                        |                       | Завантаження фотозвітів
   |                        |                       |
   | Приймання робіт        |                       |
   | (accepted / rework)    |                       |
   |                        |                       |
   |                        | Транш Майстру         |
   |                        | (за кожну прийняту    |
   |                        |  роботу)              |
   |                        |                       |
   |                        | Закриття проєкту      |
   |                        | Генерація актів       |
   |                        | Виставлення комісії   |
   |                        |                       |
   | Підписання акту        |                       | Підписання акту
   |                        |                       |
   |                        | Звіт по проєкту       |
```

### 3.2. Статусні машини

**Order:** `DRAFT → SUBMITTED → IN_TENDER → ASSIGNED → IN_PROGRESS → COMPLETED` (з гілкою `→ CANCELLED`)

**Tender:** `DRAFT → OPEN → CLOSED_FOR_BIDS → UNDER_REVIEW → AWARDED → ARCHIVED` (з гілкою `→ CANCELLED`)

**Bid:** `DRAFT → SUBMITTED → ACCEPTED` (з гілками `→ REJECTED`, `→ WITHDRAWN`)

**WorkItem:** `PLANNED → IN_PROGRESS → DONE_BY_MASTER → ACCEPTED` (з циклом `→ REWORK → IN_PROGRESS`)

**MaterialItem:** `PLANNED → ORDERED → DELIVERED → IN_USE → CONSUMED`

**Payment:** `INITIATED → PROCESSING → COMPLETED` (з гілкою `→ FAILED` — для симуляції відмов, ~5%)

---

## 4. Модель даних

Усі моделі — у застосунку `core`.

### 4.1. Користувачі та профілі

```python
# core/models/user.py

class User(AbstractUser):
    """Розширена модель користувача з рольовим розділенням."""

    class Role(models.TextChoices):
        CLIENT = 'client', 'Клієнт'
        MANAGER = 'manager', 'Менеджер'
        MASTER = 'master', 'Майстер'

    role = models.CharField(max_length=10, choices=Role.choices)
    phone = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)  # для Майстра
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ClientProfile(models.Model):
    """Профіль клієнта — замовника робіт."""

    class EntityType(models.TextChoices):
        INDIVIDUAL = 'individual', 'Фізична особа'
        LEGAL = 'legal', 'Юридична особа'
        MUNICIPAL = 'municipal', 'Муніципальна установа'

    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                 related_name='client_profile')
    entity_type = models.CharField(max_length=15, choices=EntityType.choices)

    # Для фізособи
    full_name = models.CharField(max_length=255, blank=True)
    passport_series = models.CharField(max_length=10, blank=True)
    passport_number = models.CharField(max_length=20, blank=True)
    inn = models.CharField(max_length=12, blank=True)  # ІПН

    # Для юрособи
    company_name = models.CharField(max_length=255, blank=True)
    edrpou = models.CharField(max_length=10, blank=True)  # ЄДРПОУ
    legal_address = models.CharField(max_length=500, blank=True)
    director_name = models.CharField(max_length=255, blank=True)

    # Контакти
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)

    bio = CKEditor5Field(blank=True, config_name='extends')
    is_profile_complete = models.BooleanField(default=False)


class MasterProfile(models.Model):
    """Профіль майстра — виконавця робіт."""

    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                 related_name='master_profile')
    full_name = models.CharField(max_length=255)
    inn = models.CharField(max_length=12, blank=True)

    class LegalStatus(models.TextChoices):
        FOP = 'fop', 'ФОП'
        SELF_EMPLOYED = 'self', 'Самозайнята особа'
        COMPANY = 'company', 'Юридична особа'

    legal_status = models.CharField(max_length=10, choices=LegalStatus.choices)
    company_name = models.CharField(max_length=255, blank=True)
    edrpou = models.CharField(max_length=10, blank=True)

    specializations = models.ManyToManyField('Specialization',
                                              related_name='masters')
    years_experience = models.PositiveIntegerField(default=0)
    bio = CKEditor5Field(config_name='extends')
    contact_phone = models.CharField(max_length=20, blank=True)
    region = models.CharField(max_length=100, blank=True)

    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    completed_projects_count = models.PositiveIntegerField(default=0)
    is_profile_complete = models.BooleanField(default=False)


class Specialization(models.Model):
    """Довідник спеціалізацій майстра."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=200)
    # 'plaster' — Тинькувальні роботи
    # 'molding' — Ліпнина та декор
    # 'painting' — Реставраційний живопис
    # 'metal' — Реставрація металу
    # 'wood' — Реставрація дерева
    # 'stone' — Реставрація каменю
    # 'roof' — Покрівельні роботи
    # 'gilding' — Позолотні роботи
```

### 4.2. Портфоліо

Поліморфне через GenericForeignKey — один список різнотипних елементів, рендер на фронті за `item_type`.

```python
class PortfolioItem(models.Model):
    """Універсальний контейнер для різних типів медіа."""

    class ItemType(models.TextChoices):
        TEXT = 'text', 'Текст / опис кейсу'
        IMAGE = 'image', 'Зображення'
        VIDEO = 'video', 'Відеофайл'
        PDF = 'pdf', 'PDF документ'
        EMBED = 'embed', 'Зовнішнє відео (YouTube/Vimeo)'
        LINK = 'link', 'Зовнішнє посилання'

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    owner = GenericForeignKey('content_type', 'object_id')

    item_type = models.CharField(max_length=10, choices=ItemType.choices)
    title = models.CharField(max_length=255)
    description = CKEditor5Field(blank=True, config_name='extends')

    text_content = models.TextField(blank=True)
    image_file = models.ImageField(upload_to='portfolio/images/',
                                    blank=True, null=True)
    video_file = models.FileField(upload_to='portfolio/videos/',
                                   blank=True, null=True)
    pdf_file = models.FileField(upload_to='portfolio/pdfs/',
                                 blank=True, null=True)
    embed_url = models.URLField(blank=True)
    external_link = models.URLField(blank=True)

    project_year = models.PositiveIntegerField(null=True, blank=True)
    project_location = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """Валідація: для кожного item_type заповнено відповідне поле."""
        required_fields = {
            'text': 'text_content',
            'image': 'image_file',
            'video': 'video_file',
            'pdf': 'pdf_file',
            'embed': 'embed_url',
            'link': 'external_link',
        }
        field = required_fields[self.item_type]
        if not getattr(self, field):
            raise ValidationError(
                f'Для типу "{self.get_item_type_display()}" '
                f'обов\'язкове поле "{field}"'
            )
```

### 4.3. Замовлення і тендер

```python
class HeritageCategory(models.Model):
    """Довідник категорій пам'яток."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)
    # 'national', 'local', 'newly', 'not_listed'


class Order(models.Model):
    """Замовлення на реставраційні роботи."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Чернетка'
        SUBMITTED = 'submitted', 'Подано'
        IN_TENDER = 'in_tender', 'На тендері'
        ASSIGNED = 'assigned', 'Призначено майстра'
        IN_PROGRESS = 'in_progress', 'Виконується'
        COMPLETED = 'completed', 'Завершено'
        CANCELLED = 'cancelled', 'Скасовано'

    client = models.ForeignKey(User, on_delete=models.PROTECT,
                                related_name='orders',
                                limit_choices_to={'role': 'client'})
    code = models.CharField(max_length=20, unique=True)
    # ORD-2025-00042

    title = models.CharField(max_length=255)
    description = CKEditor5Field()

    object_address = models.CharField(max_length=500)
    object_built_year = models.PositiveIntegerField(null=True, blank=True)
    heritage_category = models.ForeignKey(HeritageCategory,
                                           on_delete=models.PROTECT)
    object_area_sqm = models.DecimalField(max_digits=10, decimal_places=2,
                                           null=True, blank=True)

    budget_min = models.DecimalField(max_digits=12, decimal_places=2)
    budget_max = models.DecimalField(max_digits=12, decimal_places=2)
    deadline = models.DateField()

    status = models.CharField(max_length=15, choices=Status.choices,
                               default=Status.DRAFT)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL,
                                 null=True, blank=True,
                                 related_name='managed_orders',
                                 limit_choices_to={'role': 'manager'})
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class OrderAttachment(models.Model):
    """Вкладення до замовлення (фото 'як є')."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE,
                               related_name='attachments')
    file = models.FileField(upload_to='orders/attachments/')
    caption = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)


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

    order = models.OneToOneField(Order, on_delete=models.PROTECT,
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
    created_by = models.ForeignKey(User, on_delete=models.PROTECT,
                                    related_name='created_tenders',
                                    limit_choices_to={'role': 'manager'})
    awarded_bid = models.OneToOneField('Bid', on_delete=models.SET_NULL,
                                        null=True, blank=True,
                                        related_name='won_tender')

    blind_until_close = models.BooleanField(default=True)
    # Сліпий тендер: Клієнт не бачить сум до закриття
    created_at = models.DateTimeField(auto_now_add=True)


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
    master = models.ForeignKey(User, on_delete=models.PROTECT,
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
    status = models.CharField(max_length=10, choices=Status.choices,
                               default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['tender', 'master']]
```

### 4.4. Кошторис

```python
class Estimate(models.Model):
    """Кошторис у складі заявки."""
    bid = models.OneToOneField(Bid, on_delete=models.CASCADE,
                                related_name='estimate')
    notes = CKEditor5Field(blank=True)
    revision = models.PositiveIntegerField(default=1)
    # При присудженні тендеру заморожується. Зміни (приховані роботи)
    # — нова ревізія, погоджується Менеджером і Клієнтом.


class WorkCategory(models.Model):
    """Довідник категорій робіт."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)
    # demolition, plastering, painting, molding_resto, metal_resto,
    # wood_resto, gilding, cleaning, consolidation, hidden


class WorkItem(models.Model):
    """Позиція робіт у кошторисі."""

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Заплановано'
        IN_PROGRESS = 'in_progress', 'Виконується'
        DONE_BY_MASTER = 'done_master', 'Виконано (на прийомці)'
        ACCEPTED = 'accepted', 'Прийнято'
        REWORK = 'rework', 'Потребує переробки'

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE,
                                  related_name='work_items')
    category = models.ForeignKey(WorkCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    description = models.TextField(blank=True)

    unit = models.CharField(max_length=20)
    # м², м³, м.п., шт, год
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=15, choices=Status.choices,
                               default=Status.PLANNED)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_by_master_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    rework_comment = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)


class WorkPhotoReport(models.Model):
    """Фотозвіт по роботі."""
    work_item = models.ForeignKey(WorkItem, on_delete=models.CASCADE,
                                   related_name='photos')
    photo = models.ImageField(upload_to='works/photos/%Y/%m/')
    caption = models.CharField(max_length=255, blank=True)
    is_hidden_work = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class MaterialCategory(models.Model):
    """Довідник категорій матеріалів."""
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=255)
    # lime, pigment, paint_mineral, consolidant, gilding_mat, тощо


class MaterialItem(models.Model):
    """Позиція матеріалу у кошторисі."""

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Заплановано'
        ORDERED = 'ordered', 'Замовлено'
        DELIVERED = 'delivered', 'Доставлено'
        IN_USE = 'in_use', 'У використанні'
        CONSUMED = 'consumed', 'Витрачено повністю'

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE,
                                  related_name='material_items')
    category = models.ForeignKey(MaterialCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    brand = models.CharField(max_length=200, blank=True)
    # KEIM, Remmers, Beeck
    technical_spec = models.TextField(blank=True)

    unit = models.CharField(max_length=20)
    # кг, л, м², шт, упак
    quantity_planned = models.DecimalField(max_digits=10, decimal_places=2)
    quantity_consumed = models.DecimalField(max_digits=10, decimal_places=2,
                                              default=0)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    supplier = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices,
                               default=Status.PLANNED)
    order = models.PositiveIntegerField(default=0)


class WorkMaterialUsage(models.Model):
    """Зв'язок робіт і матеріалів — скільки матеріалу пішло на яку роботу."""
    work_item = models.ForeignKey(WorkItem, on_delete=models.CASCADE,
                                   related_name='material_usages')
    material_item = models.ForeignKey(MaterialItem, on_delete=models.CASCADE,
                                       related_name='usages')
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2)
    recorded_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = [['work_item', 'material_item']]
```

### 4.5. Платежі та фінанси

```python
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

    from_user = models.ForeignKey(User, on_delete=models.PROTECT,
                                    null=True, blank=True,
                                    related_name='outgoing_payments')
    to_user = models.ForeignKey(User, on_delete=models.PROTECT,
                                  null=True, blank=True,
                                  related_name='incoming_payments')

    order = models.ForeignKey(Order, on_delete=models.PROTECT,
                                null=True, blank=True,
                                related_name='payments')
    work_item = models.ForeignKey(WorkItem, on_delete=models.PROTECT,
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


class ProjectBalance(models.Model):
    """Поточний ескроу-баланс проєкту (по Order)."""
    order = models.OneToOneField(Order, on_delete=models.CASCADE,
                                   related_name='balance')
    deposited = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_out = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    held = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    @property
    def available(self):
        return self.deposited - self.paid_out - self.held
```

### 4.6. Документи

```python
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

    order = models.ForeignKey(Order, on_delete=models.PROTECT,
                                null=True, blank=True,
                                related_name='documents')
    tender = models.ForeignKey(Tender, on_delete=models.PROTECT,
                                 null=True, blank=True)
    bid = models.ForeignKey(Bid, on_delete=models.PROTECT,
                              null=True, blank=True)
    work_item = models.ForeignKey(WorkItem, on_delete=models.PROTECT,
                                    null=True, blank=True)
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT,
                                  null=True, blank=True)

    file = models.FileField(upload_to='documents/%Y/%m/')
    generated_by = models.ForeignKey(User, on_delete=models.PROTECT,
                                       related_name='generated_documents')
    generated_at = models.DateTimeField(auto_now_add=True)

    is_signed_by_client = models.BooleanField(default=False)
    is_signed_by_master = models.BooleanField(default=False)
    is_signed_by_manager = models.BooleanField(default=False)
    signed_at = models.DateTimeField(null=True, blank=True)
```

### 4.7. Аудит

```python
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
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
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
```

---

## 5. Архітектура застосунку

### 5.1. Структура проєкту

```
restora/
├── manage.py
├── requirements.txt
├── .env.example
│
├── restora/
│   ├── settings/{base,dev,prod}.py
│   ├── urls.py, wsgi.py, asgi.py
│
├── core/                          # Базові моделі, мікси, утиліти
│   ├── models/
│   │   ├── user.py, profile.py, portfolio.py
│   │   ├── order.py, tender.py, bid.py
│   │   ├── estimate.py, payment.py, document.py, audit.py
│   ├── permissions.py, mixins.py, signals.py, admin.py
│   └── management/commands/
│       ├── createmanager.py
│       ├── seed_dictionaries.py
│       └── seed_demo_data.py
│
├── accounts/                      # Реєстрація, профілі, портфоліо
├── orders/                        # CRUD замовлень для Клієнта
├── tenders/                       # Тендери, заявки
├── estimates/                     # Кошториси, роботи, матеріали
├── payments/                      # Симуляція платежів
├── documents/                     # Генерація PDF
│   └── generators/
│       ├── base.py
│       ├── estimate.py, work_act.py, hidden_work_act.py
│       ├── material_spec.py, receipt.py, contract.py, final_report.py
├── reports/                       # Аналітичні звіти для Менеджера
├── dashboard/                     # Корпоративний дашборд (Tabler)
│
├── static/
│   ├── tabler/
│   ├── css/restora.css            # Індустріальний скін поверх Tabler
│   ├── js/restora.js
│   └── fonts/
│       ├── DejaVuSans.ttf
│       ├── DejaVuSans-Bold.ttf
│       └── DejaVuSans-Oblique.ttf
│
├── media/
└── templates/
```

### 5.2. Permissions

```python
# core/permissions.py

class RoleRequiredMixin(LoginRequiredMixin):
    """Базовий міксин — вимагає певну роль."""
    required_role = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.role != self.required_role:
            raise PermissionDenied(
                f'Доступ дозволено лише для ролі: '
                f'{User.Role(self.required_role).label}'
            )
        return super().dispatch(request, *args, **kwargs)


class ClientRequiredMixin(RoleRequiredMixin):
    required_role = User.Role.CLIENT


class ManagerRequiredMixin(RoleRequiredMixin):
    required_role = User.Role.MANAGER


class MasterRequiredMixin(RoleRequiredMixin):
    required_role = User.Role.MASTER


class VerifiedMasterRequiredMixin(MasterRequiredMixin):
    """Для дій, що потребують верифікованого Майстра."""

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        if not request.user.is_verified:
            messages.warning(request,
                'Ваш профіль очікує верифікації менеджером.')
            return redirect('master_home')
        return response
```

### 5.3. Сервісний шар платежів

```python
# payments/services.py

class PaymentSimulator:
    """Симуляція платіжного шлюзу."""

    GATEWAY_NAME = 'Genome.eu'
    FAILURE_RATE = 0.05  # 5% симульованих відмов

    @staticmethod
    @transaction.atomic
    def deposit(client: User, order: Order, amount: Decimal) -> Payment:
        """Поповнення ескроу-балансу проєкту клієнтом."""
        payment = Payment.objects.create(
            payment_type=Payment.Type.DEPOSIT,
            code=PaymentCodeGenerator.next(),
            from_user=client,
            order=order,
            amount=amount,
            description=f'Поповнення балансу проєкту {order.code}'
        )
        PaymentSimulator._process(payment)
        if payment.status == Payment.Status.COMPLETED:
            balance, _ = ProjectBalance.objects.get_or_create(order=order)
            balance.deposited = F('deposited') + amount
            balance.save()
        return payment

    @staticmethod
    @transaction.atomic
    def pay_tranche(work_item: WorkItem, manager: User) -> Payment:
        """Виплата траншу майстру за прийняту роботу."""
        if work_item.status != WorkItem.Status.ACCEPTED:
            raise BusinessRuleError(
                'Транш можливий лише по прийнятих роботах')

        order = work_item.estimate.bid.tender.order
        balance = order.balance
        if balance.available < work_item.total_amount:
            raise InsufficientFundsError(
                f'Недостатньо коштів. Доступно: {balance.available}, '
                f'потрібно: {work_item.total_amount}'
            )

        master = work_item.estimate.bid.master
        payment = Payment.objects.create(
            payment_type=Payment.Type.TRANCHE,
            code=PaymentCodeGenerator.next(),
            to_user=master,
            order=order,
            work_item=work_item,
            amount=work_item.total_amount,
            description=f'Транш за роботу: {work_item.name}'
        )
        PaymentSimulator._process(payment)
        if payment.status == Payment.Status.COMPLETED:
            balance.paid_out = F('paid_out') + work_item.total_amount
            balance.save()
        return payment

    @staticmethod
    def _process(payment: Payment):
        """Емуляція обробки шлюзом."""
        payment.status = Payment.Status.PROCESSING
        payment.simulated_transaction_id = uuid.uuid4().hex
        payment.save()

        if random.random() < PaymentSimulator.FAILURE_RATE:
            payment.status = Payment.Status.FAILED
            payment.metadata = {'error': 'Simulated gateway timeout'}
        else:
            payment.status = Payment.Status.COMPLETED
            payment.completed_at = timezone.now()
        payment.save()
```

### 5.4. Генерація PDF з кирилицею

```python
# documents/generators/base.py

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle)
from reportlab.lib.units import mm
from reportlab.lib import colors

FONT_PATH = settings.BASE_DIR / 'static' / 'fonts'
pdfmetrics.registerFont(TTFont('DejaVu', str(FONT_PATH / 'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuBold',
                                str(FONT_PATH / 'DejaVuSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuOblique',
                                str(FONT_PATH / 'DejaVuSans-Oblique.ttf')))


# Корпоративна палітра (індустріальна)
CONCRETE = colors.HexColor('#2B2B2E')
STEEL = colors.HexColor('#5C636B')
GLASS = colors.HexColor('#E8ECEF')
COPPER = colors.HexColor('#B87333')
WHITE = colors.HexColor('#FFFFFF')


class PDFBuilder:
    """Базовий клас генератора PDF з кириличним шрифтом."""

    def __init__(self, filename: str):
        self.filename = filename
        self.buffer = io.BytesIO()
        self.doc = SimpleDocTemplate(
            self.buffer, pagesize=A4,
            topMargin=20*mm, bottomMargin=20*mm,
            leftMargin=18*mm, rightMargin=18*mm,
            title=filename,
        )
        self.story = []
        self.styles = self._build_styles()

    def _build_styles(self):
        return {
            'h1': ParagraphStyle('h1', fontName='DejaVuBold', fontSize=18,
                                  textColor=CONCRETE, spaceAfter=10),
            'h2': ParagraphStyle('h2', fontName='DejaVuBold', fontSize=13,
                                  textColor=STEEL, spaceAfter=6),
            'body': ParagraphStyle('body', fontName='DejaVu', fontSize=10,
                                    leading=14, textColor=CONCRETE),
            'small': ParagraphStyle('small', fontName='DejaVu', fontSize=8,
                                     leading=10, textColor=STEEL),
            'accent': ParagraphStyle('accent', fontName='DejaVuBold',
                                      fontSize=10, textColor=COPPER),
        }

    def grid_table(self, headers: list, rows: list[list], col_widths=None):
        data = [[Paragraph(h, self.styles['small']) for h in headers]]
        for row in rows:
            data.append([Paragraph(str(cell), self.styles['body'])
                          for cell in row])
        t = Table(data, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), CONCRETE),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'DejaVuBold'),
            ('FONTNAME', (0, 1), (-1, -1), 'DejaVu'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, STEEL),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, GLASS]),
        ]))
        self.story.append(t)
        self.story.append(Spacer(1, 5*mm))

    def build(self) -> ContentFile:
        self.doc.build(self.story,
                       onFirstPage=self._page_decoration,
                       onLaterPages=self._page_decoration)
        self.buffer.seek(0)
        return ContentFile(self.buffer.read(), name=self.filename)

    def _page_decoration(self, canvas, doc):
        """Колонтитули + мідна смужка зверху."""
        canvas.saveState()
        canvas.setFillColor(COPPER)
        canvas.rect(0, A4[1] - 8*mm, A4[0], 3, fill=1, stroke=0)
        canvas.setFont('DejaVu', 8)
        canvas.setFillColor(STEEL)
        canvas.drawRightString(A4[0] - 18*mm, 12*mm,
                                f'Сторінка {doc.page}')
        canvas.drawString(18*mm, 12*mm,
                           'RESTORA · Система обліку реставраційних робіт')
        canvas.restoreState()
```

---

## 6. Корпоративний UI — сталь, бетон, скло

### 6.1. Естетика і палітра

**Концепція.** Інтерфейс має передавати атмосферу майстерні реставратора в індустріальному просторі — фабричний горищний поверх, перероблений під студію. Жорсткі геометричні форми, мінімум закруглень, монолітні поверхні, шви замість кордонів. Колір — як у реальних матеріалах: ненасичена сталь, неоштукатурений бетон, патиновані мідні цвяхи на дубовій стільниці.

**Палітра (CSS-змінні):**

```css
:root {
  --concrete-900: #1B1B1D;
  --concrete-700: #2B2B2E;
  --concrete-500: #4A4A4F;

  --steel-700: #5C636B;
  --steel-500: #8A9199;
  --steel-300: #B8BEC4;

  --glass-100: #E8ECEF;
  --glass-50: #F4F6F8;
  --glass-0: #FFFFFF;

  --copper-500: #B87333;
  --copper-700: #8E5824;
  --copper-300: #D8A06A;

  --success-700: #3B6E51;
  --danger-700: #8B3A3A;
  --warning-700: #B58E2C;
}

html, body {
  background: var(--glass-50);
  color: var(--concrete-700);
  font-family: 'Inter', system-ui, sans-serif;
}

.mono, code, .order-code, .price {
  font-family: 'JetBrains Mono', monospace;
  font-feature-settings: 'tnum' 1, 'lnum' 1;
}

.card {
  background: var(--glass-0);
  border: none;
  border-radius: 0;
  border-bottom: 2px solid var(--concrete-700);
  box-shadow: 0 1px 0 var(--steel-300);
}

.btn {
  border-radius: 0;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-size: 0.825rem;
}

.btn-accent {
  background: var(--copper-500);
  border-color: var(--copper-500);
  color: var(--glass-0);
}

.sidebar { background: var(--concrete-900); color: var(--steel-300); }

.sidebar .nav-link.active {
  background: linear-gradient(90deg, var(--copper-500) 3px,
                                      var(--concrete-700) 3px);
  color: var(--glass-0);
}
```

### 6.2. Ключові екрани

**Лендинг.** Темний герой-блок з фотофоном "великий зал з лісами і реставратором на майданчику". Слоган "Облік. Прозорість. Спадщина."

**Дашборд Клієнта.** Зверху смуга-резюме: активні замовлення, на тендері, виконуються, баланс. Мозаїка карток замовлень з фото об'єкта на тлі, прогресбаром виконання (тонка мідна смужка по нижній грані картки) і кодом замовлення моноширинно.

**Дашборд Майстра.** Канбан-стрічка по тендерах: Цікаві / Чернетки заявок / Подані / Виграні / Архів. Картка тендеру: адреса, дедлайн, бюджет, оцінка відповідності профілю.

**Дашборд Менеджера.** Командний центр. 6 KPI-плиток: активних тендерів, заявок на модерацію, очікують присудження, у виконанні, проблемних, баланс комісії за місяць. Графіки виконання (Chart.js).

**Сторінка кошторису.** Двопанельний інтерфейс. Зліва — таб Роботи / Матеріали з formset'ом. Підсумкова панель зверху. Кнопка "Зберегти і подати" мідна, в правому нижньому куті.

**Портфоліо.** Сітка плиток, кожна — окремий PortfolioItem. Текст як цитата у виносці з лівою мідною лінією, зображення повноширинно, відео у вбудованому плеєрі, PDF з прев'ю першої сторінки, embed як iframe.

### 6.3. Шрифти

- **Inter** — основний UI.
- **JetBrains Mono** — цифри, коди, грошові суми.
- **DejaVu Sans** — у PDF (повна підтримка кирилиці).

---

## 7. Звітність

Окремий застосунок `reports`, доступний тільки Менеджеру.

1. **Зведений звіт по проєкту.** Бюджет vs фактичні витрати, виконані роботи, витрачені матеріали, всі платежі, відхилення термінів.
2. **Звіт по майстрах.** Топ за обсягом, рейтинг, завершені проєкти, відсоток reworks.
3. **Звіт по матеріалах.** Топ за обсягом, середня ціна, постачальники.
4. **Фінансовий звіт.** Платіжний оборот, розбивка по типах, сума на ескроу.
5. **Звіт по тендерах.** Конверсія, середня кількість заявок, тривалість циклу.
6. **Звіт по портфоліо.** Активність майстрів у наповненні.

Кожен — HTML з фільтрами і PDF.

---

## 8. Безпека

- CSRF-токени, bcrypt-хеш паролей, email-підтвердження (`django-email-verification`).
- Rate limiting на login (`django-axes`).
- Whitelist розширень файлів, обмеження розміру, валідація MIME, переіменування у UUID.
- Усі грошові операції — у `transaction.atomic()`.
- Permissions через mixins + фільтрація queryset'ів за `request.user`.
- Аудит-лог критичних подій.
- XSS — CKEditor через `bleach`.

---

## 9. Розгортання

### 9.1. Налаштування dev

```bash
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

mkdir -p static/fonts
# Завантажити DejaVuSans*.ttf з https://dejavu-fonts.github.io/

python manage.py migrate
python manage.py seed_dictionaries
python manage.py createmanager --email=manager@restora.local --password=...
python manage.py seed_demo_data
python manage.py runserver
```

### 9.2. requirements.txt

```
Django==5.0.6
django-ckeditor-5==0.2.13
django-bootstrap5==24.2
django-email-verification==0.3.3
django-axes==6.4.0
django-storages==1.14.3
Pillow==10.3.0
reportlab==4.2.0
python-decouple==3.8
bleach==6.1.0
```

### 9.3. Production

Gunicorn + Nginx, HTTPS через Let's Encrypt, щоденний бекап SQLite.

---

## 10. Тестові сценарії

1. Реєстрація і профіль (Клієнт + Майстер).
2. Тендерний цикл (створення → подача заявок → присудження).
3. Виконання проєкту (поповнення → роботи → приймання → транші).
4. Rework-сценарій.
5. Прихована робота з ревізією кошторису.
6. Симульована відмова платежу.
7. Генерація PDF з кирилицею.
8. Permissions (403 на чужі об'єкти).

---

## 11. Розвиток (поза v1)

- Реальний платіжний шлюз (LiqPay, Genome.eu).
- КЕП-підписи через Дія.Підпис.
- Інтеграція з реєстром нерухомих пам'яток.
- Чат у проєкті (Django Channels).
- PWA для Майстра.
- 2D-розкадровка об'єкта (Konva.js).

---

## 12. Обсяг робіт

| Компонент | Орієнтовний обсяг |
|---|---|
| Моделі і міграції | ~25 моделей, 1500 рядків |
| В'юшки | ~80, 3000 рядків |
| Шаблони | ~70, 4500 рядків |
| Сервіси | ~10 модулів, 1200 рядків |
| Генератори PDF | 7, 1500 рядків |
| Звіти | 6, 600 рядків |
| Тести | 1500 рядків |
| CSS-кастомізація | 800 рядків |
| **Сукупно** | **≈14 000 рядків** |

Тривалість реалізації: 6-8 тижнів при повному робочому дні.

---

*Кінець специфікації.*
