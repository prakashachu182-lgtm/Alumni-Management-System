import csv, io
from datetime import datetime
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import render, redirect
from .models import Profile, DEPARTMENTS, COURSES, BATCHES

COLUMNS = ["name", "register_no", "email", "course", "department", "batch"]

def staff_only(view):
    return login_required(user_passes_test(lambda u: u.is_staff)(view))

def pick(value, choices):
    return next((c for c in choices if c.lower() == value.lower()), None)

def add_student(row):
    name, reg, email = row["name"], row["register_no"].upper(), row["email"].lower()
    course = pick(row["course"], COURSES)
    dept = pick(row["department"], DEPARTMENTS) or pick("PG Department of " + row["department"], DEPARTMENTS)
    batch = pick(row["batch"].replace("-", chr(8211)), BATCHES)
    if not (name and reg and "@" in email):
        return "name, register_no or email is missing"
    if not (course and dept and batch):
        return "course, department or batch does not match the list"
    if Profile.objects.filter(register_no=reg).exists() or User.objects.filter(username=email).exists() or User.objects.filter(email__iexact=email).exists():
        return "already added"
    dob = None
    if row.get("dob"):
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                dob = datetime.strptime(row["dob"], fmt).date()
                break
            except ValueError:
                pass
        if not dob:
            return "date of birth is not valid"
    with transaction.atomic():
        user = User.objects.create_user(email, email)
        Profile.objects.create(user=user, role="student", status="approved", name=name[:100],
            register_no=reg[:30], course=course, department=dept, batch=batch, dob=dob)

@staff_only
def admin_home(request):
    return render(request, "admin_home.html")

@staff_only
def upload_students(request):
    errors = []
    if request.method == "POST":
        file = request.FILES.get("file")
        try:
            if not file or file.size > 1024 * 1024:
                raise ValueError("Choose a CSV file under 1 MB.")
            reader = csv.DictReader(io.StringIO(file.read().decode("utf-8-sig")))
            reader.fieldnames = [h.strip().lower() for h in reader.fieldnames or []]
            if not set(COLUMNS) <= set(reader.fieldnames):
                raise ValueError("The first row must have: " + ", ".join(COLUMNS))
            added = 0
            for number, row in enumerate(reader, start=2):
                problem = add_student({k: (v or "").strip() for k, v in row.items() if k})
                if problem:
                    errors.append(f"Row {number}: {problem}")
                else:
                    added += 1
            messages.success(request, f"{added} students added.")
        except UnicodeDecodeError:
            errors.append("Save the file as CSV UTF-8 and upload again.")
        except (ValueError, csv.Error) as e:
            errors.append(str(e))
    return render(request, "upload_students.html", {"errors": errors, "students": student_list(request)})

@staff_only
def promote_batch(request):
    students = Profile.objects.filter(role="student")
    if request.method == "POST":
        batch = request.POST.get("batch")
        if batch and request.POST.get("confirm"):
            count = students.filter(batch=batch).update(role="alumni", status="approved")
            messages.success(request, f"{count} students of batch {batch} are now alumni. Their login links are under Pending Registration, in Reviewed.")
            return redirect("promote_batch")
        messages.error(request, "Choose a batch and tick the confirmation box.")
    counts = [(b, students.filter(batch=b).count()) for b in BATCHES]
    return render(request, "promote_batch.html", {"batches": [c for c in counts if c[1]]})

def student_list(request):
    from django.contrib.auth.tokens import default_token_generator
    from django.urls import reverse
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode
    students = list(Profile.objects.filter(role="student").select_related("user").order_by("register_no"))
    for s in students:
        if not s.user.has_usable_password():
            args = [urlsafe_base64_encode(force_bytes(s.user.pk)), default_token_generator.make_token(s.user)]
            s.link = request.build_absolute_uri(reverse("set_login", args=args))
    return students
