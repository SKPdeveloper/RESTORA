from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('', views.OrderListView.as_view(), name='order_list'),
    path('create/', views.OrderCreateView.as_view(), name='order_create'),
    path('<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('<int:pk>/edit/', views.OrderUpdateView.as_view(), name='order_edit'),
    path('<int:pk>/delete/', views.OrderDeleteView.as_view(), name='order_delete'),
    path('<int:pk>/submit/', views.order_submit, name='order_submit'),
    path('<int:pk>/complete/', views.order_complete, name='order_complete'),
    path('<int:order_pk>/attachment/', views.OrderAttachmentCreateView.as_view(), name='attachment_add'),
]
