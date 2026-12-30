from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.http import require_http_methods
from .forms import SetLoginForm, RegisterForm, ProfileForm, EntryForm
from .models import Profile, Entry, Event

def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.user.is_staff:
        return redirect("admin_home")
    me = Profile.objects.filter(user=request.user, role__in=["alumni","student"], status="approved").first()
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
            email = form.cleaned_data["email"]
            form.instance.user = User.objects.create_user(form.cleaned_data["username"], email, form.cleaned_data["password"])
            form.save()
        messages.success(request, "Registration sent. You can log in after the admin approves it.")
        return redirect("login")
    return render(request, "register.html", {"form": form})

def set_login(request, uid, token):
    try:
        pk = int(urlsafe_base64_decode(uid))
    except ValueError:
        pk = None
    user = User.objects.filter(pk=pk, profile__status="approved").first()
    if not user or not default_token_generator.check_token(user, token):
        messages.error(request, "This link has expired or was already used.")
        return redirect("login")
    form = SetLoginForm(request.POST or None)
    if form.is_valid():
        user.username = form.cleaned_data["username"]
        user.set_password(form.cleaned_data["password"])
        user.save()
        messages.success(request, "Saved. Log in with your new username and password.")
        return redirect("login")
    return render(request, "set_login.html", {"form": form})

@login_required
@user_passes_test(lambda u: u.is_staff)
@require_http_methods(["GET","POST"])
def verify(request):
    if request.method == "POST":
        p = get_object_or_404(Profile, pk=request.POST.get("id"), status="pending", role="alumni")
        decision = request.POST.get("decision")
        if decision == "approve":
            p.status = "approved"
            messages.success(request, f"Approved {p.name}. They can log in now." if p.user.has_usable_password() else f"Approved {p.name}. Send them the link shown under Reviewed.")
        elif decision == "reject":
            p.status = "rejected"
            messages.success(request, f"Rejected {p.name}.")
        p.save()
        return redirect("verify")
    people = Profile.objects.filter(role="alumni").select_related("user")
    done = list(people.exclude(status="pending"))
    for p in done:
        if p.status == "approved" and not p.user.has_usable_password():
            uid = urlsafe_base64_encode(force_bytes(p.user.pk))
            p.link = request.build_absolute_uri(reverse("set_login", args=[uid, default_token_generator.make_token(p.user)]))
    return render(request, "verify.html", {"pending": people.filter(status="pending"), "done": done})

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
            event.attendees.add(me); ok = f"You are registered for {event.title}."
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

from .forms import ProfileEditForm

COLLEGE_NAME = "Your College Name"

def approved_alumni(request):
    me = Profile.objects.filter(user=request.user, role="alumni", status="approved").first()
    if not me:
        raise PermissionDenied
    return me

@login_required
def profile_page(request):
    return render(request, "profile.html", {"me": approved_alumni(request), "college": COLLEGE_NAME})

@login_required
def edit_profile(request):
    from .forms import EditProfileForm
    me = approved_alumni(request)
    form = EditProfileForm(request.POST or None, request.FILES or None, instance=me)
    if form.is_valid():
        form.save()
        request.user.email = form.cleaned_data["email"]
        request.user.save(update_fields=["email"])
        messages.success(request, "Profile updated.")
        return redirect("profile")
    groups = [(title, color, [form[n] for n in names.split()]) for title, color, names in [
        ("Basic Information", "yellow", "name register_no course department batch photo location about email employed designation company current_status"),
        ("Education", "sky", "qualification"),
        ("Experience", "pink", "exp_title exp_org exp_type exp_start exp_end experience")]]
    return render(request, "profile_edit.html", {"form": form, "groups": groups})
