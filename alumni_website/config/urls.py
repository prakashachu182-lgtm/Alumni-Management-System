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

from alumni import admin_views
urlpatterns += [
 path("admin-dashboard/", admin_views.admin_home, name="admin_home"),
 path("upload-students/", admin_views.upload_students, name="upload_students"),
 path("promote-batch/", admin_views.promote_batch, name="promote_batch"),
]

from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin

class ChangePassword(SuccessMessageMixin, PasswordChangeView):
    template_name = "change_password.html"
    success_url = "/"
    success_message = "Password changed."

urlpatterns += [path("change-password/", ChangePassword.as_view(), name="change_password")]
from alumni import events
urlpatterns += [
 path("events/", events.events_page, name="events_page"),
 path("events/<int:pk>/register/", events.register_event, name="register_event"),
 path("manage-events/", events.manage_events, name="manage_events"),
 path("manage-events/add/", events.event_form, name="add_event"),
 path("manage-events/<int:pk>/edit/", events.event_form, name="edit_event"),
 path("manage-events/<int:pk>/delete/", events.delete_event, name="delete_event"),
 path("manage-events/<int:pk>/participants/", events.participants, name="participants"),
]

from alumni import jobs
urlpatterns += [
 path("jobs/", jobs.jobs_page, name="jobs_page"),
 path("people/<int:pk>/", jobs.person, name="person"),
 path("verify-jobs/", jobs.verify_jobs, name="verify_jobs"),
 path("verify-jobs/<int:pk>/", jobs.decide_job, name="decide_job"),
]

from alumni import student_setup
urlpatterns += [path("student-setup/", student_setup.student_setup, name="student_setup")]

from alumni import student_setup
urlpatterns.insert(0, path("login/", student_setup.SmartLogin.as_view(), name="login"))
