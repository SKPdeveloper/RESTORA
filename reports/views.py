from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.db.models import Sum, Count, Avg, Q
from django.contrib import messages

from core.permissions import ManagerRequiredMixin
from core.models import Order, Bid, WorkItem, MaterialItem, Payment, Tender, User


class ReportListView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/report_list.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['orders_count'] = Order.objects.count()
        ctx['tenders_count'] = Tender.objects.count()
        ctx['bids_count'] = Bid.objects.count()
        ctx['payments_total'] = Payment.objects.filter(status='completed').aggregate(s=Sum('amount'))['s'] or 0
        return ctx


class ProjectReportView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/project_report.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['orders'] = Order.objects.select_related('client', 'heritage_category').prefetch_related('balance', 'payments').all()
        return ctx


class MastersReportView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/masters_report.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['masters'] = User.objects.filter(role='master').annotate(
            bids_count=Count('bids'),
            wins_count=Count('bids', filter=Q(bids__status='accepted')),
        )
        return ctx


class FinanceReportView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/finance_report.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['payments'] = Payment.objects.filter(status='completed').select_related('order', 'from_user', 'to_user')
        ctx['total_deposits'] = Payment.objects.filter(payment_type='deposit', status='completed').aggregate(s=Sum('amount'))['s'] or 0
        ctx['total_tranches'] = Payment.objects.filter(payment_type='tranche', status='completed').aggregate(s=Sum('amount'))['s'] or 0
        ctx['total_commission'] = Payment.objects.filter(payment_type='commission', status='completed').aggregate(s=Sum('amount'))['s'] or 0
        return ctx
