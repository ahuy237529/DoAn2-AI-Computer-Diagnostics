import os
from assistant_chat.provider import config, BackendUnavailable


def workspace(request):
    try:
        mode, model, _ = config()
        error = False
    except BackendUnavailable:
        mode = "search"
        model = ""
        error = True
    return {
        "chat_mode": mode,
        "chat_model": model,
        "chat_config_error": error,
        "classifier_enabled": os.environ.get("DOAN2_AI_MODE", "off").lower() == "on",
    }
