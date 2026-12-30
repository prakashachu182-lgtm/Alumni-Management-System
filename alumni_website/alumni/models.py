from django.contrib.auth.models import User
from django.db import models

DEPARTMENTS = ["PG Department of " + d for d in [
    "Commerce & Management", "Computer Science", "English", "Journalism & Mass Communication",
    "Psychology", "Chemistry", "Physics", "Mathematics", "Arabic"]]
COURSES = ["BCA", "BBA", "Bcom taxation", "Bcom finance", "Bcom cooperation",
    "BA arabic", "BA English", "Bsc computer science"]
BATCHES = [f"{y}–{y+3}" for y in range(2002, 2027)]

def options(values):
    return [(v, v) for v in values]

class Profile(models.Model):
    ROLES = [("alumni","Alumni"),("student","Student"),("admin","Admin")]
    STATUS = [("pending","Pending"),("approved","Approved"),("rejected","Rejected")]
    user = models.OneToOneField(User, models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLES, default="alumni")
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    name = models.CharField("Name", max_length=100)
    course = models.CharField("Course", max_length=80, choices=options(COURSES), default="")
    department = models.CharField("Dept", max_length=80, choices=options(DEPARTMENTS))
    batch = models.CharField("Batch", max_length=9, choices=options(BATCHES))
    register_no = models.CharField("Register no", max_length=30, default="")
    dob = models.DateField("Date of birth", null=True)
    employed = models.CharField("Are you employed", max_length=3, choices=[("yes","Yes"),("no","No")], default="")
    designation = models.CharField("Job", max_length=100, blank=True)
    company = models.CharField("Org. name", max_length=100, blank=True)
    current_status = models.CharField("Current status", max_length=100, blank=True, default="")
    experience = models.TextField("Job description", max_length=1000, blank=True, default="")
    qualification = models.CharField("Qualification", max_length=150, blank=True, default="")
    exp_title = models.CharField("Job title", max_length=100, blank=True, default="")
    exp_org = models.CharField("Organization name", max_length=150, blank=True, default="")
    exp_type = models.CharField("Employment type", max_length=20, blank=True, default="",
        choices=[(v, v) for v in ["Full-time", "Part-time", "Self-employed", "Contract", "Internship"]])
    exp_start = models.DateField("Start date", null=True, blank=True)
    exp_end = models.DateField("End date", null=True, blank=True)
    photo = models.FileField("Profile Photo", upload_to="photos/", blank=True)
    location = models.CharField("Location", max_length=100, blank=True, default="")
    about = models.TextField("About", max_length=1000, blank=True, default="")
    college = models.CharField("College name", max_length=150, blank=True, default="")

class Entry(models.Model):
    KINDS = [("support","Student support"),("sponsorship","Equipment sponsorship"),("contribution","Contribution"),("career","Career opportunity")]
    owner = models.ForeignKey(Profile, models.CASCADE, related_name="entries")
    kind = models.CharField(max_length=12, choices=KINDS)
    title = models.CharField(max_length=120)
    details = models.TextField(max_length=1000)
    amount = models.DecimalField("Amount (₹)", max_digits=10, decimal_places=2, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created"]

class Event(models.Model):
    title = models.CharField(max_length=120)
    date = models.DateTimeField()
    venue = models.CharField(max_length=120)
    attendees = models.ManyToManyField(Profile, blank=True)
    class Meta:
        ordering = ["date"]
    def __str__(self):
        return self.title

class CollegeEvent(models.Model):
    title = models.CharField("Event title", max_length=120)
    date = models.DateField("Event date")
    time = models.TimeField("Event time")
    end_time = models.TimeField("End time", null=True, blank=True)
    category = models.CharField("Category", max_length=20, default="Seminar",
        choices=[(v, v) for v in ["Seminar", "Workshop", "Webinar", "Meet", "Cultural", "Sports", "Other"]])
    access = models.CharField("Access", max_length=10, default="Public",
        choices=[(v, v) for v in ["Public", "Private"]])
    event_type = models.CharField("Event type", max_length=7, choices=[("online","Online"),("offline","Offline")])
    url = models.URLField("Event URL", blank=True)
    location = models.CharField("Event location", max_length=200, blank=True)
    photo = models.FileField("Event photo", upload_to="events/", blank=True)
    host = models.CharField("Event host", max_length=100)
    host_photo = models.FileField("Host photo", upload_to="hosts/", blank=True)
    description = models.TextField("Event description", max_length=2000)
    audience = models.CharField("Target audience", max_length=7, choices=[("student","Student"),("alumni","Alumni")])
    class Meta:
        ordering = ["date", "time"]

class Registration(models.Model):
    event = models.ForeignKey(CollegeEvent, models.CASCADE, related_name="registrations")
    profile = models.ForeignKey(Profile, models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["event","profile"], name="one_registration")]

from django.core.validators import URLValidator
JOB_TYPES = ["Full-time", "Part-time", "Internship", "Volunteering"]
JOB_DEPARTMENTS = ["English", "Computer Science", "Commerce and Management", "Journalism and Mass Communication",
    "Psychology", "Mathematics", "Chemistry", "Physics", "Arabic"]

class JobPost(models.Model):
    profile = models.ForeignKey(Profile, models.CASCADE, related_name="job_posts")
    title = models.CharField("Job title", max_length=120)
    description = models.TextField("Job description", max_length=2000)
    organisation = models.CharField("Organisation name", max_length=150)
    source_url = models.URLField("Source link", max_length=500, validators=[URLValidator(schemes=["http", "https"])])
    job_type = models.CharField("Job type", max_length=20, choices=[(v, v) for v in JOB_TYPES])
    department = models.CharField("Department", max_length=200)
    date = models.DateField("Date")
    status = models.CharField(max_length=10, default="pending",
        choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected")])
    created = models.DateTimeField(auto_now_add=True)
