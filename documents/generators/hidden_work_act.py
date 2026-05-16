from .base import PDFBuilder, Paragraph, Spacer, Table, TableStyle
from .base import CONCRETE, STEEL, COPPER, WHITE
from reportlab.lib.units import mm


def generate_hidden_work_act_pdf(work_item, filename='hidden_work_act.pdf'):
    """Акт прихованих робіт по позиції WorkItem."""
    bid = work_item.estimate.bid
    order = bid.tender.order

    builder = PDFBuilder(filename, title=f'Акт прихованих робіт {work_item.pk}')

    builder.story.append(Paragraph('АКТ ПРИХОВАНИХ РОБІТ', builder.styles['h1']))
    builder.story.append(Spacer(1, 3*mm))

    # Об'єкт та учасники
    builder.story.append(Paragraph('ВІДОМОСТІ ПРО ОБ\'ЄКТ', builder.styles['h2']))
    builder.story.append(Paragraph(
        f'Замовлення: {order.code} — {order.title}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Адреса об\'єкта: {order.object_address}', builder.styles['body']))
    if order.heritage_category:
        builder.story.append(Paragraph(
            f'Категорія пам\'ятки: {order.heritage_category.name}',
            builder.styles['body']))
    master_name = bid.master.get_full_name() or bid.master.username
    builder.story.append(Paragraph(
        f'Виконавець (Майстер): {master_name}', builder.styles['body']))

    accepted_date = '—'
    if work_item.accepted_at:
        accepted_date = work_item.accepted_at.strftime('%d.%m.%Y')
    elif work_item.completed_by_master_at:
        accepted_date = work_item.completed_by_master_at.strftime('%d.%m.%Y')
    builder.story.append(Paragraph(f'Дата складання: {accepted_date}', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    # Опис роботи
    builder.story.append(Paragraph('ОПИС ПРИХОВАНОЇ РОБОТИ', builder.styles['h2']))
    builder.story.append(Paragraph(f'Найменування: {work_item.name}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Категорія: {work_item.category.name}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Одиниця виміру: {work_item.unit}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Обсяг: {work_item.quantity} {work_item.unit}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Вартість: {work_item.total_amount:.2f} грн', builder.styles['accent']))

    if work_item.description:
        builder.story.append(Spacer(1, 3*mm))
        builder.story.append(Paragraph('Примітки:', builder.styles['h2']))
        builder.story.append(Paragraph(work_item.description, builder.styles['body']))

    builder.story.append(Spacer(1, 6*mm))

    # Список фото прихованих робіт
    hidden_photos = work_item.photos.filter(is_hidden_work=True).order_by('uploaded_at')
    builder.story.append(Paragraph('ФОТОМАТЕРІАЛИ ПРИХОВАНИХ РОБІТ', builder.styles['h2']))

    if hidden_photos.exists():
        rows = []
        for i, photo in enumerate(hidden_photos, start=1):
            caption = photo.caption if photo.caption else '(без підпису)'
            uploaded = photo.uploaded_at.strftime('%d.%m.%Y %H:%M')
            rows.append([str(i), caption, uploaded])

        builder.grid_table(
            ['№', 'Підпис / опис', 'Завантажено'],
            rows,
            col_widths=[12*mm, 120*mm, 40*mm],
        )
    else:
        builder.story.append(
            Paragraph('Фотоматеріали прихованих робіт відсутні.', builder.styles['body']))
        builder.story.append(Spacer(1, 5*mm))

    builder.story.append(Spacer(1, 10*mm))

    # Підписи
    builder.story.append(Paragraph('ПІДПИСИ СТОРІН', builder.styles['h2']))
    builder.story.append(Spacer(1, 4*mm))

    client_name = order.client.get_full_name() or order.client.username
    manager_name = '—'
    if order.manager:
        manager_name = order.manager.get_full_name() or order.manager.username

    sign_data = [
        [
            Paragraph('Замовник:', builder.styles['body']),
            Paragraph('Менеджер:', builder.styles['body']),
            Paragraph('Майстер:', builder.styles['body']),
        ],
        [
            Paragraph(client_name, builder.styles['small']),
            Paragraph(manager_name, builder.styles['small']),
            Paragraph(master_name, builder.styles['small']),
        ],
        [
            Paragraph('________________________', builder.styles['body']),
            Paragraph('________________________', builder.styles['body']),
            Paragraph('________________________', builder.styles['body']),
        ],
        [
            Paragraph('(підпис)', builder.styles['small']),
            Paragraph('(підпис)', builder.styles['small']),
            Paragraph('(підпис)', builder.styles['small']),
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
