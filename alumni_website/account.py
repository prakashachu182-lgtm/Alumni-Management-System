# Run inside the folder that has manage.py:  python account.py
from pathlib import Path
import re, sys
def read(p): return Path(p).read_text(encoding="utf-8")
def save(p, t): Path(p).write_text(t, encoding="utf-8")
if not Path("manage.py").exists():
    sys.exit("Run this inside the folder that has manage.py")

# forms.py
f = read("alumni/forms.py")
# drop anything an earlier password.py added
f = f.replace("from django.contrib.auth.password_validation import validate_password\n", "")
f = re.sub(r"    def confirm_login_allowed\(self, user\):.*?(?=    def clean_username)", "", f, flags=re.S)
f = re.sub(r"    password = forms\.CharField.*?return p\n", "", f, flags=re.S)
f = f.replace(',"password","password2"', "")
f = f.split("\nclass SetLoginForm(")[0].rstrip() + "\n"
f = re.sub(r"    def clean_username\(self\):.*?(?=\nclass ProfileForm)", '''    def clean_username(self):
        v = self.cleaned_data["username"]
        return v if User.objects.filter(username=v).exists() else v.lower()
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff and not Profile.objects.filter(user=user, status="approved").exists():
            raise forms.ValidationError("Your registration is not approved yet.")
''', f, flags=re.S)
f = f.replace("User.objects.filter(username=e).exists()", "User.objects.filter(email__iexact=e).exists()")
f += '''
class SetLoginForm(forms.Form):
    username = forms.RegexField(r"^[A-Za-z0-9._-]{4,30}$", label="Username",
        help_text="4 to 30 letters, numbers, dot, _ or -", error_messages={"invalid": "Use 4 to 30 letters, numbers, dot, _ or -"})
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
'''
save("alumni/forms.py", "from django.contrib.auth.password_validation import validate_password\n" + f)

# views.py
v = read("alumni/views.py")
register = '''def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        with transaction.atomic():
            email = form.cleaned_data["email"]
            form.instance.user = User.objects.create_user(email, email)
            form.save()
        request.session["new_user"] = form.instance.user.pk
        return redirect("set_login")
    return render(request, "register.html", {"form": form})

def set_login(request):
    user = User.objects.filter(pk=request.session.get("new_user"), profile__status="pending").first()
    if not user or user.has_usable_password():
        return redirect("login")
    form = SetLoginForm(request.POST or None)
    if form.is_valid():
        user.username = form.cleaned_data["username"]
        user.set_password(form.cleaned_data["password"])
        user.save()
        del request.session["new_user"]
        messages.success(request, "Saved. You can log in after the admin approves your registration.")
        return redirect("login")
    return render(request, "set_login.html", {"form": form})

'''
v = re.sub(r"def register\(request\):.*?(?=@login_required)", lambda x: register, v, count=1, flags=re.S)
approve = '''p.status = "approved"
            if p.user.has_usable_password():
                messages.success(request, f"Approved {p.name}.")
            else:
                password = secrets.token_urlsafe(9)
                p.user.set_password(password)
                p.user.save()
                messages.success(request, f"Approved {p.name}. Username: {p.user.username}. Temporary password (shown once): {password}")
'''
if "has_usable_password():\n                messages" not in v:
    v = re.sub(r'password = secrets\.token_urlsafe\(9\).*?\{password\}"\)\n            p\.status = "approved"\n|password = secrets\.token_urlsafe\(9\).*?p\.status = "approved"\n.*?\{password\}"\)\n', lambda x: approve, v, count=1, flags=re.S)
v = v.replace("import RegisterForm,", "import SetLoginForm, RegisterForm,")  if "SetLoginForm, RegisterForm" not in v else v
save("alumni/views.py", v)

u = read("config/urls.py")
if "set_login" not in u:
    save("config/urls.py", u.replace(' path("verify/"', ' path("set-login/", views.set_login, name="set_login"),\n path("verify/"'))

save("alumni/templates/set_login.html", '''{% extends "base.html" %}{% block title %}Set username and password{% endblock %}
{% block body %}<section class="box lavender"><h1>Set your login</h1><p>Choose the username and password you will log in with.</p>
<form method="post">{% csrf_token %}{{ form.as_p }}<button>Save</button></form></section>{% endblock %}
''')
print("Done")
