from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("support.urls")),
]

# DOAN2_GUIDANCE_URLS_V1
from django.urls import path as _guide_path, include as _guide_include

urlpatterns = [_guide_path("", _guide_include("guidance.urls")), *urlpatterns]

# DOAN2_CHAT_URLS_V1
from django.urls import path as _chat_path, include as _chat_include

urlpatterns = [_chat_path("", _chat_include("assistant_chat.urls")), *urlpatterns]
