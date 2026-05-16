from .base import PDFBuilder, Paragraph, Spacer, Table, TableStyle
from .base import CONCRETE, STEEL, COPPER, WHITE, GLASS
from reportlab.lib.units import mm
import datetime


def generate_final_report_pdf(order, filename='final_report.pdf'):
    """Підсумковий звіт по завершеному об'єкту (Order)."""
    builder = PDFBuilder(filename, title=f'Підсумковий звіт {order.code}')

    builder.story.append(
        Paragraph('ПІДСУМКОВИЙ ЗВІТ ПО ОБ\'ЄКТУ', builder.styles['h1']))
    builder.story.append(Spacer(1, 3*mm))

    # Загальні відомості
    builder.story.append(Paragraph('ВІДОМОСТІ ПРО ОБ\'ЄКТ', builder.styles['h2']))
    builder.story.append(Paragraph(
        f'Код замовлення: {order.code}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Назва: {order.title}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Адреса: {order.object_address}', builder.styles['body']))
    if order.heritage_category:
        builder.story.append(Paragraph(
            f'Категорія пам\'ятки: {order.heritage_category.name}',
            builder.styles['body']))
    if order.object_area_sqm:
        builder.story.append(Paragraph(
            f'Площа: {order.object_area_sqm} кв.м', builder.styles['body']))
    builder.story.append(Spacer(1, 3*mm))

    # Учасники
    client_name = order.client.get_full_name() or order.client.username
    builder.story.append(Paragraph(f'Замовник: {client_name}', builder.styles['body']))

    master_name = '—'
    manager_name = '—'

    awarded_bid = None
    if hasattr(order, 'tender'):
        awarded_bid = order.tender.awarded_bid
    if awarded_bid:
        master_name = awarded_bid.master.get_full_name() or awarded_bid.master.username

    if order.manager:
        manager_name = order.manager.get_full_name() or order.manager.username

    builder.story.append(Paragraph(f'Виконавець (Майстер): {master_name}', builder.styles['body']))
    builder.story.append(Paragraph(f'Менеджер проекту: {manager_name}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Статус замовлення: {order.get_status_display()}', builder.styles['body']))

    report_date = datetime.date.today().strftime('%d.%m.%Y')
    builder.story.append(Paragraph(f'Дата звіту: {report_date}', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Виконані роботи
    builder.story.append(Paragraph('ВИКОНАНІ РОБОТИ', builder.styles['h2']))

    work_items = []
    if hasattr(order, 'tender'):
        awarded = order.tender.awarded_bid
        if awarded and hasattr(awarded, 'estimate'):
            work_items = list(
                awarded.estimate.work_items
                .select_related('category')
                .order_by('order', 'id')
            )

    if work_items:
        rows = []
        for w in work_items:
            accepted = '—'
            if w.accepted_at:
                accepted = w.accepted_at.strftime('%d.%m.%Y')
            rows.append([
                w.category.name,
                w.name,
                f'{w.quantity} {w.unit}',
                f'{w.total_amount:.2f}',
                w.get_status_display(),
                accepted,
            ])
        builder.grid_table(
            ['Категорія', 'Робота', 'Обсяг', 'Сума (грн)', 'Статус', 'Прийнято'],
            rows,
            col_widths=[30*mm, 60*mm, 22*mm, 24*mm, 24*mm, 22*mm],
        )
    else:
        builder.story.append(Paragraph('Дані по роботах відсутні.', builder.styles['body']))
        builder.story.append(Spacer(1, 5*mm))

    # Матеріали
    builder.story.append(Paragraph('МАТЕРІАЛИ', builder.styles['h2']))

    material_items = []
    if hasattr(order, 'tender'):
        awarded = order.tender.awarded_bid
        if awarded and hasattr(awarded, 'estimate'):
            material_items = list(
                awarded.estimate.material_items
                .select_related('category')
                .order_by('order', 'id')
            )

    if material_items:
        rows = []
        for m in material_items:
            rows.append([
                m.category.name,
                m.name,
                m.unit,
                str(m.quantity_planned),
                str(m.quantity_consumed),
                f'{m.total_amount:.2f}',
                m.get_status_display(),
            ])
        builder.grid_table(
            ['Категорія', 'Матеріал', 'Од.', 'Заплановано', 'Витрачено', 'Сума (грн)', 'Статус'],
            rows,
            col_widths=[28*mm, 50*mm, 12*mm, 22*mm, 22*mm, 22*mm, 22*mm],
        )
    else:
        builder.story.append(Paragraph('Дані по матеріалах відсутні.', builder.styles['body']))
        builder.story.append(Spacer(1, 5*mm))

    # Фінансовий підсумок
    builder.story.append(Paragraph('ФІНАНСОВИЙ ПІДСУМОК', builder.styles['h2']))

    deposited = paid_out = held = available = 0
    if hasattr(order, 'balance'):
        balance = order.balance
        deposited = balance.deposited
        paid_out = balance.paid_out
        held = balance.held
        available = balance.available

    fin_data = [
        [
            Paragraph('Внесено (ескроу)', builder.styles['small']),
            Paragraph('Виплачено майстру', builder.styles['small']),
            Paragraph('Утримується', builder.styles['small']),
            Paragraph('Залишок', builder.styles['small']),
        ],
        [
            Paragraph(f'{deposited:.2f} грн', builder.styles['body']),
            Paragraph(f'{paid_out:.2f} грн', builder.styles['body']),
            Paragraph(f'{held:.2f} грн', builder.styles['body']),
            Paragraph(f'{available:.2f} грн', builder.styles['accent']),
        ],
    ]
    fin_table = Table(fin_data, colWidths=[43*mm, 43*mm, 43*mm, 43*mm])
    fin_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), CONCRETE),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'DejaVuBold'),
        ('FONTNAME', (0, 1), (-1, -1), 'DejaVu'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, STEEL),
        ('BACKGROUND', (0, 1), (-1, -1), GLASS),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    builder.story.append(fin_table)
    builder.story.append(Spacer(1, 6*mm))

    # Платіжна хроніка
    payments = list(
        order.payments
        .select_related('from_user', 'to_user')
        .order_by('initiated_at')
    )
    if payments:
        builder.story.append(Paragraph('ХРОНІКА ПЛАТЕЖІВ', builder.styles['h2']))
        rows = []
        for p in payments:
            initiated = p.initiated_at.strftime('%d.%m.%Y') if p.initiated_at else '—'
            rows.append([
                p.code,
                p.get_payment_type_display(),
                initiated,
                f'{p.amount:.2f}',
                p.get_status_display(),
            ])
        builder.grid_table(
            ['Код', 'Тип', 'Дата', 'Сума (грн)', 'Статус'],
            rows,
            col_widths=[35*mm, 45*mm, 28*mm, 30*mm, 34*mm],
        )

    return builder.build()
