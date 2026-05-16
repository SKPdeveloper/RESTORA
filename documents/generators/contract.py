from .base import PDFBuilder, Paragraph, Spacer, Table, TableStyle
from .base import CONCRETE, STEEL, COPPER, WHITE, GLASS
from reportlab.lib.units import mm
import datetime


def generate_contract_pdf(bid, filename='contract.pdf'):
    """Договір підряду між замовником, майстром і платформою RESTORA."""
    tender = bid.tender
    order = tender.order

    builder = PDFBuilder(filename, title=f'Договір підряду {tender.code}')

    # Заголовок
    builder.story.append(
        Paragraph(f'ДОГОВІР ПІДРЯДУ № {tender.code}', builder.styles['h1']))

    contract_date = datetime.date.today().strftime('%d.%m.%Y')
    builder.story.append(
        Paragraph(f'м. Київ, {contract_date}', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Сторони
    builder.story.append(Paragraph('1. СТОРОНИ ДОГОВОРУ', builder.styles['h2']))

    client_name = order.client.get_full_name() or order.client.username
    master_name = bid.master.get_full_name() or bid.master.username
    manager_name = '—'
    if order.manager:
        manager_name = order.manager.get_full_name() or order.manager.username

    builder.story.append(Paragraph(
        f'<b>Замовник:</b> {client_name}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'<b>Підрядник:</b> {master_name}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'<b>Оператор платформи RESTORA:</b> {manager_name}', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Предмет договору
    builder.story.append(Paragraph('2. ПРЕДМЕТ ДОГОВОРУ', builder.styles['h2']))
    builder.story.append(Paragraph(
        f'Підрядник зобов\'язується виконати реставраційні роботи '
        f'відповідно до тендерної документації <b>{tender.code}</b>:',
        builder.styles['body']))
    builder.story.append(Spacer(1, 2*mm))
    builder.story.append(Paragraph(
        f'Назва об\'єкта: {order.title}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Адреса об\'єкта: {order.object_address}', builder.styles['body']))
    if order.heritage_category:
        builder.story.append(Paragraph(
            f'Категорія пам\'ятки: {order.heritage_category.name}',
            builder.styles['body']))
    if order.object_area_sqm:
        builder.story.append(Paragraph(
            f'Площа об\'єкта: {order.object_area_sqm} кв.м', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Терміни виконання
    builder.story.append(Paragraph('3. ТЕРМІНИ ВИКОНАННЯ', builder.styles['h2']))
    builder.story.append(Paragraph(
        f'Дата початку робіт: {bid.proposed_start_date.strftime("%d.%m.%Y")}',
        builder.styles['body']))
    builder.story.append(Paragraph(
        f'Дата завершення робіт: {bid.proposed_end_date.strftime("%d.%m.%Y")}',
        builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Вартість
    builder.story.append(Paragraph('4. ВАРТІСТЬ РОБІТ', builder.styles['h2']))

    cost_data = [
        [
            Paragraph('Роботи', builder.styles['small']),
            Paragraph('Матеріали', builder.styles['small']),
            Paragraph('Загальна вартість', builder.styles['small']),
        ],
        [
            Paragraph(f'{bid.total_works_amount:.2f} грн', builder.styles['body']),
            Paragraph(f'{bid.total_materials_amount:.2f} грн', builder.styles['body']),
            Paragraph(f'{bid.total_amount:.2f} грн', builder.styles['accent']),
        ],
    ]
    cost_table = Table(cost_data, colWidths=[57*mm, 57*mm, 57*mm])
    cost_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), CONCRETE),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'DejaVuBold'),
        ('FONTNAME', (0, 1), (-1, -1), 'DejaVu'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, STEEL),
        ('BACKGROUND', (0, 1), (-1, -1), GLASS),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    builder.story.append(cost_table)
    builder.story.append(Spacer(1, 6*mm))

    # Порядок оплати
    builder.story.append(Paragraph('5. ПОРЯДОК ОПЛАТИ', builder.styles['h2']))
    builder.story.append(Paragraph(
        'Оплата здійснюється через ескроу-рахунок платформи RESTORA. '
        'Замовник вносить кошти на ескроу до початку робіт. '
        'Виплата Підряднику відбувається траншами — окремо по кожній прийнятій '
        'позиції робіт після підтвердження Замовником. '
        'Невикористані кошти повертаються Замовнику після закриття проекту.',
        builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Відповідальність та умови
    builder.story.append(Paragraph('6. ВІДПОВІДАЛЬНІСТЬ СТОРІН', builder.styles['h2']))
    builder.story.append(Paragraph(
        'Підрядник несе відповідальність за якість та терміни виконання робіт. '
        'Замовник зобов\'язується своєчасно здійснювати приймання робіт та забезпечити '
        'доступ до об\'єкта. Оператор платформи RESTORA забезпечує прозорість '
        'фінансових операцій та неупереджене врегулювання спорів.',
        builder.styles['body']))
    builder.story.append(Spacer(1, 12*mm))

    # Підписи
    builder.story.append(Paragraph('7. ПІДПИСИ СТОРІН', builder.styles['h2']))
    builder.story.append(Spacer(1, 6*mm))

    sign_data = [
        [
            Paragraph('Замовник', builder.styles['body']),
            Paragraph('Підрядник', builder.styles['body']),
            Paragraph('Оператор RESTORA', builder.styles['body']),
        ],
        [
            Paragraph(client_name, builder.styles['small']),
            Paragraph(master_name, builder.styles['small']),
            Paragraph(manager_name, builder.styles['small']),
        ],
        [
            Paragraph('________________________', builder.styles['body']),
            Paragraph('________________________', builder.styles['body']),
            Paragraph('________________________', builder.styles['body']),
        ],
        [
            Paragraph('(підпис / дата)', builder.styles['small']),
            Paragraph('(підпис / дата)', builder.styles['small']),
            Paragraph('(підпис / дата)', builder.styles['small']),
        ],
    ]

    sign_table = Table(sign_data, colWidths=[57*mm, 57*mm, 57*mm])
    sign_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'DejaVu'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    builder.story.append(sign_table)

    return builder.build()
