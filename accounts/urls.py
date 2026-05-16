from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/client/', views.ClientRegisterView.as_view(), name='register_client'),
    path('register/master/', views.MasterRegisterView.as_view(), name='register_master'),
    path('profile/', views.profile_view, name='profile'),
    path('portfolio/', views.PortfolioListView.as_view(), name='portfolio'),
    path('portfolio/<int:user_id>/', views.PortfolioListView.as_view(), name='portfolio'),
    path('portfolio/add/', views.PortfolioCreateView.as_view(), name='portfolio_add'),
    path('portfolio/<int:pk>/delete/', views.PortfolioDeleteView.as_view(), name='portfolio_delete'),
    path('masters/verification/', views.MasterVerificationListView.as_view(), name='master_verification'),
    path('masters/<int:pk>/verify/', views.master_verify, name='master_verify'),
]
