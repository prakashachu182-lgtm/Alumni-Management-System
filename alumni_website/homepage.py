# Run inside the folder that has manage.py:  python homepage.py
from pathlib import Path
import re, sys
def read(p): return Path(p).read_text(encoding="utf-8")
def save(p, t): Path(p).write_text(t, encoding="utf-8")
if not Path("manage.py").exists():
    sys.exit("Run this inside the folder that has manage.py")

v = read("alumni/views.py")
view = '''def home(request):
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

'''
v = re.sub(r"def home\(request\):.*?(?=def register)", lambda x: view, v, flags=re.S)
if "import Q" not in v:
    v = "from django.db.models import Q\n" + v
save("alumni/views.py", v)

save("alumni/templates/home.html", '''{% extends "base.html" %}{% block title %}Home Page{% endblock %}{% block shell %}app{% endblock %}
{% block side %}<aside><strong class="brand">Alumni Hub</strong><nav><a class="active" href="{% url 'home' %}">Home Page</a></nav>
<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button class="orange">Log out</button></form></aside>{% endblock %}
{% block body %}<header class="top"><a class="who" href="{% url 'dashboard' %}#profile"><span class="avatar">{{ me.name|slice:":1"|upper }}</span>Profile</a>
<form role="search"><input type="search" name="q" value="{{ q }}" placeholder="Search Alumni" aria-label="Search Alumni"><button>Search</button></form></header>
<p class="box mint"><strong>You have successfully logged in</strong></p>
<div class="people">{% for p in people %}<article class="box person"><span class="avatar">{{ p.name|slice:":1"|upper }}</span><h3>{{ p.name }}</h3>
<p>{{ p.course }}, {{ p.batch }}<br>{{ p.department }}{% if p.designation %}<br>{{ p.designation }}, {{ p.company }}{% endif %}</p></article>
{% empty %}<p class="box">{% if q %}No alumni match “{{ q }}”.{% else %}No approved alumni yet.{% endif %}</p>{% endfor %}</div>{% endblock %}
''')

s = read("alumni/templates/side.html")
if ">Home Page<" not in s:
    save("alumni/templates/side.html", s.replace('<a href="#overview">', '<a href="{% url \'home\' %}">Home Page</a><a href="#overview">'))

c = read("alumni/static/style.css")
if ".people" not in c:
    save("alumni/static/style.css", c + '''
nav a.active{background:var(--yellow)}
.top{display:flex;flex-wrap:wrap;gap:1rem;justify-content:space-between;align-items:center;margin-bottom:1.5rem}
.top form{display:flex;gap:.8rem}
.who{display:flex;align-items:center;gap:.6rem;text-decoration:none;font-size:1.2rem}
.avatar{display:grid;place-items:center;width:3rem;height:3rem;border:3px solid var(--ink);border-radius:50%;background:var(--yellow);font-weight:800}
.people{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,10rem),1fr));gap:1.4rem;padding-right:6px}
.person{display:flex;flex-direction:column;align-items:center;text-align:center;overflow-wrap:anywhere;margin:0}
.person:nth-child(4n+1){background:var(--pink)}.person:nth-child(4n+2){background:var(--sky)}
.person:nth-child(4n+3){background:var(--lav)}.person:nth-child(4n){background:var(--mint)}
''')
print("Done")
