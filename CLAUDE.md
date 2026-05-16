# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**RESTORA** — Django-платформа для управління реставраційними проектами. Пов'язує три ролі: Client (замовник), Manager (оператор платформи), Master (реставратор-підрядник). Реалізує повний цикл: замовлення → тендер → ставки → виконання → кошторис → оплати → PDF-документи.

## Commands

```bash
# Встановлення
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# Ініціалізація БД
python manage.py migrate
python manage.py seed_dictionaries                          # довідники (WorkCategory, MaterialCategory, Specialization, HeritageCategory)
python manage.py createmanager --email=x --password=x --username=x
python manage.py seed_demo_data                             # demo_client / demo_master / manager (паролі demo1234 / demo1234 / manager123)

# Запуск
python manage.py runserver

# Разові команди
python manage.py makemigrations
python manage.py createsuperuser
python manage.py collectstatic
```

Тестового фреймворку немає — верифікація через ручне тестування з demo-акаунтами.

## Architecture

### Django apps

| App | Відповідальність |
|-----|-----------------|
| `core` | Всі моделі, management commands, міграція 0001_initial |
| `accounts` | Реєстрація, логін, профілі (ClientProfile / MasterProfile) |
| `orders` | CRUD замовлень клієнтів |
| `tenders` | Управління тендерами та ставками (Tender, Bid) |
| `estimates` | Кошториси — WorkItem / MaterialItem / WorkMaterialUsage (FormSets) |
| `payments` | PaymentSimulator (ескроу-логіка, 5% rate failure) |
| `documents` | PDF-генерація через ReportLab + DejaVu Sans |
| `reports` | Аналітика для менеджера |
| `dashboard` | Головні сторінки з KPI по ролях |

### Custom User model

`AUTH_USER_MODEL = 'core.User'` — розширений AbstractUser з полем `role` (client / manager / master). Профілі (`ClientProfile`, `MasterProfile`) створюються через Django signals при реєстрації.

### Permissions

Role-based mixins у кожному додатку: `RoleRequiredMixin`, `ClientRequiredMixin`, `ManagerRequiredMixin`, `MasterRequiredMixin`, `VerifiedMasterRequiredMixin`. Queryset фільтрується за роллю і власністю запису.

### Статусні машини

- **Order:** `DRAFT → SUBMITTED → IN_TENDER → ASSIGNED → IN_PROGRESS → COMPLETED`
- **Tender:** `DRAFT → OPEN → CLOSED_FOR_BIDS → UNDER_REVIEW → AWARDED → ARCHIVED`
- **WorkItem:** `PLANNED → IN_PROGRESS → DONE_BY_MASTER → ACCEPTED` (+ `REWORK` цикл)
- **MaterialItem:** `PLANNED → ORDERED → DELIVERED → IN_USE → CONSUMED`
- **Payment:** `INITIATED → PROCESSING → COMPLETED / FAILED`

Blind tender: клієнт не бачить суми ставок до закриття тендеру.

### PDF-генерація

Базовий клас `documents/generators/base.py` (PDFBuilder). Специфічні генератори: `estimate.py`, `work_act.py`. Кирилиця через DejaVu Sans (`static/fonts/`). Стиль: мідна смуга зверху, темно-сірі заголовки, чергування рядків.

### Фінансова логіка

`ProjectBalance` — ескроу на кожен Order. Операції лише через `PaymentSimulator` (atomic transactions). Типи: deposit, tranche, commission, refund, reversal.

### Frontend

Tabler UI Kit (Bootstrap 5) + кастомний `static/css/restora.css`. Дизайн-мова: сталь/бетон/мідь, без заокруглень, JetBrains Mono для цін/кодів. Іконки — Lucide SVG.

### Ключові файли

- `restora/settings.py` — конфіг, всі INSTALLED_APPS, локаль `uk`, timezone `Europe/Kyiv`
- `restora/urls.py` — root URL routing
- `core/models/` — всі 25+ моделей (user, profile, order, tender, estimate, payment, document, audit)
- `templates/base.html` — базовий Tabler layout (sidebar + navbar)

## Key Constraints

- Мова проекту — **українська** (моделі, шаблони, повідомлення, PDF).
- Для date-picker'ів — `flatpickr` з `locale: 'uk'`, не нативний `<input type="date">`.
- Базою є SQLite (`db.sqlite3`); міграція до PostgreSQL — зміна одного рядка в settings.
- CKEditor 5 підключений через `django-ckeditor-5`; кастомна палітра кольорів у settings.
- Всі фінансові операції — `atomic`, через PaymentSimulator, не напряму через ORM.
