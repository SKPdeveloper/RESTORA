from .base import PDFBuilder, Paragraph, Spacer
from reportlab.lib.units import mm


def generate_work_act_pdf(work_item, filename='work_act.pdf'):
    builder = PDFBuilder(filename, title=f'Акт виконаних робіт {work_item.name}')
    builder.story.append(Paragraph('АКТ ВИКОНАНИХ РОБІТ', builder.styles['h1']))
    builder.story.append(Paragraph(f'Об\'єкт: {work_item.estimate.bid.tender.order.object_address}', builder.styles['body']))
    builder.story.append(Paragraph(f'Робота: {work_item.name}', builder.styles['body']))
    builder.story.append(Paragraph(f'Категорія: {work_item.category.name}', builder.styles['body']))
    builder.story.append(Paragraph(f'Одиниці: {work_item.unit}', builder.styles['body']))
    builder.story.append(Paragraph(f'Кількість: {work_item.quantity}', builder.styles['body']))
    builder.story.append(Paragraph(f'Ціна за одиницю: {work_item.price_per_unit:.2f} грн', builder.styles['body']))
    builder.story.append(Paragraph(f'Сума: {work_item.total_amount:.2f} грн', builder.styles['accent']))
    builder.story.append(Spacer(1, 10*mm))
    builder.story.append(Paragraph('Підписи:', builder.styles['h2']))
    builder.story.append(Paragraph('_________________ (Замовник)', builder.styles['body']))
    builder.story.append(Paragraph('_________________ (Майстер)', builder.styles['body']))
    return builder.build()
