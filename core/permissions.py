from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages


class RoleRequiredMixin(LoginRequiredMixin):
    """Базовий міксин — вимагає певну роль."""
    required_role = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.role != self.required_role:
            raise PermissionDenied(
                f'Доступ дозволено лише для ролі: '
                f'{self.required_role}'
            )
        return super().dispatch(request, *args, **kwargs)


class ClientRequiredMixin(RoleRequiredMixin):
    required_role = 'client'


class ManagerRequiredMixin(RoleRequiredMixin):
    required_role = 'manager'


class MasterRequiredMixin(RoleRequiredMixin):
    required_role = 'master'


class VerifiedMasterRequiredMixin(MasterRequiredMixin):
    """Для дій, що потребують верифікованого Майстра."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.role != 'master':
            raise PermissionDenied('Доступ дозволено лише для ролі: master')
        if not request.user.is_verified:
            messages.warning(request,
                'Ваш профіль очікує верифікації менеджером.')
            return redirect('dashboard:dashboard_home')
        # Перестрибуємо MasterRequiredMixin — перевірки вже виконані
        from django.contrib.auth.mixins import LoginRequiredMixin
        return LoginRequiredMixin.dispatch(self, request, *args, **kwargs)
