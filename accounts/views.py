from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, UpdateView, ListView, DeleteView
from django.urls import reverse_lazy
from django.contrib.contenttypes.models import ContentType
from django.views.decorators.http import require_POST

from core.permissions import ClientRequiredMixin, MasterRequiredMixin, ManagerRequiredMixin
from core.models import ClientProfile, MasterProfile, PortfolioItem, AuditLog, User
from core.audit_utils import log_event
from .forms import (
    LoginForm, ClientRegisterForm, MasterRegisterForm,
    ClientProfileForm, MasterProfileForm, PortfolioItemForm,
)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:dashboard_home')
    form = LoginForm(data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        log_event(
            AuditLog.Event.LOGIN,
            user,
            f'Вхід: {user.username}',
            request,
        )
        return redirect('dashboard:dashboard_home')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Ви вийшли з системи.')
    return redirect('dashboard:landing')


class ClientRegisterView(CreateView):
    form_class = ClientRegisterForm
    template_name = 'accounts/register_client.html'
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        messages.success(self.request, 'Реєстрація успішна! Увійдіть в систему.')
        return super().form_valid(form)


class MasterRegisterView(CreateView):
    form_class = MasterRegisterForm
    template_name = 'accounts/register_master.html'
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        messages.success(self.request, 'Реєстрація успішна! Очікуйте верифікації.')
        return super().form_valid(form)


@login_required
def profile_view(request):
    if request.user.role == 'client':
        profile, _ = ClientProfile.objects.get_or_create(user=request.user)
        form_class = ClientProfileForm
    elif request.user.role == 'master':
        profile, _ = MasterProfile.objects.get_or_create(user=request.user)
        form_class = MasterProfileForm
    else:
        return render(request, 'accounts/profile.html', {'profile': None})

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            profile.is_profile_complete = True
            profile.save()
            messages.success(request, 'Профіль оновлено.')
            return redirect('accounts:profile')
    else:
        form = form_class(instance=profile)

    return render(request, 'accounts/profile.html', {
        'profile': profile,
        'form': form,
    })


class MasterVerificationListView(ManagerRequiredMixin, ListView):
    """Список майстрів для верифікації (менеджер)."""
    model = User
    template_name = 'accounts/master_verification.html'
    context_object_name = 'masters'

    def get_queryset(self):
        # Невери іковані спочатку, потім верифіковані
        return (
            User.objects
            .filter(role='master')
            .select_related('master_profile')
            .order_by('is_verified', 'date_joined')
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['pending_count'] = User.objects.filter(role='master', is_verified=False).count()
        return ctx


@require_POST
@login_required
def master_verify(request, pk):
    """Верифікація або відхилення майстра (тільки менеджер)."""
    if request.user.role != 'manager':
        messages.error(request, 'Немає прав.')
        return redirect('dashboard:dashboard_home')

    master = get_object_or_404(User, pk=pk, role='master')
    action = request.POST.get('action')

    if action == 'verify':
        master.is_verified = True
        master.save()
        messages.success(request, f'Майстра {master.username} верифіковано.')
    elif action == 'reject':
        master.is_verified = False
        master.save()
        messages.warning(request, f'Верифікацію майстра {master.username} скасовано.')
    else:
        messages.error(request, 'Невідома дія.')

    return redirect('accounts:master_verification')


class PortfolioListView(ListView):
    model = PortfolioItem
    template_name = 'accounts/portfolio_list.html'
    context_object_name = 'items'
    paginate_by = 12

    def get_queryset(self):
        user = get_object_or_404(
            self.request.user.__class__,
            pk=self.kwargs.get('user_id') or self.request.user.pk
        )
        if user.role == 'client':
            profile = user.client_profile
        else:
            profile = user.master_profile
        ct = ContentType.objects.get_for_model(profile)
        return PortfolioItem.objects.filter(content_type=ct, object_id=profile.pk)


class PortfolioCreateView(CreateView):
    model = PortfolioItem
    form_class = PortfolioItemForm
    template_name = 'accounts/portfolio_form.html'

    def form_valid(self, form):
        item = form.save(commit=False)
        if self.request.user.role == 'client':
            profile = self.request.user.client_profile
        else:
            profile = self.request.user.master_profile
        ct = ContentType.objects.get_for_model(profile)
        item.content_type = ct
        item.object_id = profile.pk
        item.save()
        messages.success(self.request, 'Елемент портфоліо додано.')
        return redirect('accounts:portfolio', user_id=self.request.user.pk)


class PortfolioDeleteView(DeleteView):
    model = PortfolioItem
    template_name = 'accounts/portfolio_confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy('accounts:portfolio', kwargs={'user_id': self.request.user.pk})

    def get_queryset(self):
        if self.request.user.role == 'client':
            profile = self.request.user.client_profile
        else:
            profile = self.request.user.master_profile
        ct = ContentType.objects.get_for_model(profile)
        return PortfolioItem.objects.filter(content_type=ct, object_id=profile.pk)
