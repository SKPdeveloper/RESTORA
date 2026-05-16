from django.views.generic import View
from django.shortcuts import redirect
from django.contrib import messages


class OwnershipMixin:
    """Міксин для перевірки власності на об'єкт."""
    owner_field = 'user'

    def get_object(self):
        self.object = super().get_object()
        return self.object

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        owner = getattr(obj, self.owner_field, None)
        if owner and owner != request.user and not request.user.role == 'manager':
            messages.error(request, 'У вас немає прав на цей об\'єкт.')
            return redirect('dashboard:dashboard_home')
        return super().dispatch(request, *args, **kwargs)
