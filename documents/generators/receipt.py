from .base import PDFBuilder, Paragraph, Spacer
from reportlab.lib.units import mm


def generate_receipt_pdf(payment, filename='receipt.pdf'):
    """Квитанція про платіж."""
    builder = PDFBuilder(filename, title=f'Квитанція {payment.code}')

    builder.story.append(Paragraph('ПЛАТІЖНА КВИТАНЦІЯ', builder.styles['h1']))
    builder.story.append(Spacer(1, 3*mm))

    # Основні реквізити
    builder.story.append(Paragraph(f'Код платежу: {payment.code}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Тип операції: {payment.get_payment_type_display()}', builder.styles['body']))

    initiated = payment.initiated_at.strftime('%d.%m.%Y %H:%M') if payment.initiated_at else '—'
    completed = (payment.completed_at.strftime('%d.%m.%Y %H:%M')
                 if payment.completed_at else '—')

    builder.story.append(Paragraph(f'Дата ініціювання: {initiated}', builder.styles['body']))
    builder.story.append(Paragraph(f'Дата виконання: {completed}', builder.styles['body']))
    builder.story.append(Paragraph(
        f'Статус: {payment.get_status_display()}', builder.styles['body']))
    builder.story.append(Spacer(1, 4*mm))

    builder.story.append(Paragraph(
        f'СУМА: {payment.amount:.2f} грн', builder.styles['accent']))
    builder.story.append(Spacer(1, 4*mm))

    # Сторони
    builder.story.append(Paragraph('СТОРОНИ ПЛАТЕЖУ', builder.styles['h2']))

    from_name = '—'
    if payment.from_user:
        from_name = (payment.from_user.get_full_name()
                     or payment.from_user.username)
    builder.story.append(Paragraph(f'Від: {from_name}', builder.styles['body']))

    to_name = '—'
    if payment.to_user:
        to_name = (payment.to_user.get_full_name()
                   or payment.to_user.username)
    builder.story.append(Paragraph(f'Кому: {to_name}', builder.styles['body']))
    builder.story.append(Spacer(1, 4*mm))

    # Замовлення та робота
    if payment.order:
        builder.story.append(Paragraph('ЗАМОВЛЕННЯ', builder.styles['h2']))
        builder.story.append(Paragraph(
            f'Код: {payment.order.code} — {payment.order.title}',
            builder.styles['body']))
        builder.story.append(Paragraph(
            f'Об\'єкт: {payment.order.object_address}', builder.styles['body']))
        builder.story.append(Spacer(1, 4*mm))

    if payment.work_item:
        builder.story.append(Paragraph('ПОЗИЦІЯ РОБІТ', builder.styles['h2']))
        builder.story.append(Paragraph(
            f'{payment.work_item.name}', builder.styles['body']))
        builder.story.append(Spacer(1, 4*mm))

    if payment.description:
        builder.story.append(Paragraph('ПРИЗНАЧЕННЯ', builder.styles['h2']))
        builder.story.append(Paragraph(payment.description, builder.styles['body']))
        builder.story.append(Spacer(1, 4*mm))

    # Технічна інформація
    builder.story.append(Paragraph('ТЕХНІЧНА ІНФОРМАЦІЯ', builder.styles['h2']))
    builder.story.append(Paragraph(
        f'Шлюз: {payment.simulated_gateway}', builder.styles['small']))
    if payment.simulated_transaction_id:
        builder.story.append(Paragraph(
            f'ID транзакції: {payment.simulated_transaction_id}',
            builder.styles['small']))
    builder.story.append(Spacer(1, 10*mm))

    builder.story.append(Paragraph(
        'Документ згенеровано автоматично системою RESTORA.',
        builder.styles['small']))

    return builder.build()
