from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views import View


class HomeRedirectView(LoginRequiredMixin, View):
    def get(self, request):
        if request.user.is_admin:
            return redirect("crm:dashboard")
        return redirect("crm:orders")
