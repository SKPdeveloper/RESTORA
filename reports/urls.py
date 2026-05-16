from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.ReportListView.as_view(), name='report_list'),
    path('projects/', views.ProjectReportView.as_view(), name='project_report'),
    path('masters/', views.MastersReportView.as_view(), name='masters_report'),
    path('finance/', views.FinanceReportView.as_view(), name='finance_report'),
]
