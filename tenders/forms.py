from django import forms
from core.models import Tender, Bid, Estimate, WorkItem, MaterialItem, WorkCategory, MaterialCategory
from django_ckeditor_5.widgets import CKEditor5Widget


class TenderForm(forms.ModelForm):
    class Meta:
        model = Tender
        fields = ['title', 'tech_specification', 'evaluation_criteria',
                  'bids_open_at', 'bids_close_at', 'expected_start_date', 'expected_end_date']
        labels = {
            'title': 'Назва тендеру',
            'tech_specification': 'Технічне завдання',
            'evaluation_criteria': 'Критерії оцінки',
            'bids_open_at': 'Відкриття прийому заявок',
            'bids_close_at': 'Закриття прийому заявок',
            'expected_start_date': 'Очікуваний початок',
            'expected_end_date': 'Очікуване завершення',
        }
        widgets = {
            'tech_specification': CKEditor5Widget(config_name='extends'),
            'evaluation_criteria': CKEditor5Widget(config_name='extends'),
            'bids_open_at': forms.TextInput(attrs={'class': 'form-control flatpickr-datetime', 'placeholder': 'дд.мм.рррр гг:хх', 'autocomplete': 'off'}),
            'bids_close_at': forms.TextInput(attrs={'class': 'form-control flatpickr-datetime', 'placeholder': 'дд.мм.рррр гг:хх', 'autocomplete': 'off'}),
            'expected_start_date': forms.TextInput(attrs={'class': 'form-control flatpickr-date', 'placeholder': 'дд.мм.рррр', 'autocomplete': 'off'}),
            'expected_end_date': forms.TextInput(attrs={'class': 'form-control flatpickr-date', 'placeholder': 'дд.мм.рррр', 'autocomplete': 'off'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in self.Meta.widgets:
                self.fields[field].widget.attrs.setdefault('class', 'form-control')

    def clean(self):
        cleaned = super().clean()
        open_at = cleaned.get('bids_open_at')
        close_at = cleaned.get('bids_close_at')
        if open_at and close_at and open_at >= close_at:
            raise forms.ValidationError('Дата відкриття повинна бути раніше дати закриття.')
        return cleaned


class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ['cover_letter', 'proposed_start_date', 'proposed_end_date']
        labels = {
            'cover_letter': 'Супровідний лист',
            'proposed_start_date': 'Пропонована дата початку',
            'proposed_end_date': 'Пропонована дата завершення',
        }
        widgets = {
            'cover_letter': CKEditor5Widget(config_name='extends'),
            'proposed_start_date': forms.TextInput(attrs={'class': 'form-control flatpickr-date', 'placeholder': 'дд.мм.рррр', 'autocomplete': 'off'}),
            'proposed_end_date': forms.TextInput(attrs={'class': 'form-control flatpickr-date', 'placeholder': 'дд.мм.рррр', 'autocomplete': 'off'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in self.Meta.widgets:
                self.fields[field].widget.attrs.setdefault('class', 'form-control')


class WorkItemForm(forms.ModelForm):
    class Meta:
        model = WorkItem
        fields = ['category', 'name', 'description', 'unit', 'quantity', 'price_per_unit']
        labels = {
            'category': 'Категорія',
            'name': 'Назва роботи',
            'description': 'Опис',
            'unit': 'Одиниця виміру',
            'quantity': 'Кількість',
            'price_per_unit': 'Ціна за одиницю',
        }
        widgets = {
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'list': 'work-units-list',
                'autocomplete': 'off',
                'placeholder': 'м², пм, шт, год...',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in self.Meta.widgets:
                self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['category'].widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned = super().clean()
        q = cleaned.get('quantity', 0)
        p = cleaned.get('price_per_unit', 0)
        cleaned['total_amount'] = q * p
        return cleaned


class MaterialItemForm(forms.ModelForm):
    class Meta:
        model = MaterialItem
        fields = ['category', 'name', 'brand', 'technical_spec', 'unit', 'quantity_planned', 'price_per_unit']
        labels = {
            'category': 'Категорія',
            'name': 'Назва матеріалу',
            'brand': 'Виробник',
            'technical_spec': 'Технічна специфікація',
            'unit': 'Одиниця виміру',
            'quantity_planned': 'Кількість',
            'price_per_unit': 'Ціна за одиницю',
        }
        widgets = {
            'technical_spec': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'list': 'mat-units-list',
                'autocomplete': 'off',
                'placeholder': 'кг, л, м², шт, паушально...',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in self.Meta.widgets:
                self.fields[field].widget.attrs.setdefault('class', 'form-control')
        self.fields['category'].widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned = super().clean()
        q = cleaned.get('quantity_planned', 0)
        p = cleaned.get('price_per_unit', 0)
        cleaned['total_amount'] = q * p
        return cleaned
