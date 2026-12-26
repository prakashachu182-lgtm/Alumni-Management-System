from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from alumni import views, forms
urlpatterns = [
 path("django-admin/", admin.site.urls),
 path("", views.home, name="home"),
 path("login/", LoginView.as_view(authentication_form=forms.LoginForm), name="login"),
 path("logout/", LogoutView.as_view(), name="logout"),
 path("register/", views.register, name="register"),
 path("verify/", views.verify, name="verify"),
 path("dashboard/", views.dashboard, name="dashboard"),
]
