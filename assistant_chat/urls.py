from django.urls import path
from .views import chat

urlpatterns = [path("incidents/<int:pk>/chat/", chat, name="chat")]

# Chatbot Workspace - Giai doan 6.3
from .workspace_urls import urlpatterns as workspace_patterns

urlpatterns += workspace_patterns
