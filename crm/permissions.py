from django.contrib.auth.mixins import UserPassesTestMixin


class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_active and (user.is_admin or user.is_master)


class AdminRequiredMixin(StaffRequiredMixin):
    def test_func(self):
        return super().test_func() and self.request.user.is_admin
