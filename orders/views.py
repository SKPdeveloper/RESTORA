from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView
from django.db.models import Q

from core.permissions import ClientRequiredMixin, ManagerRequiredMixin
from core.mixins import OwnershipMixin
from core.models import Order, Tender, OrderAttachment
from .forms import OrderForm, OrderAttachmentForm


class OrderListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/order_list.html'
    context_object_name = 'orders'
    paginate_by = 10

    def get_queryset(self):
        user = self.request.user
        if user.role == 'manager':
            return Order.objects.select_related('client', 'heritage_category').order_by('-created_at')
        return Order.objects.filter(client=user).order_by('-created_at')


class OrderCreateView(ClientRequiredMixin, CreateView):
    model = Order
    form_class = OrderForm
    template_name = 'orders/order_form.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role == 'client':
            profile = getattr(request.user, 'client_profile', None)
            if profile is None or not profile.is_profile_complete:
                messages.warning(
                    request,
                    'Будь ласка, заповніть профіль перед створенням замовлення.',
                )
                return redirect('accounts:profile')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        order = form.save(commit=False)
        order.client = self.request.user
        import datetime
        order.code = f"ORD-{datetime.datetime.now().year}-{Order.objects.count() + 1:05d}"
        order.status = Order.Status.DRAFT
        order.save()
        messages.success(self.request, 'Замовлення створено.')
        return redirect('orders:order_detail', pk=order.pk)


class OrderUpdateView(LoginRequiredMixin, UpdateView):
    model = Order
    form_class = OrderForm
    template_name = 'orders/order_form.html'

    def get_queryset(self):
        user = self.request.user
        if user.role == 'manager':
            return Order.objects.all()
        return Order.objects.filter(client=user)

    def form_valid(self, form):
        messages.success(self.request, 'Замовлення оновлено.')
        return super().form_valid(form)


class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_detail.html'
    context_object_name = 'order'

    def get_queryset(self):
        user = self.request.user
        if user.role == 'manager':
            return Order.objects.all()
        if user.role == 'master':
            return Order.objects.filter(tender__awarded_bid__master=user)
        return Order.objects.filter(client=user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['attachment_form'] = OrderAttachmentForm()
        return ctx


class OrderDeleteView(ClientRequiredMixin, DeleteView):
    model = Order
    template_name = 'orders/order_confirm_delete.html'
    success_url = reverse_lazy('orders:order_list')

    def get_queryset(self):
        return Order.objects.filter(client=self.request.user, status=Order.Status.DRAFT)


@login_required
def order_submit(request, pk):
    order = get_object_or_404(Order, pk=pk, client=request.user)
    if order.status == Order.Status.DRAFT:
        order.status = Order.Status.SUBMITTED
        order.save()
        messages.success(request, 'Замовлення подано на розгляд.')
    return redirect('orders:order_detail', pk=pk)


@login_required
def order_complete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.user.role != 'manager':
        messages.error(request, 'Немає прав.')
        return redirect('orders:order_detail', pk=pk)
    if order.status != Order.Status.IN_PROGRESS:
        messages.warning(request, 'Проєкт не знаходиться у виконанні.')
        return redirect('orders:order_detail', pk=pk)
    order.status = Order.Status.COMPLETED
    order.save()
    if hasattr(order, 'tender') and order.tender.status == Tender.Status.AWARDED:
        order.tender.status = Tender.Status.ARCHIVED
        order.tender.save()
    messages.success(request, 'Проєкт завершено. Тендер архівовано.')
    return redirect('orders:order_detail', pk=pk)


class OrderAttachmentCreateView(ClientRequiredMixin, CreateView):
    model = OrderAttachment
    form_class = OrderAttachmentForm
    template_name = 'orders/attachment_form.html'

    def form_valid(self, form):
        order = get_object_or_404(Order, pk=self.kwargs['order_pk'], client=self.request.user)
        att = form.save(commit=False)
        att.order = order
        att.save()
        messages.success(self.request, 'Вкладення додано.')
        return redirect('orders:order_detail', pk=order.pk)
