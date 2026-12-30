from uuid import uuid4
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import UploadedFile
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .admin_views import staff_only
from .models import CollegeEvent, Registration, Profile

class EventForm(forms.ModelForm):
    event_type = forms.ChoiceField(label="Event type", choices=[("online","Online"),("offline","Offline")], widget=forms.RadioSelect)
    audience = forms.ChoiceField(label="Target audience", choices=[("student","Student"),("alumni","Alumni")], widget=forms.RadioSelect)
    class Meta:
        model = CollegeEvent
        fields = ["title","date","time","end_time","category","access","event_type","url","location","photo","host","host_photo","description","audience"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
                   "end_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
                   "photo": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
                   "host_photo": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"})}
    def clean_photo(self):
        return self.image("photo")
    def clean_host_photo(self):
        return self.image("host_photo")
    def image(self, name):
        p = self.cleaned_data.get(name)
        if isinstance(p, UploadedFile):
            head = p.read(12)
            p.seek(0)
            if head.startswith(bytes.fromhex("ffd8ff")):
                ext = ".jpg"
            elif head.startswith(bytes.fromhex("89504e47")):
                ext = ".png"
            elif head[:4] == b"RIFF" and head[8:] == b"WEBP":
                ext = ".webp"
            else:
                raise forms.ValidationError("Upload a JPG, PNG or WEBP image.")
            if p.size > 3 * 1024 * 1024:
                raise forms.ValidationError("Photo must be under 3 MB.")
            p.name = uuid4().hex + ext
        return p
    def clean(self):
        d = super().clean()
        kind = d.get("event_type")
        need = {"online": "url", "offline": "location"}.get(kind)
        if need and not d.get(need) and need not in self.errors:
            self.add_error(need, "This field is required.")
        if kind == "online":
            d["location"] = ""
        elif kind == "offline":
            d["url"] = ""
        return d

@staff_only
def manage_events(request):
    events = CollegeEvent.objects.annotate(total=Count("registrations"))
    return render(request, "events_admin.html", {"events": events})

@staff_only
def event_form(request, pk=None):
    event = get_object_or_404(CollegeEvent, pk=pk) if pk else None
    form = EventForm(request.POST or None, request.FILES or None, instance=event)
    if form.is_valid():
        form.save()
        messages.success(request, "Event saved.")
        return redirect("manage_events")
    return render(request, "event_form.html", {"form": form, "heading": "Edit Event" if pk else "Add Event"})

@staff_only
@require_POST
def delete_event(request, pk):
    get_object_or_404(CollegeEvent, pk=pk).delete()
    messages.success(request, "Event deleted.")
    return redirect("manage_events")

@staff_only
def participants(request, pk):
    event = get_object_or_404(CollegeEvent, pk=pk)
    rows = event.registrations.select_related("profile__user").order_by("created")
    return render(request, "event_participants.html", {"event": event, "rows": rows})

def member(request):
    me = Profile.objects.filter(user=request.user, status="approved", role__in=["alumni","student"]).first()
    if not me:
        raise PermissionDenied
    return me

@login_required
def events_page(request):
    if request.user.is_staff:
        return redirect("manage_events")
    me = member(request)
    events = CollegeEvent.objects.filter(audience=me.role, date__gte=timezone.localdate())
    mine = set(Registration.objects.filter(profile=me).values_list("event_id", flat=True))
    return render(request, "events.html", {"events": events, "mine": mine})

@login_required
@require_POST
def register_event(request, pk):
    me = member(request)
    event = get_object_or_404(CollegeEvent, pk=pk, audience=me.role, date__gte=timezone.localdate())
    created = Registration.objects.get_or_create(event=event, profile=me)[1]
    online = event.event_type == "online"
    return JsonResponse({"message": "Registration successful!" if created else "You have already registered for this event.",
        "label": "Event URL" if online else "Location", "value": event.url if online else event.location, "online": online})
