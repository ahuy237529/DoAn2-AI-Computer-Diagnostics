from django.urls import path
from .views import guided

urlpatterns = [path("incidents/<int:pk>/guidance/", guided, name="guided")]
