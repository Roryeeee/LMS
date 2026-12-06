from django.urls import path
from . import auth_views, views

urlpatterns = [
    path("me/", views.MeView.as_view()),
    path("auth/login/", auth_views.LoginView.as_view()),
    path("auth/first-password/", auth_views.FirstPasswordView.as_view()),
    path("auth/refresh/", auth_views.RefreshView.as_view()),
    path("auth/logout/", auth_views.LogoutView.as_view()),
    path("auth/register/", auth_views.RegisterView.as_view()),
    path("auth/forgot/", auth_views.ForgotView.as_view()),
    path("auth/reset/", auth_views.ResetView.as_view()),
    path("auth/change-password/", auth_views.ChangePasswordView.as_view()),
    path("staff/accounts/", views.StaffAccountsView.as_view()),
    path("staff/members/", views.MemberListView.as_view()),
    path("staff/members/<int:pk>/", views.MemberDetailView.as_view()),
    path("staff/members/<int:pk>/payments/", views.MemberPaymentView.as_view()),
    path("staff/members/<int:pk>/payments/history/", views.MemberPaymentList.as_view()),
    path("staff/members/<int:pk>/waivers/", views.MemberWaiverView.as_view()),
    path("me/payments/", views.MyPayments.as_view()),
]
