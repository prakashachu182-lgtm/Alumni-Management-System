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
 path("set-login/<uid>/<token>/", views.set_login, name="set_login"),
 path("profile/", views.profile_page, name="profile"),
 path("profile/edit/", views.edit_profile, name="edit_profile"),
 path("verify/", views.verify, name="verify"),
 path("dashboard/", views.dashboard, name="dashboard"),
]

from django.conf import settings
from django.conf.urls.static import static
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
