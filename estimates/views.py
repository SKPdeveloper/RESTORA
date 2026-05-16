from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, UpdateView, ListView
from django.db import transaction

from core.models import WorkItem, WorkPhotoReport, MaterialItem, WorkMaterialUsage, Order
from core.permissions import ClientRequiredMixin, MasterRequiredMixin


@login_required
def work_item_status(request, pk, status):
    item = get_object_or_404(WorkItem, pk=pk)
    order = item.estimate.bid.tender.order
    user = request.user

    valid = False
    if user.role == 'master' and item.estimate.bid.master == user:
        if status == 'in_progress' and item.status == WorkItem.Status.PLANNED:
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
                    work = get_object_or_404(WorkItem, pk=work_pk, estimate=material.estimate)
                    WorkMaterialUsage.objects.create(
                        work_item=work,
                        material_item=material,
                        quantity_used=qty,
                        note=note,
                    )
                    material.quantity_consumed += qty
                    if material.quantity_consumed >= material.quantity_planned:
                        material.status = MaterialItem.Status.CONSUMED
                    else:
                        material.status = MaterialItem.Status.IN_USE
                    material.save()
                    messages.success(request, 'Витрату матеріалу зафіксовано.')
                except Exception as e:
                    messages.error(request, str(e))
    return redirect('orders:order_detail', pk=order.pk)
