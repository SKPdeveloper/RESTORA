from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q
from core.models import Order, Tender, Bid, WorkItem, Payment, ProjectBalance
from decimal import Decimal


def landing_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:dashboard_home')
    return render(request, 'dashboard/landing.html')


@login_required
def home_view(request):
    user = request.user
    if user.role == 'client':
        return _client_dashboard(request, user)
    elif user.role == 'master':
        return _master_dashboard(request, user)
    elif user.role == 'manager':
        return _manager_dashboard(request, user)
    return render(request, 'dashboard/home.html')


def _client_dashboard(request, user):
    orders = Order.objects.filter(client=user)
    active_orders = orders.filter(status__in=['in_progress', 'assigned'])
    tender_orders = orders.filter(status='in_tender')
    completed_orders = orders.filter(status='completed')

    balance_agg = ProjectBalance.objects.filter(order__client=user).aggregate(
        dep=Sum('deposited'),
        out=Sum('paid_out'),
        held=Sum('held'),
    )
    total_balance = (
        (balance_agg['dep'] or Decimal('0'))
        - (balance_agg['out'] or Decimal('0'))
        - (balance_agg['held'] or Decimal('0'))
    )

    context = {
        'orders': orders[:6],
        'active_count': active_orders.count(),
        'tender_count': tender_orders.count(),
        'completed_count': completed_orders.count(),
        'total_balance': total_balance,
    }
    return render(request, 'dashboard/client_home.html', context)


def _master_dashboard(request, user):
    if not user.is_verified:
        return render(request, 'dashboard/master_unverified.html')

    bids = Bid.objects.filter(master=user)
    drafts = bids.filter(status='draft')
    submitted = bids.filter(status='submitted')
    won = bids.filter(status='accepted')
    archived = bids.filter(tender__status='archived')

    active_tenders = Tender.objects.filter(status='open')

    context = {
        'drafts': drafts,
        'submitted': submitted,
        'won': won,
        'archived': archived,
        'active_tenders': active_tenders[:6],
    }
    return render(request, 'dashboard/master_home.html', context)


def _manager_dashboard(request, user):
    active_tenders = Tender.objects.filter(status__in=['open', 'closed', 'review']).count()
    pending_masters = user.__class__.objects.filter(role='master', is_verified=False).count()
    awaiting_award = Tender.objects.filter(status__in=['closed', 'review']).count()
    in_progress = Order.objects.filter(status='in_progress').count()
    problematic = Order.objects.filter(status='in_progress').count()

    monthly_commission = Payment.objects.filter(
        payment_type='commission',
        initiated_at__month__gte=1
    ).aggregate(s=Sum('amount'))['s'] or 0

    context = {
        'active_tenders': active_tenders,
        'pending_masters': pending_masters,
        'awaiting_award': awaiting_award,
        'in_progress': in_progress,
        'problematic': problematic,
        'monthly_commission': monthly_commission,
        'recent_orders': Order.objects.select_related('client').order_by('-created_at')[:8],
        'recent_tenders': Tender.objects.order_by('-created_at')[:8],
    }
    return render(request, 'dashboard/manager_home.html', context)
