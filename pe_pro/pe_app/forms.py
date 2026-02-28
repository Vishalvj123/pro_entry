from django import forms
from .models import AppUser, GoodsEntry


# =========================
# REGISTER FORM
# =========================

class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = AppUser
        fields = ["username", "password", "role"]


# =========================
# LOGIN FORM
# =========================

class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)


# =========================
# GOODS ENTRY FORM
# =========================
# (Now only handles item-level data)
# Company & Category handled in GoodsBatch

class GoodsForm(forms.ModelForm):

    class Meta:
        model = GoodsEntry
        fields = [
            "item_name",
            "image",
            "status"
        ]

        widgets = {
            "item_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Item name (optional)"
            }),
            "image": forms.ClearableFileInput(attrs={
                "class": "form-control"
            }),
            "status": forms.Select(attrs={
                "class": "form-select"
            }),
        }