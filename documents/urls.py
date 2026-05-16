from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('estimate/<int:bid_pk>/', views.estimate_pdf, name='estimate_pdf'),
    path('work-act/<int:work_pk>/', views.work_act_pdf, name='work_act_pdf'),
    path('material-spec/<int:bid_pk>/', views.material_spec_pdf, name='material_spec_pdf'),
    path('receipt/<int:payment_pk>/', views.receipt_pdf, name='receipt_pdf'),
    path('hidden-work-act/<int:work_pk>/', views.hidden_work_act_pdf, name='hidden_work_act_pdf'),
    path('contract/<int:bid_pk>/', views.contract_pdf, name='contract_pdf'),
    path('final-report/<int:order_pk>/', views.final_report_pdf, name='final_report_pdf'),
]
