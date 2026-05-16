from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from core.models import Bid, WorkItem
from .generators.estimate import generate_estimate_pdf
from .generators.work_act import generate_work_act_pdf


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
