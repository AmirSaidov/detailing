from django import forms

from .models import Car, Client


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


class CarForm(StyledModelForm):
    class Meta:
        model = Car
        fields = ["brand", "model", "plate", "color", "year"]
        widgets = {
            "brand": forms.TextInput(attrs={"placeholder": "Toyota"}),
            "model": forms.TextInput(attrs={"placeholder": "Camry"}),
            "plate": forms.TextInput(attrs={"placeholder": "01 123 ABC"}),
        }
