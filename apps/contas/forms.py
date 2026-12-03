from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm


class EntrarForm(AuthenticationForm):
    """Login por e-mail e senha. O papel vem do banco, não da tela."""

    username = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email", "placeholder": "voce@escola.com"}),
    )
    password = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    error_messages = {
        "invalid_login": "E-mail ou senha incorretos.",
        "inactive": "Este acesso foi desativado pela coordenação.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def clean(self):
        try:
            return super().clean()
        except forms.ValidationError:
            # O Django recusa o acesso desativado como se a senha estivesse errada.
            # Só quando a senha confere avisamos que o acesso foi desativado
            # (assim a mensagem não revela quem tem cadastro).
            usuario = self._usuario_desativado()
            if usuario is not None:
                raise forms.ValidationError(self.error_messages["inactive"], code="inactive") from None
            raise

    def _usuario_desativado(self):
        email, senha = self.cleaned_data.get("username"), self.cleaned_data.get("password")
        if not (email and senha):
            return None
        usuario = get_user_model().objects.filter(email__iexact=email, is_active=False).first()
        return usuario if usuario is not None and usuario.check_password(senha) else None
