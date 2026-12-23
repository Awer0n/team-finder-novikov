from django import forms
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from PIL import Image

from config.common import enabled

from .models import User, normalize_phone


class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="От 8 символов. Избегайте простых паролей и одних цифр.",
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean(self):
        data = super().clean()
        if data.get("password"):
            candidate = User(
                **{key: data.get(key, "") for key in ("email", "name", "surname")}
            )
            try:
                password_validation.validate_password(data["password"], candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label="Электронная почта")
    password = forms.CharField(label="Пароль", strip=False, widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        if "email" in data and "password" in data:
            self.user = authenticate(
                email=data["email"].lower(), password=data["password"]
            )
            if self.user is None:
                raise ValidationError("Неверный имейл или пароль")
        return data


class ProfileForm(forms.ModelForm):
    skill_names = forms.CharField(
        label="Навыки",
        required=False,
        help_text="Разделяйте названия запятыми.",
        widget=forms.TextInput(attrs={"list": "skills", "autocomplete": "off"}),
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email", "avatar", "about", "phone", "github_url")
        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
            "about": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True
        self.fields["phone"].widget.attrs["placeholder"] = "+79991234567"
        if self.is_bound and "email" not in self.data:
            self.fields["email"].disabled = True
        if enabled(2):
            self.initial["skill_names"] = ", ".join(
                self.instance.skills.values_list("name", flat=True)
            )
        else:
            del self.fields["skill_names"]

    def clean_skill_names(self):
        names = [
            s.strip() for s in self.cleaned_data["skill_names"].split(",") if s.strip()
        ]
        if any(len(s) > 124 for s in names):
            raise ValidationError("Название навыка не должно превышать 124 символа.")
        return names

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if User.objects.exclude(pk=self.instance.pk).filter(phone=phone).exists():
            raise ValidationError("Этот номер уже используется.")
        return phone

    def clean_avatar(self):
        image = self.cleaned_data.get("avatar")
        if (
            "avatar" in self.files
            and image
            and (
                image.size > 5 * 1024 * 1024
                or image.image.width * image.image.height > 16000000
            )
        ):
            raise ValidationError("Максимум 5 МБ и 16 мегапикселей.")
        if "avatar" in self.files and image:
            try:
                with Image.open(image) as uploaded:
                    uploaded.load()
            except (OSError, ValueError) as error:
                raise ValidationError("Не удалось прочитать изображение.") from error
            image.seek(0)
        return image


class AdminCreateForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "name", "surname")


class AdminChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"

    def clean_phone(self):
        return normalize_phone(self.cleaned_data.get("phone"))


class EmailForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("email",)
        labels = {"email": "Новая электронная почта"}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.exclude(pk=self.instance.pk).filter(email__iexact=email).exists():
            raise ValidationError("Эта почта уже используется.")
        return email
