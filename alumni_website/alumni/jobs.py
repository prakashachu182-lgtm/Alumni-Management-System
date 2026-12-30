from django.db.models import Q
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .admin_views import staff_only
from .events import member
from .models import JobPost, Profile, JOB_TYPES, JOB_DEPARTMENTS

class JobForm(forms.ModelForm):
    department = forms.MultipleChoiceField(label="Department", widget=forms.CheckboxSelectMultiple,
        choices=[(v, v) for v in ["All Departments"] + JOB_DEPARTMENTS])
    def clean_department(self):
        v = self.cleaned_data["department"]
        if "All Departments" in v and len(v) > 1:
            raise forms.ValidationError("Choose All Departments, or pick departments individually.")
        return ", ".join(v)
    class Meta:
        model = JobPost
        fields = ["title","description","organisation","source_url","job_type","department","date"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

@login_required
def jobs_page(request):
    if request.user.is_staff:
        return redirect("verify_jobs")
    me = member(request)
    form = JobForm(request.POST or None)
    if form.is_valid():
        form.instance.profile = me
        form.save()
        messages.success(request, "Job sent to the admin for verification.")
        return redirect("jobs_page")
    dates = request.GET.getlist("date")
    types = request.GET.getlist("type")
    depts = request.GET.getlist("dept")
    jobs = JobPost.objects.filter(status="approved").select_related("profile")
    if types:
        jobs = jobs.filter(job_type__in=types)
    if depts:
        match = Q(department="All Departments")
        for d in depts:
            match |= Q(department__icontains=d)
        jobs = jobs.filter(match)
    jobs = jobs.order_by("date", "created") if "oldest" in dates else jobs.order_by("-date", "-created")
    return render(request, "jobs.html", {"form": form, "jobs": jobs, "dates": dates, "types": types, "depts": depts,
        "date_options": [("oldest","Oldest"),("newest","Newest"),("anytime","Anytime")],
        "type_options": JOB_TYPES, "dept_options": JOB_DEPARTMENTS})

@login_required
def person(request, pk):
    if not request.user.is_staff:
        member(request)
    who = get_object_or_404(Profile, pk=pk, status="approved")
    return render(request, "person.html", {"person": who})

@staff_only
def verify_jobs(request):
    jobs = JobPost.objects.filter(status="pending").select_related("profile").order_by("created")
    return render(request, "verify_jobs.html", {"jobs": jobs})

@staff_only
@require_POST
def decide_job(request, pk):
    job = get_object_or_404(JobPost, pk=pk, status="pending")
    decision = request.POST.get("decision")
    if decision in ("approved", "rejected"):
        job.status = decision
        job.save(update_fields=["status"])
        messages.success(request, f"{job.title}: {decision}.")
    return redirect("verify_jobs")
