from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model
from core.models import ClientProfile, MasterProfile, Specialization, PortfolioItem

User = get_user_model()


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Ім\'я користувача'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control', 'placeholder': 'Пароль'
    }))


class ClientRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control', 'placeholder': 'Email'
    }))
    entity_type = forms.ChoiceField(choices=ClientProfile.EntityType.choices, widget=forms.Select(attrs={
        'class': 'form-select'
    }))

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if hasattr(self.fields[field], 'widget') and isinstance(self.fields[field].widget, (forms.TextInput, forms.PasswordInput)):
                self.fields[field].widget.attrs.setdefault('class', 'form-control')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CLIENT
        if commit:
            user.save()
            ClientProfile.objects.create(user=user, entity_type=self.cleaned_data['entity_type'])
        return user


class MasterRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control', 'placeholder': 'Email'
    }))
    full_name = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Повне ім\'я / назва'
    }))
    legal_status = forms.ChoiceField(choices=MasterProfile.LegalStatus.choices, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    specializations = forms.ModelMultipleChoiceField(
        queryset=Specialization.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if hasattr(self.fields[field], 'widget') and isinstance(self.fields[field].widget, (forms.TextInput, forms.PasswordInput)):
                self.fields[field].widget.attrs.setdefault('class', 'form-control')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.MASTER
        if commit:
            user.save()
            profile = MasterProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'],
                legal_status=self.cleaned_data['legal_status'],
            )
            profile.specializations.set(self.cleaned_data['specializations'])
        return user


class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = ['entity_type', 'full_name', 'passport_series', 'passport_number', 'inn',
                  'company_name', 'edrpou', 'legal_address', 'director_name',
                  'contact_email', 'contact_phone', 'bio']
        widgets = {
            'bio': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['entity_type'].widget.attrs['class'] = 'form-select'


class MasterProfileForm(forms.ModelForm):
    specializations = forms.ModelMultipleChoiceField(
        queryset=Specialization.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = MasterProfile
        fields = ['full_name', 'inn', 'legal_status', 'company_name', 'edrpou',
                  'years_experience', 'bio', 'contact_phone', 'region', 'specializations']
        widgets = {
            'bio': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field != 'specializations':
                self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['legal_status'].widget.attrs['class'] = 'form-select'


class PortfolioItemForm(forms.ModelForm):
    class Meta:
        model = PortfolioItem
        fields = ['item_type', 'title', 'description', 'text_content', 'image_file',
                  'video_file', 'pdf_file', 'embed_url', 'external_link',
                  'project_year', 'project_location', 'order']
        widgets = {
            'description': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['item_type'].widget.attrs['class'] = 'form-select'
