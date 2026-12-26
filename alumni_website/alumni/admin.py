from django.contrib import admin
from .models import Profile, Entry, Event
admin.site.register([Profile, Entry, Event])
