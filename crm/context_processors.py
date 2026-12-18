from django.urls import resolve, Resolver404

from .menu import menu_for

SECTIONS = {
    "crm:client_create": "crm:clients",
    "crm:client_detail": "crm:clients",
    "crm:client_update": "crm:clients",
    "crm:car_create": "crm:clients",
}


def crm_menu(request):
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated and hasattr(user, "is_admin")):
        return {}
    try:
        match = resolve(request.path_info)
        current = f"{match.namespace}:{match.url_name}" if match.namespace else match.url_name
    except Resolver404:
        current = ""
    current = SECTIONS.get(current, current)
    return {"crm_menu": menu_for(user), "crm_current": current}
