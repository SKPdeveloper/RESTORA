from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView
from django.db.models import Q
from django.utils import timezone
import datetime

from core.permissions import ManagerRequiredMixin, MasterRequiredMixin, VerifiedMasterRequiredMixin
from core.models import Tender, Bid, Estimate, WorkItem, MaterialItem, Order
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
def tender_award(request, pk, bid_pk):
    tender = get_object_or_404(Tender, pk=pk)
    bid = get_object_or_404(Bid, pk=bid_pk, tender=tender)
    if request.user.role == 'manager' and tender.status == Tender.Status.CLOSED_FOR_BIDS:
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
        ctx['work_form'] = WorkItemForm()
        ctx['material_form'] = MaterialItemForm()
        ctx['work_items'] = self.object.estimate.work_items.select_related('category').all()
        ctx['material_items'] = self.object.estimate.material_items.select_related('category').all()
        ctx['total_works'] = sum(i.total_amount for i in ctx['work_items'])
        ctx['total_materials'] = sum(i.total_amount for i in ctx['material_items'])
        return ctx


class MyBidsView(MasterRequiredMixin, ListView):
    model = Bid
    template_name = 'tenders/my_bids.html'
    context_object_name = 'bids'

    def get_queryset(self):
        return Bid.objects.filter(master=self.request.user).select_related('tender').order_by('-created_at')


@login_required
def bid_submit(request, pk):
    bid = get_object_or_404(Bid, pk=pk)
    if request.user == bid.master and bid.status == Bid.Status.DRAFT:
        bid.status = Bid.Status.SUBMITTED
        bid.submitted_at = timezone.now()
        bid.total_amount = bid.total_works_amount + bid.total_materials_amount
        bid.save()
        messages.success(request, 'Заявку подано.')
    return redirect('tenders:bid_detail', pk=pk)


@login_required
def work_item_add(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        return redirect('tenders:bid_detail', pk=bid_pk)
    form = WorkItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.estimate = bid.estimate
        item.total_amount = item.quantity * item.price_per_unit
        item.save()
        bid.total_works_amount = sum(i.total_amount for i in bid.estimate.work_items.all())
        bid.save()
        messages.success(request, 'Роботу додано.')
    return redirect('tenders:bid_detail', pk=bid_pk)


@login_required
def material_item_add(request, bid_pk):
    bid = get_object_or_404(Bid, pk=bid_pk)
    if request.user != bid.master or bid.status != Bid.Status.DRAFT:
        return redirect('tenders:bid_detail', pk=bid_pk)
    form = MaterialItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.estimate = bid.estimate
        item.total_amount = item.quantity_planned * item.price_per_unit
        item.save()
        bid.total_materials_amount = sum(i.total_amount for i in bid.estimate.material_items.all())
        bid.save()
        messages.success(request, 'Матеріал додано.')
    return redirect('tenders:bid_detail', pk=bid_pk)
