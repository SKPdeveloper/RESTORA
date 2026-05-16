from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.db.models import Sum, Count, Avg, Q
from django.contrib import messages
from django.contrib.contenttypes.models import ContentType

from core.permissions import ManagerRequiredMixin
from core.models import Order, Bid, WorkItem, MaterialItem, Payment, Tender, User, MasterProfile, PortfolioItem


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


class TenderReportView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/tender_report.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenders = Tender.objects.select_related('order').annotate(
            bids_count=Count('bids'),
        ).order_by('-created_at')
        ctx['tenders'] = tenders
        ctx['total_tenders'] = tenders.count()
        ctx['awarded_count'] = tenders.filter(status=Tender.Status.AWARDED).count()
        ctx['cancelled_count'] = tenders.filter(status=Tender.Status.ARCHIVED).count()
        total = ctx['total_tenders']
        if total > 0:
            avg = tenders.aggregate(a=Avg('bids_count'))['a'] or 0
            ctx['avg_bids'] = round(avg, 1)
            ctx['conversion_rate'] = round(ctx['awarded_count'] / total * 100, 1)
        else:
            ctx['avg_bids'] = 0
            ctx['conversion_rate'] = 0
        return ctx


class PortfolioReportView(ManagerRequiredMixin, TemplateView):
    template_name = 'reports/portfolio_report.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        masters = list(
            User.objects.filter(role='master').select_related('master_profile').order_by('username')
        )
        master_profile_ct = ContentType.objects.get_for_model(MasterProfile)
        # Отримуємо всі portfolio items для master profiles одним запитом
        master_profile_ids = [
            m.master_profile.pk for m in masters if hasattr(m, 'master_profile') and m.master_profile
        ]
        portfolio_qs = PortfolioItem.objects.filter(
            content_type=master_profile_ct,
            object_id__in=master_profile_ids,
        ).values('object_id').annotate(cnt=Count('id'))
        portfolio_map = {row['object_id']: row['cnt'] for row in portfolio_qs}
        for master in masters:
            profile = getattr(master, 'master_profile', None)
            master.portfolio_count = portfolio_map.get(profile.pk, 0) if profile else 0
        ctx['masters'] = masters
        ctx['total_items'] = PortfolioItem.objects.filter(
            content_type=master_profile_ct,
            object_id__in=master_profile_ids,
        ).count()
        return ctx
