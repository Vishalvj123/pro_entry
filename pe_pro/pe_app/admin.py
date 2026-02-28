from django.contrib import admin
from .models import AppUser
from .models import GoodsEntry
from .models import Company
# Register your models here.
admin.site.register(AppUser)
admin.site.register(GoodsEntry)
admin.site.register(Company)
