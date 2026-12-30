from django import forms
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from .forms import LoginForm
from .models import Profile

def new_student(**lookup):
    p = Profile.objects.filter(role="student", status="approved", **lookup).select_related("user").first()
    return p if p and not p.user.has_usable_password() else None

class SmartLogin(LoginView):
    authentication_form = LoginForm
    def post(self, request, *args, **kwargs):
        typed = request.POST.get("username", "").strip()
        p = new_student(register_no__iexact=typed) if typed else None
        if p:
            request.session["setup_student"] = p.pk
            return redirect("student_setup")
        return super().post(request, *args, **kwargs)

class PasswordForm(forms.Form):
    password = forms.CharField(label="New password", widget=forms.PasswordInput, strip=False, help_text="At least 8 characters.")
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput, strip=False)
    def clean_password(self):
        validate_password(self.cleaned_data["password"])
        return self.cleaned_data["password"]
    def clean(self):
        d = super().clean()
        if d.get("password") and d["password"] != d.get("password2"):
            self.add_error("password2", "Passwords do not match.")
        return d

def student_setup(request):
    p = new_student(pk=request.session.get("setup_student"))
    if not p:
        return redirect("login")
    form = PasswordForm(request.POST or None)
    if form.is_valid():
        user = p.user
        name = p.register_no.lower()
        if not User.objects.filter(username=name).exclude(pk=user.pk).exists():
            user.username = name
        user.set_password(form.cleaned_data["password"])
        user.save()
        del request.session["setup_student"]
        login(request, user)
        return redirect("home")
    return render(request, "student_setup.html", {"form": form, "student": p})
