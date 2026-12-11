from django.urls import path
from .workspace_views import chatbot_home, chatbot_new

urlpatterns = [
    path("chatbot/", chatbot_home, name="chatbot_home"),
    path("chatbot/new/", chatbot_new, name="chatbot_new"),
]
