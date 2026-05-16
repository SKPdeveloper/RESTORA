from django.urls import path
from . import views

app_name = 'estimates'

urlpatterns = [
    path('in-progress/', views.work_in_progress, name='in_progress'),
    path('work/<int:pk>/status/<str:status>/', views.work_item_status, name='work_item_status'),
    path('work/<int:work_pk>/photo/', views.WorkPhotoUploadView.as_view(), name='work_photo_upload'),
    path('material/<int:pk>/status/<str:status>/', views.material_item_status, name='material_item_status'),
    path('material/<int:material_pk>/usage/', views.material_usage_add, name='material_usage_add'),
]
