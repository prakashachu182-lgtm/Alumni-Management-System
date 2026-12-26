from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Profile, Entry

FIELDS = ["name","course","department","batch","employed","designation","company","current_status"]

class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Username")
    def clean_username(self):
        v = self.cleaned_data["username"]
        return v.lower() if "@" in v else v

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

class RegisterForm(ProfileForm):
    email = forms.EmailField(max_length=150)
    field_order = ["name","course","department","batch","register_no","email","dob","employed","designation","company","current_status"]
    class Meta(ProfileForm.Meta):
        fields = ["name","course","department","batch","register_no","dob","employed","designation","company","current_status"]
        widgets = {"dob": forms.DateInput(attrs={"type": "date"})}
    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(username=e).exists():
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
