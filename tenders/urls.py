from django.urls import path
from . import views

app_name = 'tenders'

urlpatterns = [
    path('', views.TenderListView.as_view(), name='tender_list'),
    path('<int:pk>/', views.TenderDetailView.as_view(), name='tender_detail'),
    path('create/<int:order_pk>/', views.TenderCreateView.as_view(), name='tender_create'),
    path('<int:pk>/publish/', views.tender_publish, name='tender_publish'),
    path('<int:pk>/close/', views.tender_close_bids, name='tender_close_bids'),
    path('<int:pk>/review/', views.tender_set_review, name='tender_review'),
    path('<int:pk>/archive/', views.tender_archive, name='tender_archive'),
    path('<int:pk>/award/<int:bid_pk>/', views.tender_award, name='tender_award'),
    path('bid/<int:pk>/withdraw/', views.bid_withdraw, name='bid_withdraw'),
    path('<int:tender_pk>/bid/', views.BidCreateView.as_view(), name='bid_create'),
    path('bid/<int:pk>/', views.BidDetailView.as_view(), name='bid_detail'),
    path('my-bids/', views.MyBidsView.as_view(), name='my_bids'),
    path('bid/<int:pk>/submit/', views.bid_submit, name='bid_submit'),
    path('bid/<int:pk>/reserves/', views.bid_update_reserves, name='bid_update_reserves'),
    path('bid/<int:bid_pk>/work/', views.work_item_add, name='work_item_add'),
    path('bid/<int:bid_pk>/material/', views.material_item_add, name='material_item_add'),
    path('work/<int:pk>/delete/', views.work_item_delete, name='work_item_delete'),
    path('material/<int:pk>/delete/', views.material_item_delete, name='material_item_delete'),
]
