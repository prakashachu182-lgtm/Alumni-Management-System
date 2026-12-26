from django.db.models import Q
import secrets
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from .forms import RegisterForm, ProfileForm, EntryForm
from .models import Profile, Entry, Event

def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.user.is_staff:
        return redirect("verify")
    me = Profile.objects.filter(user=request.user, role="alumni", status="approved").first()
    if not me:
        raise PermissionDenied
    q = request.GET.get("q", "").strip()
    people = Profile.objects.filter(role="alumni", status="approved").order_by("name")
    if q:
        people = people.filter(Q(name__icontains=q) | Q(course__icontains=q)
            | Q(department__icontains=q) | Q(batch__icontains=q))
    return render(request, "home.html", {"me": me, "people": people, "q": q})

def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        with transaction.atomic():
            user = User.objects.create_user(form.cleaned_data["email"], form.cleaned_data["email"])
            form.instance.user = user
            form.save()
        messages.success(request, "Registration sent. The college will contact you once it is verified.")
        return redirect("login")
    return render(request, "register.html", {"form": form})

@login_required
@user_passes_test(lambda u: u.is_staff)
@require_http_methods(["GET","POST"])
def verify(request):
    if request.method == "POST":
        p = get_object_or_404(Profile, pk=request.POST.get("id"), status="pending", role="alumni")
        if request.POST.get("decision") == "approve":
            password = secrets.token_urlsafe(9)
            p.user.set_password(password)
            p.user.save()
            p.status = "approved"
            messages.success(request, f"Approved {p.name}. Temporary password (shown once): {password}")
        elif request.POST.get("decision") == "reject":
            p.status = "rejected"
            messages.success(request, f"Rejected {p.name}.")
        p.save()
        return redirect("verify")
    people = Profile.objects.filter(role="alumni").select_related("user")
    return render(request, "verify.html", {"pending": people.filter(status="pending"), "done": people.exclude(status="pending")})

@login_required
def dashboard(request):
    me = Profile.objects.filter(user=request.user, role="alumni", status="approved").first()
    if not me:
        raise PermissionDenied
    action = request.POST.get("action")
    profile_form = ProfileForm(request.POST if action == "profile" else None, instance=Profile.objects.get(pk=me.pk))
    entry_form = EntryForm(request.POST if action == "entry" else None)
    password_form = PasswordChangeForm(request.user, request.POST if action == "password" else None)
    if request.method == "POST":
        ok = None
        if action == "profile" and profile_form.is_valid():
            profile_form.save(); ok = "Profile saved."
        elif action == "entry" and entry_form.is_valid():
            entry_form.instance.owner = me
            entry_form.save(); ok = "Entry added."
        elif action == "password" and password_form.is_valid():
            update_session_auth_hash(request, password_form.save()); ok = "Password changed."
        elif action == "rsvp":
            event = get_object_or_404(Event, pk=request.POST.get("id"), date__gte=timezone.now())
            event.attendees.add(me); ok = f"You’re registered for {event.title}."
        if ok:
            messages.success(request, ok)
            return redirect("dashboard")
    mine = me.entries.all()
    sections = [(k, label, mine.filter(kind=k)) for k, label in Entry.KINDS]
    events = Event.objects.filter(date__gte=timezone.now())
    return render(request, "dashboard.html", {"me": me, "sections": sections, "events": events,
        "going": me.event_set.values_list("pk", flat=True),
        "jobs": Entry.objects.filter(kind="career").select_related("owner"),
        "profile_form": profile_form, "entry_form": entry_form, "password_form": password_form})
