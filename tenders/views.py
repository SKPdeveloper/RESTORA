from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView
from django.db.models import Q
from django.utils import timezone
from decimal import Decimal, InvalidOperation
import datetime

from core.permissions import ManagerRequiredMixin, MasterRequiredMixin, VerifiedMasterRequiredMixin
from core.models import Tender, Bid, Estimate, WorkItem, MaterialItem, Order, AuditLog
from core.audit_utils import log_event
from .forms import TenderForm, BidForm, WorkItemForm, MaterialItemForm


class TenderListView(LoginRequiredMixin, ListView):
    model = Tender
    template_name = 'tenders/tender_list.html'
    context_object_name = 'tenders'
    paginate_by = 10

    def get_queryset(self):
        user = self.request.user
        if user.role == 'master':
            return Tender.objects.filter(status='open').order_by('-created_at')
        return Tender.objects.select_related('order').order_by('-created_at')


class TenderDetailView(LoginRequiredMixin, DetailView):
    model = Tender
    template_name = 'tenders/tender_detail.html'
    context_object_name = 'tender'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        tender = self.object
        ctx['can_bid'] = user.role == 'master' and user.is_verified and tender.status == 'open'
        ctx['user_bid'] = tender.bids.filter(master=user).first() if user.role == 'master' else None
        if user.role == 'manager' or (tender.status != 'open' and tender.order.client == user):
            ctx['bids'] = tender.bids.select_related('master').all()
        else:
            ctx['bids'] = tender.bids.filter(master=user).select_related('master')
        ctx['work_form'] = WorkItemForm()
        ctx['material_form'] = MaterialItemForm()
        return ctx


class TenderCreateView(ManagerRequiredMixin, CreateView):
    model = Tender
    form_class = TenderForm
    template_name = 'tenders/tender_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.order = get_object_or_404(Order, pk=self.kwargs['order_pk'])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        tender = form.save(commit=False)
        tender.order = self.order
        tender.code = f"TND-{datetime.datetime.now().year}-{Tender.objects.count() + 1:05d}"
        tender.created_by = self.request.user
        tender.status = Tender.Status.DRAFT
        tender.save()
        self.order.status = Order.Status.IN_TENDER
        self.order.save()
        messages.success(self.request, 'Тендер створено.')
        return redirect('tenders:tender_detail', pk=tender.pk)


@login_required
def tender_publish(request, pk):
    tender = get_object_or_404(Tender, pk=pk)
    if request.user.role == 'manager' and tender.status == Tender.Status.DRAFT:
        tender.status = Tender.Status.OPEN
        tender.save()
        messages.success(request, 'Тендер опубліковано.')
    return redirect('tenders:tender_detail', pk=pk)


@login_required
def tender_close_bids(request, pk):
    tender = get_object_or_404(Tender, pk=pk)
    if request.user.role == 'manager' and tender.status == Tender.Status.OPEN:
        tender.status = Tender.Status.CLOSED_FOR_BIDS
        tender.save()
        messages.success(request, 'Прийом заявок завершено.')
    return redirect('tenders:tender_detail', pk=pk)


@login_required
def tender_set_review(request, pk):
    tender = get_object_or_404(Tender, pk=pk)
    if request.user.role == 'manager' and tender.status == Tender.Status.CLOSED_FOR_BIDS:
        tender.status = Tender.Status.UNDER_REVIEW
        tender.save()
        messages.success(request, 'Тендер переведено на розгляд.')
    return redirect('tenders:tender_detail', pk=pk)


@login_required
def tender_archive(request, pk):
    tender = get_object_or_404(Tender, pk=pk)
    if request.user.role == 'manager' and tender.status == Tender.Status.AWARDED:
        tender.status = Tender.Status.ARCHIVED
        tender.save()
        messages.success(request, 'Тендер архівовано.')
    return redirect('tenders:tender_detail', pk=pk)


@login_required
def bid_withdraw(request, pk):
    bid = get_object_or_404(Bid, pk=pk)
    if request.user == bid.master and bid.status in [Bid.Status.DRAFT, Bid.Status.SUBMITTED]:
        if bid.tender.status == Tender.Status.OPEN:
            bid.status = Bid.Status.WITHDRAWN
            bid.save()
            messages.info(request, 'Заявку відкликано.')
        else:
            messages.error(request, 'Відкликати можна лише під час активного тендеру.')
    return redirect('tenders:tender_detail', pk=bid.tender.pk)


@login_required
def tender_award(request, pk, bid_pk):
    tender = get_object_or_404(Tender, pk=pk)
    bid = get_object_or_404(Bid, pk=bid_pk, tender=tender)
    if request.user.role == 'manager' and tender.status in [
        Tender.Status.CLOSED_FOR_BIDS, Tender.Status.UNDER_REVIEW
    ]:
        tender.status = Tender.Status.AWARDED
        tender.awarded_bid = bid
        tender.save()
        bid.status = Bid.Status.ACCEPTED
        bid.save()
        # відхилити інші
        tender.bids.exclude(pk=bid_pk).update(status=Bid.Status.REJECTED)
        # оновити замовлення
        tender.order.status = Order.Status.ASSIGNED
        tender.order.save()
        log_event(
            AuditLog.Event.TENDER_AWARDED,
            request.user,
            f'Тендер {tender.code} присуджено майстру {bid.master.username}',
            request,
            tender_id=tender.pk,
            bid_id=bid.pk,
            master=bid.master.username,
            amount=str(bid.total_amount),
        )
        messages.success(request, f'Тендер присуджено: {bid.master.username}')
    return redirect('tenders:tender_detail', pk=pk)


class BidCreateView(VerifiedMasterRequiredMixin, CreateView):
    model = Bid
    form_class = BidForm
    template_name = 'tenders/bid_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.tender = get_object_or_404(Tender, pk=self.kwargs['tender_pk'])
        if self.tender.status != 'open':
            messages.error(request, 'Прийом заявок завершено.')
            return redirect('tenders:tender_detail', pk=self.tender.pk)
        if Bid.objects.filter(tender=self.tender, master=request.user).exists():
            messages.warning(request, 'Ви вже подали заявку на цей тендер.')
            return redirect('tenders:tender_detail', pk=self.tender.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        bid = form.save(commit=False)
        bid.tender = self.tender
        bid.master = self.request.user
        bid.status = Bid.Status.DRAFT
        bid.save()
        Estimate.objects.get_or_create(bid=bid)
        messages.success(self.request, 'Заявку створено. Заповніть кошторис.')
        return redirect('tenders:bid_detail', pk=bid.pk)


class BidDetailView(LoginRequiredMixin, DetailView):
    model = Bid
    template_name = 'tenders/bid_detail.html'
    context_object_name = 'bid'

    def get_queryset(self):
        user = self.request.user
        if user.role == 'manager':
            return Bid.objects.all()
        return Bid.objects.filter(master=user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['work_form'] = WorkItemForm(prefix='w')
        ctx['material_form'] = MaterialItemForm(prefix='m')
        ctx['work_items'] = self.object.estimate.work_items.select_related('category').all()
        ctx['material_items'] = self.object.estimate.material_items.select_related('category').all()
        ctx['total_works'] = sum(i.total_amount for i in ctx['work_items'])
        ctx['total_materials'] = sum(i.total_amount for i in ctx['material_items'])
        bid = self.object
        reserve_amount = ctx['total_works'] * bid.reserve_percent / Decimal('100')
        inflation_amount = ctx['total_materials'] * bid.inflation_percent / Decimal('100')
        ctx['reserve_amount'] = reserve_amount
        ctx['inflation_amount'] = inflation_amount
        ctx['total'] = ctx['total_works'] + ctx['total_materials'] + reserve_amount + inflation_amount
        order = self.object.tender.order
        ctx['budget_min'] = order.budget_min
        ctx['budget_max'] = order.budget_max
        return ctx


class MyBidsView(MasterRequiredMixin, ListView):
    model = Bid
    template_name = 'tenders/my_bids.html'
    context_object_name = 'bids'

    def get_queryset(self):
        return Bid.objects.filter(master=self.request.user).select_related('tender').order_by('-created_at')


@login_required
def bid_update_reserves(request, pk):
    bid = get_object_or_404(Bid, pk=pk)
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        return redirect('tenders:bid_detail', pk=pk)
    try:
        reserve = Decimal(request.POST.get('reserve_percent', '15').replace(',', '.'))
        inflation = Decimal(request.POST.get('inflation_percent', '7').replace(',', '.'))
        if Decimal('0') <= reserve <= Decimal('100'):
            bid.reserve_percent = reserve
        if Decimal('0') <= inflation <= Decimal('100'):
            bid.inflation_percent = inflation
        bid.save()
    except InvalidOperation:
        messages.error(request, 'Некоректне значення відсотка.')
    return redirect('tenders:bid_detail', pk=pk)


@login_required
def bid_submit(request, pk):
    bid = get_object_or_404(Bid, pk=pk)
    if request.user == bid.master and bid.status == Bid.Status.DRAFT:
        bid.status = Bid.Status.SUBMITTED
        bid.submitted_at = timezone.now()
        reserve_amount = bid.total_works_amount * bid.reserve_percent / Decimal('100')
        inflation_amount = bid.total_materials_amount * bid.inflation_percent / Decimal('100')
        bid.total_amount = bid.total_works_amount + bid.total_materials_amount + reserve_amount + inflation_amount
        bid.save()
        log_event(
            AuditLog.Event.BID_SUBMITTED,
            request.user,
            f'Заявку подано на тендер {bid.tender.code}',
            request,
            bid_id=bid.pk,
            tender_id=bid.tender.pk,
            amount=str(bid.total_amount),
        )
        messages.success(request, 'Заявку подано.')
    return redirect('tenders:bid_detail', pk=pk)


@login_required
def work_item_add(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        return redirect('tenders:bid_detail', pk=bid_pk)
    form = WorkItemForm(request.POST or None, prefix='w')
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.estimate = bid.estimate
        item.total_amount = item.quantity * item.price_per_unit
        item.save()
        bid.total_works_amount = sum(i.total_amount for i in bid.estimate.work_items.all())
        bid.save()
        messages.success(request, 'Роботу додано.')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f'{form.fields[field].label}: {error}')
    return redirect('tenders:bid_detail', pk=bid_pk)


@login_required
def material_item_add(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        return redirect('tenders:bid_detail', pk=bid_pk)
    form = MaterialItemForm(request.POST or None, prefix='m')
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.estimate = bid.estimate
        item.total_amount = item.quantity_planned * item.price_per_unit
        item.save()
        bid.total_materials_amount = sum(i.total_amount for i in bid.estimate.material_items.all())
        bid.save()
        messages.success(request, 'Матеріал додано.')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f'{form.fields[field].label}: {error}')
    return redirect('tenders:bid_detail', pk=bid_pk)


@login_required
def work_item_delete(request, pk):
    item = get_object_or_404(WorkItem, pk=pk)
    bid = item.estimate.bid
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        messages.error(request, 'Видалення недоступне.')
        return redirect('tenders:bid_detail', pk=bid.pk)
    item.delete()
    bid.total_works_amount = sum(i.total_amount for i in bid.estimate.work_items.all())
    bid.save()
    messages.success(request, 'Роботу видалено.')
    return redirect('tenders:bid_detail', pk=bid.pk)


@login_required
def material_item_delete(request, pk):
    item = get_object_or_404(MaterialItem, pk=pk)
    bid = item.estimate.bid
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        messages.error(request, 'Видалення недоступне.')
        return redirect('tenders:bid_detail', pk=bid.pk)
    item.delete()
    bid.total_materials_amount = sum(i.total_amount for i in bid.estimate.material_items.all())
    bid.save()
    messages.success(request, 'Матеріал видалено.')
    return redirect('tenders:bid_detail', pk=bid.pk)
