from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('estimate/<int:bid_pk>/', views.estimate_pdf, name='estimate_pdf'),
    path('work-act/<int:work_pk>/', views.work_act_pdf, name='work_act_pdf'),
]
