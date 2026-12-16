from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"placeholder": "Логин", "autocomplete": "username", "class": "input"}
        )
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Пароль", "autocomplete": "current-password", "class": "input"}
        )
