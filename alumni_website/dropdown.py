# Run inside the folder that has manage.py, after update.py:  python dropdown.py
from pathlib import Path
import re, sys
m, f = Path("alumni/models.py"), Path("alumni/forms.py")
if not m.exists():
    sys.exit("Run this inside the folder that has manage.py")
t = m.read_text(encoding="utf-8")
if "register_no" not in t:
    sys.exit("Run update.py first")
if "DEPARTMENTS" not in t:
    lists = '''DEPARTMENTS = ["PG Department of " + d for d in [
    "Commerce & Management", "Computer Science", "English", "Journalism & Mass Communication",
    "Psychology", "Chemistry", "Physics", "Mathematics", "Arabic"]]
COURSES = ["BCA", "BBA", "Bcom taxation", "Bcom finance", "Bcom cooperation",
    "BA arabic", "BA English", "Bsc computer science"]
BATCHES = [f"{y}–{y+3}" for y in range(2002, 2021)]

def options(values):
    return [(v, v) for v in values]

'''
    t = t.replace("class Profile(", lists + "class Profile(", 1)
    for name, line in {
        "course": 'models.CharField("Course", max_length=80, choices=options(COURSES), default="")',
        "department": 'models.CharField("Dept", max_length=80, choices=options(DEPARTMENTS))',
        "batch": 'models.CharField("Batch", max_length=9, choices=options(BATCHES))',
    }.items():
        t = re.sub(rf"^    {name} = .*$", lambda x: f"    {name} = {line}", t, count=1, flags=re.M)
    m.write_text(t, encoding="utf-8")
s = f.read_text(encoding="utf-8")
s = re.sub(r"    def clean_batch\(self\):.*?return y\n", "", s, flags=re.S)
f.write_text(s, encoding="utf-8")
print("Done. Now run makemigrations and migrate.")
