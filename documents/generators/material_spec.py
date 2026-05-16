from .base import PDFBuilder, Paragraph, Spacer
from reportlab.lib.units import mm


def generate_material_spec_pdf(bid, filename='material_spec.pdf'):
    """Специфікація матеріалів по заявці (Bid)."""
    order = bid.tender.order
    builder = PDFBuilder(filename, title=f'Специфікація матеріалів {bid.tender.code}')

    builder.story.append(Paragraph('СПЕЦИФІКАЦІЯ МАТЕРІАЛІВ', builder.styles['h1']))
    builder.story.append(Spacer(1, 3*mm))

    builder.story.append(Paragraph(
        f'Замовлення: {order.code} — {order.title}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Тендер: {bid.tender.code} — {bid.tender.title}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Майстер: {bid.master.get_full_name() or bid.master.username}',
        builder.styles['body']))
    builder.story.append(Paragraph(
        f'Об\'єкт: {order.object_address}', builder.styles['body']))
    builder.story.append(Spacer(1, 6*mm))

    builder.story.append(Paragraph('ПЕРЕЛІК МАТЕРІАЛІВ', builder.styles['h2']))

    mats = bid.estimate.material_items.select_related('category').order_by('order', 'id')
    if mats.exists():
        rows = []
        total = 0
        for m in mats:
            rows.append([
                m.category.name,
                m.name,
                m.brand or '—',
                m.unit,
                str(m.quantity_planned),
                f'{m.price_per_unit:.2f}',
                f'{m.total_amount:.2f}',
                m.supplier or '—',
            ])
            total += m.total_amount

        builder.grid_table(
            ['Категорія', 'Назва', 'Бренд', 'Од.', 'К-ть запл.', 'Ціна/од.', 'Сума', 'Постачальник'],
            rows,
            col_widths=[35*mm, 45*mm, 25*mm, 12*mm, 15*mm, 18*mm, 18*mm, 30*mm],
        )
        builder.story.append(
            Paragraph(f'ПІДСУМКОВА СУМА МАТЕРІАЛІВ: {total:.2f} грн',
                      builder.styles['accent']))
    else:
        builder.story.append(
            Paragraph('Матеріали у кошторисі відсутні.', builder.styles['body']))

    return builder.build()
