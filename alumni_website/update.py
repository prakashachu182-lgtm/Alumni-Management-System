# Run once inside the folder that has manage.py:  python update.py
from pathlib import Path
import re, sys
if not Path("manage.py").exists():
    sys.exit("Run this inside the folder that has manage.py")
def save(path, text):
    Path(path).write_text(text, encoding="utf-8")

p = Path("alumni/models.py")
t = p.read_text(encoding="utf-8")
start, end = t.index('    name = models.CharField("Full name"'), t.index("class Entry(")
t = t[:start] + '''    name = models.CharField("Name", max_length=100)
    course = models.CharField(max_length=80, default="")
    department = models.CharField("Dept", max_length=80)
    batch = models.PositiveIntegerField("Batch", help_text="Passing year, e.g. 2024")
    register_no = models.CharField("Register no", max_length=30, default="")
    dob = models.DateField("Date of birth", null=True)
    employed = models.CharField("Are you employed", max_length=3, choices=[("yes","Yes"),("no","No")], default="")
    designation = models.CharField("Job", max_length=100, blank=True)
    company = models.CharField("Org. name", max_length=100, blank=True)
    current_status = models.CharField("Current status", max_length=100, blank=True, default="")

''' + t[end:]
save("alumni/models.py", t)

p = Path("alumni/forms.py")
t = p.read_text(encoding="utf-8")
start, end = t.index("class ProfileForm("), t.index("class EntryForm(")
head = re.sub(r"FIELDS = \[.*\]", 'FIELDS = ["name","course","department","batch","employed","designation","company","current_status"]', t[:start])
save("alumni/forms.py", head + '''class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = FIELDS
    def clean_batch(self):
        y = self.cleaned_data["batch"]
        if not 1950 <= y <= timezone.now().year:
            raise forms.ValidationError("Enter a valid passing year.")
        return y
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

''' + t[end:])

p = Path("alumni/templates/register.html")
t = p.read_text(encoding="utf-8").replace("<h1>Alumni registration</h1>", "<h1>Alumni Registration Page</h1>").replace("Send registration", "Submit")
save(p, t)

p = Path("alumni/templates/verify.html")
t = p.read_text(encoding="utf-8")
t = re.sub(r"<p>\{\{ p\.(?:course|department).*?</p>", lambda m: '<p>{{ p.course }}, {{ p.department }}, batch {{ p.batch }}<br>Register no: {{ p.register_no }}<br>Date of birth: {{ p.dob|date:"j M Y" }}<br>{{ p.user.email }}<br>{% if p.employed == "yes" %}{{ p.designation }}, {{ p.company }}{% else %}{{ p.current_status }}{% endif %}</p>', t, count=1, flags=re.S)
save(p, t)

p = Path("alumni/static/app.js")
t = p.read_text(encoding="utf-8")
if "employed" not in t:
    save(p, t + '''
document.querySelectorAll('[name=employed]').forEach(s => {
  const show = () => {
    for (const [name, when] of [['designation','yes'],['company','yes'],['current_status','no']])
      s.form.elements[name].closest('p').hidden = s.value !== when;
  };
  s.onchange = show;
  show();
});
''')
print("Done. Now run makemigrations and migrate.")
