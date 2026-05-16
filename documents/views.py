from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from core.models import Bid, WorkItem, Payment, Order
from .generators.estimate import generate_estimate_pdf
from .generators.work_act import generate_work_act_pdf
from .generators.material_spec import generate_material_spec_pdf
from .generators.receipt import generate_receipt_pdf
from .generators.hidden_work_act import generate_hidden_work_act_pdf
from .generators.contract import generate_contract_pdf
from .generators.final_report import generate_final_report_pdf


@login_required
def estimate_pdf(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'master' and bid.master != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client' and bid.tender.order.client != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')

    pdf_file = generate_estimate_pdf(bid, filename=f'Estimate-{bid.tender.code}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def work_act_pdf(request, work_pk):
    work_item = get_object_or_404(WorkItem, pk=work_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')

    pdf_file = generate_work_act_pdf(work_item, filename=f'Act-{work_item.pk}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def material_spec_pdf(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'master' and bid.master != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client' and bid.tender.order.client != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    pdf_file = generate_material_spec_pdf(
        bid, filename=f'MaterialSpec-{bid.tender.code}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def receipt_pdf(request, payment_pk):
    payment = get_object_or_404(Payment, pk=payment_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client':
        is_owner = (
            payment.from_user == user
            or payment.to_user == user
            or (payment.order and payment.order.client == user)
        )
        if not is_owner:
            messages.error(request, 'Немає прав.')
            return redirect('dashboard:dashboard_home')
    if user.role == 'master':
        is_owner = (payment.from_user == user or payment.to_user == user)
        if not is_owner:
            messages.error(request, 'Немає прав.')
            return redirect('dashboard:dashboard_home')
    pdf_file = generate_receipt_pdf(payment, filename=f'Receipt-{payment.code}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def hidden_work_act_pdf(request, work_pk):
    work_item = get_object_or_404(WorkItem, pk=work_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    order = work_item.estimate.bid.tender.order
    if user.role == 'master' and work_item.estimate.bid.master != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client' and order.client != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    pdf_file = generate_hidden_work_act_pdf(
        work_item, filename=f'HiddenWorkAct-{work_item.pk}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def contract_pdf(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'master' and bid.master != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client' and bid.tender.order.client != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    pdf_file = generate_contract_pdf(
        bid, filename=f'Contract-{bid.tender.code}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response


@login_required
def final_report_pdf(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    user = request.user
    if user.role not in ['manager', 'master', 'client']:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'client' and order.client != user:
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')
    if user.role == 'master':
        is_executor = False
        if hasattr(order, 'tender'):
            awarded = order.tender.awarded_bid
            if awarded and awarded.master == user:
                is_executor = True
        if not is_executor:
            messages.error(request, 'Немає прав.')
            return redirect('dashboard:dashboard_home')
    pdf_file = generate_final_report_pdf(
        order, filename=f'FinalReport-{order.code}.pdf')
    response = HttpResponse(pdf_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_file.name}"'
    return response
