from django import forms
from django.contrib.auth import get_user_model

from .models import Car, Client, Order, Payment, Service, StudioSettings
from .services import normalize_phone

User = get_user_model()


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "input"


class ClientForm(StyledModelForm):
    class Meta:
        model = Client
        fields = ["name", "phone", "email", "source", "note"]
        widgets = {
            "phone": forms.TextInput(attrs={"placeholder": "+996 555 123 456"}),
            "note": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if Client.objects.filter(phone=phone).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Клиент с таким телефоном уже есть.")
        return phone


class CarForm(StyledModelForm):
    class Meta:
        model = Car
        fields = ["brand", "model", "plate", "color", "year"]
        widgets = {
            "brand": forms.TextInput(attrs={"placeholder": "Toyota"}),
            "model": forms.TextInput(attrs={"placeholder": "Camry"}),
            "plate": forms.TextInput(attrs={"placeholder": "01 123 ABC"}),
        }


class MasterChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.get_full_name() or obj.username


class OrderForm(forms.Form):
    client = forms.ModelChoiceField(Client.objects.order_by("name"), required=False, label="Клиент", empty_label="— новый клиент —")
    new_client_name = forms.CharField(max_length=100, required=False, label="Имя нового клиента")
    new_client_phone = forms.CharField(max_length=20, required=False, label="Телефон нового клиента")
    car = forms.ModelChoiceField(Car.objects.all(), required=False, label="Автомобиль")
    new_car_brand = forms.CharField(max_length=50, required=False, label="Марка")
    new_car_model = forms.CharField(max_length=50, required=False, label="Модель")
    new_car_plate = forms.CharField(max_length=15, required=False, label="Госномер")
    services = forms.ModelMultipleChoiceField(Service.objects.filter(is_active=True), label="Услуги", widget=forms.CheckboxSelectMultiple)
    master = MasterChoiceField(None, required=False, label="Мастер", empty_label="— без мастера —")
    start = forms.DateTimeField(
        label="Дата и время",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "step": 1800}, format="%Y-%m-%dT%H:%M"),
    )
    comment = forms.CharField(required=False, label="Комментарий", widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["master"].queryset = User.objects.filter(role=User.Role.MASTER, is_active=True).order_by("first_name")
        for name, field in self.fields.items():
            if name != "services":
                field.widget.attrs["class"] = "input"

    def clean(self):
        data = super().clean()
        client = data.get("client")
        name = data.get("new_client_name", "").strip()
        phone = normalize_phone(data.get("new_client_phone", ""))
        data["new_client_phone"] = phone
        if not client:
            if name and phone:
                client = Client.objects.filter(phone=phone).first()
                data["client"] = client
            else:
                self.add_error("client", "Выберите клиента или введите имя и телефон нового.")
        car = data.get("car")
        if car and client and car.client_id != client.pk:
            self.add_error("car", "Этот автомобиль принадлежит другому клиенту.")
        if bool(data.get("new_car_brand")) != bool(data.get("new_car_model")):
            self.add_error("new_car_model", "Укажите и марку, и модель.")
        return data


class PaymentForm(StyledModelForm):
    class Meta:
        model = Payment
        fields = ["amount", "method"]

    def __init__(self, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Сумма должна быть больше нуля.")
        if self.order and amount > self.order.balance:
            raise forms.ValidationError(f"Больше остатка: осталось {self.order.balance} сом.")
        return amount


class OrderCommentForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 3, "class": "input"})}


class ServiceForm(StyledModelForm):
    class Meta:
        model = Service
        fields = ["title", "description", "price", "duration_minutes", "order", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].widget.attrs["class"] = "checkbox"


class StaffForm(StyledModelForm):
    password = forms.CharField(label="Пароль", required=False, widget=forms.PasswordInput(render_value=False))

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "phone", "role", "color", "is_active"]
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].widget.attrs["class"] = "checkbox"
        self.fields["color"].widget.attrs["class"] = "input input--color"
        if self.instance.pk:
            self.fields["password"].help_text = "Оставьте пустым, чтобы не менять."
        else:
            self.fields["password"].required = True

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password and len(password) < 6:
            raise forms.ValidationError("Минимум 6 символов.")
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data["password"]:
            user.set_password(self.cleaned_data["password"])
        user.is_staff = user.role == User.Role.ADMIN
        if commit:
            user.save()
        return user


class StudioSettingsForm(StyledModelForm):
    class Meta:
        model = StudioSettings
        fields = ["open_time", "close_time", "address", "phone", "telegram_chat_id"]
        widgets = {
            "open_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "close_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def clean(self):
        data = super().clean()
        if data.get("open_time") and data.get("close_time") and data["close_time"] <= data["open_time"]:
            self.add_error("close_time", "Закрытие должно быть позже открытия.")
        return data
