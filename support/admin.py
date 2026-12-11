from django.contrib import admin
from .models import Device, Category, Article, Incident, ProgressNote


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "published", "reviewed_on"]
    list_filter = ["published", "category"]
    search_fields = ["title", "summary"]


admin.site.register([Device, Category, Incident, ProgressNote])
admin.site.site_header = "DoAn2 • Quản trị kiến thức"
