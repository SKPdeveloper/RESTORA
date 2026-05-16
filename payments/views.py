from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView
from django.db import transaction
from django.db.models import Q
from decimal import Decimal, InvalidOperation
import uuid
import random

from core.models import Order, Payment, ProjectBalance, WorkItem, AuditLog
from core.permissions import ClientRequiredMixin, ManagerRequiredMixin
from core.audit_utils import log_event


class PaymentListView(LoginRequiredMixin, ListView):
    model = Payment
    template_name = 'payments/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        user = self.request.user
        if user.role == 'manager':
            return Payment.objects.select_related('order').order_by('-initiated_at')
        return Payment.objects.filter(Q(from_user=user) | Q(to_user=user)).order_by('-initiated_at')


@login_required
@transaction.atomic
def deposit_view(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    if request.user != order.client and request.user.role != 'manager':
        messages.error(request, 'Немає прав.')
        return redirect('orders:order_detail', pk=order_pk)

    if request.method == 'POST':
        amount_raw = request.POST.get('amount', '').strip().replace(',', '.')
        try:
            amount = Decimal(amount_raw)
        except InvalidOperation:
            messages.error(request, 'Некоректна сума.')
            return render(request, 'payments/deposit.html', {'order': order})
        if amount <= 0:
            messages.error(request, 'Сума повинна бути більше нуля.')
            return render(request, 'payments/deposit.html', {'order': order})

        payment = Payment.objects.create(
            payment_type=Payment.Type.DEPOSIT,
            code=f'PAY-{Payment.objects.count()+1:05d}',
            from_user=order.client,
            order=order,
            amount=amount,
            description=f'Поповнення балансу проєкту {order.code}',
        )
        payment.status = Payment.Status.PROCESSING
        payment.simulated_transaction_id = uuid.uuid4().hex
        payment.save()
        if random.random() < 0.05:
            payment.status = Payment.Status.FAILED
            payment.metadata = {'error': 'Simulated gateway timeout'}
        else:
            payment.status = Payment.Status.COMPLETED
            from django.utils import timezone
            payment.completed_at = timezone.now()
            balance, _ = ProjectBalance.objects.get_or_create(order=order)
            balance.deposited += amount
            balance.save()
        payment.save()
        if payment.status == Payment.Status.COMPLETED:
            messages.success(request, f'Платіж {payment.code} виконано.')
        else:
            messages.error(request, f'Платіж {payment.code} відхилено (симуляція).')
        return redirect('orders:order_detail', pk=order_pk)

    return render(request, 'payments/deposit.html', {'order': order})


@login_required
@transaction.atomic
def pay_tranche_view(request, work_pk):
    work_item = get_object_or_404(WorkItem, pk=work_pk)
    order = work_item.estimate.bid.tender.order
    if request.user.role != 'manager':
        messages.error(request, 'Немає прав.')
        return redirect('orders:order_detail', pk=order.pk)
    if work_item.status != WorkItem.Status.ACCEPTED:
        messages.error(request, 'Транш можливий лише по прийнятих роботах.')
        return redirect('orders:order_detail', pk=order.pk)

    balance = order.balance
    if balance.available < work_item.total_amount:
        messages.error(request, f'Недостатньо коштів. Доступно: {balance.available}')
        return redirect('orders:order_detail', pk=order.pk)

    payment = Payment.objects.create(
        payment_type=Payment.Type.TRANCHE,
        code=f'PAY-{Payment.objects.count()+1:05d}',
        to_user=work_item.estimate.bid.master,
        order=order,
        work_item=work_item,
        amount=work_item.total_amount,
        description=f'Транш за роботу: {work_item.name}',
    )
    payment.status = Payment.Status.PROCESSING
    payment.simulated_transaction_id = uuid.uuid4().hex
    payment.save()
    if random.random() < 0.05:
        payment.status = Payment.Status.FAILED
        payment.metadata = {'error': 'Simulated gateway timeout'}
    else:
        payment.status = Payment.Status.COMPLETED
        from django.utils import timezone
        payment.completed_at = timezone.now()
        balance.paid_out += work_item.total_amount
        balance.save()
    payment.save()
    if payment.status == Payment.Status.COMPLETED:
        log_event(
            AuditLog.Event.PAYMENT_COMPLETED,
            request.user,
            f'Транш {payment.code} виплачено майстру {work_item.estimate.bid.master.username}',
            request,
            payment_id=payment.pk,
            payment_code=payment.code,
            work_item_id=work_item.pk,
            order_id=order.pk,
            amount=str(payment.amount),
        )
        messages.success(request, f'Транш {payment.code} виплачено.')
    else:
        messages.error(request, f'Транш {payment.code} відхилено (симуляція).')
    return redirect('orders:order_detail', pk=order.pk)
