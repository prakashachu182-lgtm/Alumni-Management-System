from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from .models import Profile, Entry

FIELDS = ["name","course","department","batch","employed","designation","company","current_status"]

class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Username")
    def clean_username(self):
        v = self.cleaned_data["username"]
        return v if User.objects.filter(username=v).exists() else v.lower()
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff and not Profile.objects.filter(user=user, status="approved").exists():
            raise forms.ValidationError("Your registration is not approved yet.")

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = FIELDS
    def clean(self):
        d = super().clean()
        job = d.get("employed")
        for f in {"yes": ["designation","company"], "no": ["current_status"]}.get(job, []):
            if not d.get(f):
                self.add_error(f, "This field is required.")
        for f in {"yes": ["current_status"], "no": ["designation","company"]}.get(job, []):
            d[f] = ""
        return d

class SetLoginForm(forms.Form):
    username = forms.RegexField(r"^[A-Za-z0-9._-]{4,30}$", label="Username",
        help_text="4 to 30 letters, numbers, dot, _ or -")
    password = forms.CharField(widget=forms.PasswordInput, strip=False, help_text="At least 8 characters.")
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput, strip=False)
    def clean_username(self):
        u = self.cleaned_data["username"].lower()
        if User.objects.filter(username__iexact=u).exists():
            raise forms.ValidationError("This username is taken.")
        return u
    def clean_password(self):
        validate_password(self.cleaned_data["password"])
        return self.cleaned_data["password"]
    def clean(self):
        d = super().clean()
        if d.get("password") and d["password"] != d.get("password2"):
            self.add_error("password2", "Passwords do not match.")
        return d

class RegisterForm(ProfileForm, SetLoginForm):
    def __init__(self, *args, **kwargs):  # past-batches
        super().__init__(*args, **kwargs)
        self.fields["batch"].choices = [c for c in self.fields["batch"].choices
            if not c[0] or int(c[0][-4:]) <= timezone.now().year]
    email = forms.EmailField(max_length=150)
    field_order = ["name","course","department","batch","register_no","email","dob","employed","designation","company","current_status","username","password","password2"]
    def clean(self):
        d = super().clean()
        if d.get("password") and d["password"] != d.get("password2"):
            self.add_error("password2", "Passwords do not match.")
        return d
    class Meta(ProfileForm.Meta):
        fields = ["name","course","department","batch","register_no","dob","employed","designation","company","current_status"]
        widgets = {"dob": forms.DateInput(attrs={"type": "date"})}
    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=e).exists() or User.objects.filter(username=e).exists():
            raise forms.ValidationError("This email is already registered.")
        return e
    def clean_register_no(self):
        r = self.cleaned_data["register_no"].upper()
        if Profile.objects.filter(register_no=r).exists():
            raise forms.ValidationError("This register number is already registered.")
        return r
    def clean_dob(self):
        d = self.cleaned_data["dob"]
        if d and d >= timezone.localdate():
            raise forms.ValidationError("Enter a valid date of birth.")
        return d

class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ["kind","title","details","amount"]
    def clean(self):
        d = super().clean()
        a = d.get("amount")
        if a is not None and a <= 0:
            self.add_error("amount","Amount must be above zero.")
        if d.get("kind") == "contribution" and a is None:
            self.add_error("amount","Enter the amount you are pledging.")
        return d

class ProfileEditForm(ProfileForm):
    class Meta(ProfileForm.Meta):
        fields = FIELDS + ["experience"]

from uuid import uuid4
from django.core.files.uploadedfile import UploadedFile

class EditProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Email", max_length=150)
    employed = forms.ChoiceField(label="Are you employed?", choices=[("yes","Yes"),("no","No")], widget=forms.RadioSelect)
    class Meta:
        model = Profile
        fields = ["name","register_no","course","department","batch","photo","location","about","employed",
                  "designation","company","current_status","qualification",
                  "exp_title","exp_org","exp_type","exp_start","exp_end","experience"]
        labels = {"name": "Full Name", "register_no": "Registration Number", "designation": "Job",
                  "company": "Organisation", "experience": "Job description"}
        widgets = {"photo": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
                   "exp_start": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "exp_end": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].initial = self.instance.user.email
        for n in ["name","register_no","course","department","batch"]:
            self.fields[n].disabled = True
            self.fields[n].required = False
    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=e).exclude(pk=self.instance.user_id).exists():
            raise forms.ValidationError("This email is already registered.")
        return e
    def clean_photo(self):
        p = self.cleaned_data.get("photo")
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
            if p.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Photo must be under 2 MB.")
            p.name = uuid4().hex + ext
        return p
    def clean(self):
        d = super().clean()
        job = d.get("employed")
        for n in {"yes": ["designation","company"], "no": ["current_status"]}.get(job, []):
            if not d.get(n):
                self.add_error(n, "This field is required.")
        for n in {"yes": ["current_status"], "no": ["designation","company"]}.get(job, []):
            d[n] = ""
        start, end = d.get("exp_start"), d.get("exp_end")
        if start and end and end < start:
            self.add_error("exp_end", "End date cannot be before start date.")
        return d
