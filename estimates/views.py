from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, UpdateView, ListView
from django.db import transaction
from django.db.models import Count, Q

from core.models import WorkItem, WorkPhotoReport, MaterialItem, WorkMaterialUsage, Order, AuditLog
from core.permissions import ClientRequiredMixin, MasterRequiredMixin
from core.audit_utils import log_event


@login_required
def work_item_status(request, pk, status):
    item = get_object_or_404(WorkItem, pk=pk)
    order = item.estimate.bid.tender.order
    user = request.user

    valid = False
    if user.role == 'master' and item.estimate.bid.master == user:
        if status == 'in_progress' and item.status in [WorkItem.Status.PLANNED, WorkItem.Status.REWORK]:
            item.status = WorkItem.Status.IN_PROGRESS
            from django.utils import timezone
            item.started_at = timezone.now()
            valid = True
        elif status == 'done_master' and item.status == WorkItem.Status.IN_PROGRESS:
            item.status = WorkItem.Status.DONE_BY_MASTER
            item.completed_by_master_at = timezone.now()
            valid = True
    elif user.role == 'client' and order.client == user:
        if status == 'accepted' and item.status == WorkItem.Status.DONE_BY_MASTER:
            item.status = WorkItem.Status.ACCEPTED
            from django.utils import timezone
            item.accepted_at = timezone.now()
            valid = True
        elif status == 'rework' and item.status == WorkItem.Status.DONE_BY_MASTER:
            item.status = WorkItem.Status.REWORK
            item.rework_comment = request.POST.get('comment', '')
            valid = True

    if valid:
        item.save()
        # Автоматичний перехід Order: ASSIGNED → IN_PROGRESS коли майстер розпочинає першу роботу
        if item.status == WorkItem.Status.IN_PROGRESS and order.status == Order.Status.ASSIGNED:
            order.status = Order.Status.IN_PROGRESS
            order.save()
        if item.status == WorkItem.Status.ACCEPTED:
            log_event(
                AuditLog.Event.WORK_ACCEPTED,
                user,
                f'Прийнято роботу: {item.name}',
                request,
                work_item_id=item.pk,
                order_id=order.pk,
            )
        elif item.status == WorkItem.Status.REWORK:
            log_event(
                AuditLog.Event.WORK_REWORK,
                user,
                f'На переробку: {item.name}',
                request,
                work_item_id=item.pk,
                order_id=order.pk,
                comment=item.rework_comment,
            )
        messages.success(request, f'Статус оновлено: {item.get_status_display()}')
    return redirect('orders:order_detail', pk=order.pk)


class WorkPhotoUploadView(MasterRequiredMixin, CreateView):
    model = WorkPhotoReport
    fields = ['photo', 'caption', 'is_hidden_work']
    template_name = 'estimates/photo_upload.html'

    def dispatch(self, request, *args, **kwargs):
        self.work_item = get_object_or_404(WorkItem, pk=kwargs['work_pk'])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        photo = form.save(commit=False)
        photo.work_item = self.work_item
        photo.save()
        messages.success(self.request, 'Фото додано.')
        return redirect('orders:order_detail', pk=self.work_item.estimate.bid.tender.order.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['work_item'] = self.work_item
        return ctx


@login_required
def material_item_status(request, pk, status):
    item = get_object_or_404(MaterialItem, pk=pk)
    order = item.estimate.bid.tender.order
    user = request.user

    valid = False
    if user.role == 'master' and item.estimate.bid.master == user:
        valid_statuses = ['ordered', 'delivered', 'in_use', 'consumed']
        if status in valid_statuses:
            item.status = status
            valid = True
        if status == 'consumed':
            item.quantity_consumed = item.quantity_planned

    if valid:
        item.save()
        messages.success(request, f'Статус матеріалу оновлено: {item.get_status_display()}')
    return redirect('orders:order_detail', pk=order.pk)


@login_required
def work_in_progress(request):
    user = request.user
    base_qs = Order.objects.filter(status='in_progress').prefetch_related(
        'tender__awarded_bid__estimate__work_items__photos',
        'tender__awarded_bid__estimate__material_items',
    ).annotate(
        total_work=Count('tender__awarded_bid__estimate__work_items'),
        accepted_work=Count(
            'tender__awarded_bid__estimate__work_items',
            filter=Q(tender__awarded_bid__estimate__work_items__status='accepted'),
        ),
        pending_review=Count(
            'tender__awarded_bid__estimate__work_items',
            filter=Q(tender__awarded_bid__estimate__work_items__status='done_master'),
        ),
    )

    if user.role == 'master':
        orders = base_qs.filter(tender__awarded_bid__master=user)
    elif user.role == 'client':
        orders = base_qs.filter(client=user)
    else:
        orders = base_qs

    return render(request, 'estimates/in_progress.html', {'orders': orders})


@login_required
def material_usage_add(request, material_pk):
    material = get_object_or_404(MaterialItem, pk=material_pk)
    order = material.estimate.bid.tender.order
    user = request.user
    if user.role == 'master' and material.estimate.bid.master == user:
        if request.method == 'POST':
            work_pk = request.POST.get('work_item')
            qty = request.POST.get('quantity_used')
            note = request.POST.get('note', '')
            if work_pk and qty:
                try:
                    qty = float(qty)
                except ValueError:
                    messages.error(request, 'Некоректна кількість.')
                    return redirect('orders:order_detail', pk=order.pk)
                if qty <= 0:
                    messages.error(request, 'Кількість повинна бути більше нуля.')
                    return redirect('orders:order_detail', pk=order.pk)
                work = get_object_or_404(WorkItem, pk=work_pk, estimate=material.estimate)
                WorkMaterialUsage.objects.update_or_create(
                    work_item=work,
                    material_item=material,
                    defaults={'quantity_used': qty, 'note': note},
                )
                material.quantity_consumed += qty
                if material.quantity_consumed >= material.quantity_planned:
                    material.status = MaterialItem.Status.CONSUMED
                else:
                    material.status = MaterialItem.Status.IN_USE
                material.save()
                messages.success(request, 'Витрату матеріалу зафіксовано.')
    return redirect('orders:order_detail', pk=order.pk)
