from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('', views.PaymentListView.as_view(), name='payment_list'),
    path('deposit/<int:order_pk>/', views.deposit_view, name='deposit'),
    path('tranche/<int:work_pk>/', views.pay_tranche_view, name='pay_tranche'),
]
