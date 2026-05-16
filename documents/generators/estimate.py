from .base import PDFBuilder, Paragraph, Spacer
from reportlab.lib.units import mm


def generate_estimate_pdf(bid, filename='estimate.pdf'):
    builder = PDFBuilder(filename, title=f'Кошторис {bid.tender.code}')
    builder.story.append(Paragraph(f'КОШТОРИС', builder.styles['h1']))
    builder.story.append(Paragraph(f'Тендер: {bid.tender.code} — {bid.tender.title}', builder.styles['body']))
    builder.story.append(Paragraph(f'Майстер: {bid.master.username}', builder.styles['body']))
    builder.story.append(Spacer(1, 5*mm))

    builder.story.append(Paragraph('РОБОТИ', builder.styles['h2']))
    works = bid.estimate.work_items.select_related('category').all()
    if works:
        rows = [[w.category.name, w.name, w.unit, str(w.quantity), f'{w.price_per_unit:.2f}', f'{w.total_amount:.2f}'] for w in works]
        builder.grid_table(['Категорія', 'Назва', 'Од.', 'Кіл-ть', 'Ціна', 'Сума'], rows)
    else:
        builder.story.append(Paragraph('Немає позицій.', builder.styles['body']))

    builder.story.append(Paragraph('МАТЕРІАЛИ', builder.styles['h2']))
    mats = bid.estimate.material_items.select_related('category').all()
    if mats:
        rows = [[m.category.name, m.name, m.unit, str(m.quantity_planned), f'{m.price_per_unit:.2f}', f'{m.total_amount:.2f}'] for m in mats]
        builder.grid_table(['Категорія', 'Назва', 'Од.', 'Кіл-ть', 'Ціна', 'Сума'], rows)
    else:
        builder.story.append(Paragraph('Немає позицій.', builder.styles['body']))

    total = bid.total_amount
    builder.story.append(Paragraph(f'ВСЬОГО: {total:.2f} грн', builder.styles['accent']))
    return builder.build()
