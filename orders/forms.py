from django import forms
from core.models import Order, OrderAttachment, HeritageCategory
from django_ckeditor_5.widgets import CKEditor5Widget


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['title', 'description', 'object_address', 'object_built_year',
                  'heritage_category', 'object_area_sqm', 'budget_min', 'budget_max', 'deadline']
        labels = {
            'title': 'Назва замовлення',
            'description': 'Опис',
            'object_address': "Адреса об'єкта",
            'object_built_year': 'Рік побудови',
            'heritage_category': "Категорія пам'ятки",
            'object_area_sqm': 'Площа (кв.м)',
            'budget_min': 'Мінімальний бюджет',
            'budget_max': 'Максимальний бюджет',
            'deadline': 'Дата завершення',
        }
        widgets = {
            'description': CKEditor5Widget(config_name='extends'),
            'deadline': forms.TextInput(attrs={'class': 'form-control flatpickr-date', 'placeholder': 'дд.мм.рррр', 'autocomplete': 'off'}),
            'budget_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'budget_max': forms.NumberInput(attrs={'class': 'form-control'}),
            'object_built_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'object_area_sqm': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in self.Meta.widgets:
                self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['heritage_category'].widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned = super().clean()
        bmin = cleaned.get('budget_min')
        bmax = cleaned.get('budget_max')
        if bmin and bmax and bmin > bmax:
            raise forms.ValidationError('Мінімальний бюджет не може перевищувати максимальний.')
        return cleaned


class OrderAttachmentForm(forms.ModelForm):
    class Meta:
        model = OrderAttachment
        fields = ['file', 'caption']
        labels = {
            'file': 'Файл',
            'caption': 'Підпис',
        }
        widgets = {
            'caption': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }
