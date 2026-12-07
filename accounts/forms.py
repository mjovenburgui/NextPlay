"""Formularios de las cuentas: los de Registro (SignupForm), Iniciar sesión (LoginForm), Cambiar contraseña
(PasswordForm) y la contraseña nueva de Recuperar contraseña (NewPasswordForm), todos con los textos de NextPlay, de
tú; el de Editar perfil (ProfileForm: datos, apariencia, escaparate, redes, privacidad y avisos, también para su vista
previa), el del paso «Tu perfil» de Configurar NextPlay (SetupProfileForm) y el de la cuenta de otra plataforma
(PlatformAccountForm), en Cuentas vinculadas de Editar perfil y en el modal «Vincular cuentas» del Perfil.
"""

import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, SetPasswordForm, UserCreationForm
from django.core.files.uploadedfile import UploadedFile
from django.db.models import F, Q
from django.urls import reverse

from games.models import Game
from library.models import LibraryEntry, Review

from . import banner, images, notices
from .models import (
    DEFAULT_ACCENT, FRAME_ZOOM_MAX, HEX_COLOR, SECTIONS, SOCIAL_LINKS, FavoriteGame, PlatformAccount, Profile,
    normalize_handle,
)

User = get_user_model()

# Los ID de imagen de IGDB son letras minúsculas y números (p. ej. «ar5l8» o «sc6lg9»).
IGDB_IMAGE_ID = re.compile(r"^[a-z0-9]{1,40}$")
# Imágenes del perfil: campo → tipo de imagen en accounts.images.
IMAGE_FIELDS = {"avatar": "avatar", "banner": "banner", "background": "background"}
# Dirección blob: con la que el navegador enseña una imagen elegida y aún sin subir (solo vale en ese navegador).
LOCAL_IMAGE = re.compile(r"^blob:https?://[^\s\"'<>]+$")
# Campos del encuadre de cada imagen (Profile.avatar_x...): la posición la pone el editor de Editar perfil al
# arrastrar la imagen (campos ocultos), el zoom es una barra y «entera», una casilla.
FRAMING_FIELDS = tuple(f"{name}_{part}" for name in IMAGE_FIELDS for part in ("x", "y", "zoom", "fit"))


class SignupForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        # Los avisos de Django para el usuario: «Introduza un nombre de usuario válido…» y «Ya existe un usuario con
        # este nombre».
        error_messages = {
            "username": {
                "invalid": "Solo puede llevar letras, números y los signos @ . + - _ (sin espacios).",
                "unique": "Ese nombre de usuario ya lo tiene otra persona: prueba con otro.",
            },
        }

    def __init__(self, *args, **kwargs):
        """Cambia los textos de ayuda de Django, de usted y con alguna falta («Requerido. 150 carácteres como
        máximo…», «Para verificar, introduzca la misma contraseña anterior»), por los de NextPlay. La ayuda de la
        contraseña sale de sus reglas (accounts/passwords.py).

        Pantallas: Registro.
        """
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = "Es el de la dirección de tu perfil. Letras, números y @ . + - _, sin espacios."
        self.fields["email"].help_text = "Para recuperar la contraseña si la olvidas y para los avisos que pidas por correo."
        self.fields["password2"].label = "Repite la contraseña"
        self.fields["password2"].help_text = ""

    def clean_email(self):
        """Pasa el correo a minúsculas y rechaza el registro si ya hay una cuenta con ese correo.

        Pantallas: Registro.
        """
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email


class LoginForm(AuthenticationForm):
    """Entrar (cuenta/login/) con el aviso de NextPlay si el usuario o la contraseña no son: el de Django dice «Por
    favor, introduzca un nombre de usuario y clave correctos. Observe que ambos campos pueden ser sensibles a
    mayúsculas»."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "El usuario o la contraseña no son correctos. Ojo con las mayúsculas, que cuentan.",
    }


class NewPasswordMixin:
    """La contraseña nueva, dos veces, con los textos de NextPlay: la segunda se llama «Repite la nueva» y pierde la
    ayuda de Django («Para verificar, introduzca la misma contraseña anterior»). La de la primera sale de las reglas
    de accounts/passwords.py."""

    def __init__(self, *args, **kwargs):
        """Cambia la etiqueta de la repetición y le quita la ayuda.

        Pantallas: Cambiar contraseña, Recuperar contraseña.
        """
        super().__init__(*args, **kwargs)
        self.fields["new_password2"].label = "Repite la nueva"
        self.fields["new_password2"].help_text = ""


class NewPasswordForm(NewPasswordMixin, SetPasswordForm):
    """La contraseña nueva que se elige con el enlace del correo de Recuperar contraseña (cuenta/reset/…/)."""


class PasswordForm(NewPasswordMixin, PasswordChangeForm):
    """Cambiar la contraseña (cuenta/password_change/) con los textos de NextPlay, de tú: el de Django pide la
    «Contraseña antigua» y, si no es, dice «Su contraseña antigua es incorrecta. Por favor, vuelva a introducirla»."""

    error_messages = {
        **PasswordChangeForm.error_messages,
        "password_incorrect": "Esa no es tu contraseña actual. Vuelve a escribirla.",
    }

    def __init__(self, *args, **kwargs):
        """Llama «Contraseña actual» a la de ahora (Django la llama «Contraseña antigua»).

        Pantallas: Cambiar contraseña.
        """
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Contraseña actual"


class ProfileForm(forms.ModelForm):
    """Todo lo que se cambia en Editar perfil salvo las tiendas y las cuentas vinculadas.

    Datos (nombre, estado, pronombres, ubicación, biografía), apariencia (foto, cabecera, fondo, color y
    diseño), escaparate (favoritos, reseña destacada y secciones), redes sociales, privacidad y avisos. Las
    redes llegan en campos link_<red> y se guardan juntas en Profile.links; los avisos, en campos aviso_<grupo> y
    correo_<grupo> que se guardan juntos en Profile.notification_prefs. Los favoritos y las secciones llegan como
    listas en el orden en que están en la página.
    """

    # Campos con valor por defecto que pueden no venir en el envío: si faltan se deja lo que había.
    OPTIONAL = (
        "avatar_source", "avatar_shape", "banner_mode", "background_mode", "background_dim", "layout",
        *(name for name in FRAMING_FIELDS if not name.endswith("_fit")),
    )
    # Interruptores de «Privacidad».
    PRIVACY = ("is_public", "diary_visible")

    favoritos = forms.TypedMultipleChoiceField(coerce=int, required=False)
    quitar_favoritos = forms.TypedMultipleChoiceField(coerce=int, required=False)
    secciones = forms.MultipleChoiceField(choices=SECTIONS, required=False)
    secciones_visibles = forms.MultipleChoiceField(choices=SECTIONS, required=False)

    class Meta:
        model = Profile
        fields = (
            "display_name", "bio", "status_emoji", "status_text", "pronouns", "location",
            "avatar", "avatar_source", "avatar_shape", "banner_mode", "banner", "banner_game", "banner_art",
            "background_mode", "background", "background_dim", "accent_color", "accent_from_banner", "layout",
            "pinned_review", "is_public", "diary_visible", *FRAMING_FIELDS,
        )
        widgets = {
            **{f"{name}_{part}": forms.HiddenInput for name in IMAGE_FIELDS for part in ("x", "y")},
            **{f"{name}_zoom": forms.NumberInput(attrs={"type": "range", "step": 5}) for name in IMAGE_FIELDS},
            "bio": forms.Textarea(attrs={"rows": 4}),
            # Sin etiqueta propia a la vista (la del campo, «Estado», es la del texto): la lleva para los lectores.
            "status_emoji": forms.TextInput(
                attrs={"placeholder": "🎮", "class": "emoji-input", "aria-label": "Emoji del estado"},
            ),
            "status_text": forms.TextInput(attrs={"placeholder": "Platineando Bloodborne"}),
            "pronouns": forms.TextInput(attrs={"placeholder": "él, ella, elle…"}),
            "location": forms.TextInput(attrs={"placeholder": "Madrid"}),
            "avatar": forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp,image/gif"}),
            "banner": forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp,image/gif"}),
            "background": forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp,image/gif"}),
            "avatar_source": forms.RadioSelect,
            "avatar_shape": forms.RadioSelect,
            "banner_mode": forms.RadioSelect,
            "background_mode": forms.RadioSelect,
            "layout": forms.RadioSelect,
            "banner_art": forms.HiddenInput,
            "background_dim": forms.NumberInput(attrs={"type": "range", "min": 0, "max": 90, "step": 5}),
            "accent_color": forms.TextInput(attrs={"type": "color"}),
        }

    def __init__(self, *args, user, **kwargs):
        """Prepara el formulario para user.

        Los juegos de la cabecera son los de su biblioteca (y el que ya tenga puesto), las reseñas que
        puede destacar son las suyas y las fotos que puede elegir son las de las cuentas que tiene
        vinculadas. Añade un campo por red social con lo que tenga guardado y los interruptores de «Avisos».

        Pantallas: Editar perfil (y su vista previa).
        """
        super().__init__(*args, **kwargs)
        self.user = user
        profile = self.instance
        for name in self.OPTIONAL:
            self.fields[name].required = False
        for name in IMAGE_FIELDS:
            # Límites de la barra del zoom (Django le pondría min="0" por ser un entero positivo).
            self.fields[f"{name}_zoom"].widget.attrs.update({"min": 100, "max": FRAME_ZOOM_MAX})

        sources = {Profile.AvatarSource.AUTO, Profile.AvatarSource.UPLOAD, Profile.AvatarSource.INITIAL}
        if profile.steam_linked:
            sources.add(Profile.AvatarSource.STEAM)
        if profile.psn:
            sources.add(Profile.AvatarSource.PSN)
        if profile.xbox:
            sources.add(Profile.AvatarSource.XBOX)
        field = self.fields["avatar_source"]
        field.choices = [choice for choice in field.choices if choice[0] in sources]

        field = self.fields["banner_game"]
        field.queryset = Game.objects.filter(
            Q(library_entries__user=user) | Q(pk=profile.banner_game_id or 0)
        ).distinct().order_by("name")
        field.empty_label = "Elige un juego de tu biblioteca"
        # Al cambiar de juego, HTMX trae sus imágenes para elegir la de la cabecera.
        field.widget.attrs.update({
            "hx-get": reverse("banner_arts"), "hx-trigger": "change", "hx-target": "#banner-arts", "hx-swap": "outerHTML",
        })

        field = self.fields["pinned_review"]
        field.queryset = (
            Review.objects.filter(user=user).published().select_related("game").order_by("game__name", "-published_at")
        )
        # Con varias reseñas del mismo juego, la fecha las distingue.
        field.label_from_instance = lambda review: f"{review.game.name} ({review.published_at:%d/%m/%Y})"
        field.empty_label = "Ninguna"

        self.favorites = list(user.favorite_games.select_related("game"))
        choices = [(favorite.game_id, favorite.game.name) for favorite in self.favorites]
        self.fields["favoritos"].choices = choices
        self.fields["quitar_favoritos"].choices = choices

        # El selector de color no admite «vacío»: sin color propio enseña el violeta de NextPlay.
        self.initial["accent_color"] = profile.accent
        links = profile.links or {}
        for key, (name, _, _) in SOCIAL_LINKS.items():
            self.fields[f"link_{key}"] = forms.CharField(
                label=name, required=False, max_length=200, initial=links.get(key, "")
            )
        # Campo de texto y no type=url: así el navegador acepta «miweb.com» y Django le pone https://.
        self.fields["link_web"] = forms.URLField(
            label="Web", required=False, max_length=200, assume_scheme="https", initial=links.get("web", ""),
            widget=forms.TextInput(attrs={"inputmode": "url", "placeholder": "https://…"}),
        )
        # Casillas de «Avisos», por grupo de accounts.notices: la campana (aviso_<grupo>), la notificación del móvil o
        # del ordenador (notificacion_<grupo>) y, en los que también pueden llegar por correo, el correo
        # (correo_<grupo>). Lo que no ha tocado sale encendido.
        prefs = profile.notification_prefs
        for key, group in notices.GROUPS.items():
            self.fields[f"aviso_{key}"] = forms.BooleanField(
                label=group.label, help_text=group.help_text, required=False, initial=notices.enabled(prefs, key),
            )
            self.fields[f"notificacion_{key}"] = forms.BooleanField(
                label="Notificación", required=False, initial=notices.enabled(prefs, key, notices.PUSH),
            )
            if group.email:
                self.fields[f"correo_{key}"] = forms.BooleanField(
                    label="Por correo", required=False, initial=notices.enabled(prefs, key, notices.EMAIL),
                    help_text=f"A {user.email}." if user.email else "Tu cuenta no tiene correo.",
                )
        # Nombres de las imágenes guardadas, para borrarlas del disco si se sustituyen o se quitan.
        self._old_images = {name: getattr(profile, name).name for name in IMAGE_FIELDS}

    @property
    def privacy_fields(self):
        """Los campos de «Privacidad», que la plantilla pinta como interruptores.

        Pantallas: Editar perfil (Privacidad).
        """
        return [self[name] for name in self.PRIVACY]

    @property
    def notice_rows(self):
        """Las casillas de «Avisos», grupo a grupo: (la de la campana, la de la notificación y la del correo o None).

        Pantallas: Editar perfil (Avisos).
        """
        return [
            (self[f"aviso_{key}"], self[f"notificacion_{key}"], self[f"correo_{key}"] if group.email else None)
            for key, group in notices.GROUPS.items()
        ]

    def _clean_image(self, name):
        """Pasa la imagen nueva del campo name por accounts.images; sin imagen nueva deja lo que había (False = quitarla).

        Pantallas: Editar perfil (Apariencia: foto, cabecera y fondo).
        """
        value = self.cleaned_data.get(name)
        if isinstance(value, UploadedFile):
            return images.process(value, IMAGE_FIELDS[name])
        return value

    def clean_avatar(self):
        """Foto de perfil nueva, recortada en cuadrado y en WebP.

        Pantallas: Editar perfil (Apariencia › Foto de perfil).
        """
        return self._clean_image("avatar")

    def clean_banner(self):
        """Imagen de cabecera nueva, recortada en apaisado (3:1) y en WebP.

        Pantallas: Editar perfil (Apariencia › Cabecera).
        """
        return self._clean_image("banner")

    def clean_background(self):
        """Imagen de fondo nueva, reducida a 1920 × 1200 como mucho y en WebP.

        Pantallas: Editar perfil (Apariencia › Fondo de la página).
        """
        return self._clean_image("background")

    def clean_accent_color(self):
        """Color en minúsculas; vacío si es el violeta por defecto. Rechaza lo que no sea #rrggbb.

        Pantallas: Editar perfil (Apariencia › Color del perfil).
        """
        value = (self.cleaned_data.get("accent_color") or "").strip().lower()
        if value and not HEX_COLOR.match(value):
            raise forms.ValidationError("Elige un color de la paleta o escribe uno como #9d5cff.")
        return "" if value == DEFAULT_ACCENT else value

    def clean_banner_art(self):
        """ID de la imagen de IGDB elegida para la cabecera; solo minúsculas y números, como los de IGDB.

        Pantallas: Editar perfil (Apariencia › Cabecera con una imagen de un juego).
        """
        value = (self.cleaned_data.get("banner_art") or "").strip()
        if value and not IGDB_IMAGE_ID.match(value):
            raise forms.ValidationError("La imagen del juego no es válida.")
        return value

    def clean(self):
        """Comprueba las redes sociales y que la cabecera y el fondo elegidos tengan su imagen o su juego.

        Deja en cleaned_data["links"] el diccionario que se guardará en Profile.links.

        Pantallas: Editar perfil (Redes sociales y Apariencia).
        """
        data = super().clean()
        links = {}
        for key, (name, pattern, _) in SOCIAL_LINKS.items():
            value = normalize_handle(key, data.get(f"link_{key}"))
            if value and not re.match(pattern, value):
                self.add_error(f"link_{key}", f"No parece un usuario de {name} válido.")
            elif value:
                links[key] = value
        web = data.get("link_web")
        if web and not web.lower().startswith(("http://", "https://")):
            self.add_error("link_web", "La web tiene que empezar por http:// o https://.")
        elif web:
            links["web"] = web
        data["links"] = links

        banner_mode = data.get("banner_mode") or self.instance.banner_mode
        if banner_mode == Profile.BannerMode.IMAGE and not data.get("banner") and "banner" not in self.errors:
            self.add_error("banner", "Sube la imagen de la cabecera o elige otro tipo de cabecera.")
        if banner_mode == Profile.BannerMode.GAME and not data.get("banner_game") and "banner_game" not in self.errors:
            self.add_error("banner_game", "Elige el juego de la cabecera.")
        background_mode = data.get("background_mode") or self.instance.background_mode
        if background_mode == Profile.BackgroundMode.IMAGE and not data.get("background") and "background" not in self.errors:
            self.add_error("background", "Sube la imagen de fondo o elige otro fondo.")
        game = data.get("banner_game")
        if not game:
            data["banner_art"] = ""
        elif game.pk != self.instance.banner_game_id and data.get("banner_art") == self.instance.banner_art:
            # Ha cambiado de juego pero la imagen es la del anterior (p. ej. sin JavaScript): su portada.
            data["banner_art"] = ""
        return data

    def save(self, commit=True):
        """Guarda el perfil con sus redes, el orden de sus secciones y los avisos que quiere recibir.

        Con commit también borra del disco las imágenes sustituidas o quitadas, guarda el orden de los
        favoritos (quitando los marcados) y pone al día la cabecera «Lo que estoy jugando» y el color sacado de la
        cabecera (accounts.banner).

        Pantallas: Editar perfil (botón «Guardar»), Perfil (todo lo que se personaliza), todas (tu nombre y tu foto en
        la barra de arriba), Avisos (los que te llegan).
        """
        profile = super().save(commit=False)
        self._apply_extras(profile)
        if commit:
            profile.save()
            self._delete_replaced_images(profile)
            self._save_favorites()
            # La cabecera «Lo que estoy jugando» y el color de la cabecera se calculan al guardar, no al abrir el perfil.
            banner.refresh_playing(profile)
            banner.apply_color(profile)
        return profile

    def preview(self):
        """Perfil y favoritos tal como quedarían con lo enviado, para la vista previa de Editar perfil.

        No guarda nada: valida el formulario y lo que no sea válido se queda como estaba. Las imágenes
        nuevas no llegan, porque no se suben hasta guardar; en su lugar vienen en local_avatar,
        local_banner y local_background las direcciones blob: con las que el navegador ya las enseña. La cabecera
        «Lo que estoy jugando» y el color de la cabecera salen como quedarían (accounts.banner.preview).
        Devuelve (perfil sin guardar, favoritos en su nuevo orden).

        Pantallas: Editar perfil (vista previa).
        """
        self.is_valid()
        profile = self.instance
        self._apply_extras(profile)
        banner.preview(profile)
        profile.preview_images = {
            name: url for name in IMAGE_FIELDS if LOCAL_IMAGE.match(url := self.data.get(f"local_{name}", ""))
        }
        return profile, self._favorite_changes()[1]

    def _apply_extras(self, profile):
        """Pone en profile lo que no se guarda campo a campo: las redes (en links), el orden y la visibilidad de las
        secciones y los avisos que quiere recibir (en notification_prefs).

        Si las secciones enviadas no son válidas, se dejan como estaban. Los avisos solo cambian si el envío trae la
        sección «Avisos» (lo dice su campo oculto «avisos»): un envío sin ella no apaga ninguno.

        Pantallas: Editar perfil (redes, secciones del escaparate y avisos, también en la vista previa), Perfil (redes
        y escaparate), Avisos (los que te llegan).
        """
        profile.links = self.cleaned_data.get("links", {})
        sections, visible = self.cleaned_data.get("secciones"), self.cleaned_data.get("secciones_visibles")
        if "secciones" in self.data and sections is not None and visible is not None:
            profile.sections = [[key, key in visible] for key in dict.fromkeys(sections)]
        if "avisos" in self.data:
            profile.notification_prefs = {
                key: {
                    notices.BELL: bool(self.cleaned_data.get(f"aviso_{key}")),
                    notices.PUSH: bool(self.cleaned_data.get(f"notificacion_{key}")),
                    **({notices.EMAIL: bool(self.cleaned_data.get(f"correo_{key}"))} if group.email else {}),
                }
                for key, group in notices.GROUPS.items()
            }

    def _delete_replaced_images(self, profile):
        """Borra del disco las imágenes que tenía el perfil y ya no usa (sustituidas por otra o quitadas).

        Pantallas: Editar perfil (al cambiar o quitar la foto, la cabecera o el fondo).
        """
        for name, old in self._old_images.items():
            image = getattr(profile, name)
            if old and image.name != old:
                image.storage.delete(old)

    def _save_favorites(self):
        """Quita los favoritos marcados y guarda el orden en que llegaron los demás (los que no llegaron, al final).

        Pantallas: Editar perfil (Escaparate › Juegos favoritos), Perfil (favoritos del escaparate), Ficha del juego
        (botón de favoritos).
        """
        if "favoritos" not in self.data and "quitar_favoritos" not in self.data:
            return
        removed, kept = self._favorite_changes()
        FavoriteGame.objects.filter(user=self.user, game_id__in=removed).delete()
        for position, favorite in enumerate(kept):
            favorite.position = position
        FavoriteGame.objects.bulk_update(kept, ["position"])

    def _favorite_changes(self):
        """(ids de los juegos que se quitan, favoritos que quedan) según el envío, sin guardar nada.

        Los que quedan van en el orden en que llegaron en favoritos y los que no llegaron, al final.

        Pantallas: Editar perfil (Juegos favoritos y su vista previa).
        """
        removed = set(self.cleaned_data.get("quitar_favoritos", []))
        kept = [favorite for favorite in self.favorites if favorite.game_id not in removed]
        order = [game_id for game_id in dict.fromkeys(self.cleaned_data.get("favoritos", [])) if game_id not in removed]
        order += [favorite.game_id for favorite in kept if favorite.game_id not in order]
        kept.sort(key=lambda favorite: order.index(favorite.game_id))
        return removed, kept


class SetupProfileForm(forms.ModelForm):
    """El paso «Tu perfil» de Configurar NextPlay: el nombre visible, la biografía, qué foto se enseña y hasta
    FavoriteGame.MAX_PER_USER juegos favoritos. Lo demás del perfil (la cabecera, el color, el escaparate, las redes…)
    se queda en Editar perfil.

    La foto (campo «foto») se elige entre las de sus cuentas vinculadas, una subida y la inicial. Si la elegida es la que
    ya pondría la automática, se queda en automática, para que siga sola lo que cambie (p. ej. una foto subida más
    adelante). Los favoritos se eligen entre los que ya lo son y los juegos que más ha jugado.
    """

    # Juegos que se proponen como favoritos, contando los que ya lo son.
    SUGGESTIONS = 10
    # Las fotos que se pueden elegir, en este orden: (clave, texto, avatar_source). Las de las cuentas solo salen si las
    # tiene; «upload» sale siempre, para subir una.
    PHOTOS = (
        ("steam", "La de Steam", Profile.AvatarSource.STEAM),
        ("psn", "La de PlayStation", Profile.AvatarSource.PSN),
        ("xbox", "La de Xbox", Profile.AvatarSource.XBOX),
        ("upload", "Una tuya", Profile.AvatarSource.UPLOAD),
        ("initial", "Tu inicial", Profile.AvatarSource.INITIAL),
    )
    # Las que mira la automática, en su orden (ver Profile.avatar_url): pone la primera que tenga.
    AUTOMATIC = ("upload", "steam", "psn", "xbox")

    foto = forms.ChoiceField(label="Tu foto", widget=forms.RadioSelect, required=False)
    favoritos = forms.TypedMultipleChoiceField(label="Tus favoritos", coerce=int, required=False)

    class Meta:
        model = Profile
        fields = ("display_name", "bio", "avatar")
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "Qué juegas, qué buscas, dónde encontrarte."}),
            "avatar": forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp,image/gif"}),
        }

    def __init__(self, *args, user, **kwargs):
        """Prepara el paso para user: las fotos que puede elegir (marcada la que se ve ahora), los nombres de sus
        cuentas vinculadas para usarlos de nombre visible y los juegos que se le proponen como favoritos.

        Pantallas: Configurar NextPlay (Tu perfil).
        """
        super().__init__(*args, **kwargs)
        self.user = user
        profile = self.instance
        self.fields["display_name"].widget.attrs.update({"placeholder": user.username, "autocomplete": "nickname"})
        psn, xbox = profile.psn, profile.xbox
        self.photo_urls = {
            "steam": profile.steam_avatar,
            "psn": psn.avatar if psn else "",
            "xbox": xbox.avatar if xbox else "",
            "upload": profile.avatar.url if profile.avatar else "",
            "initial": "",
        }
        field = self.fields["foto"]
        field.choices = [
            (key, label) for key, label, _ in self.PHOTOS if self.photo_urls[key] or key in ("upload", "initial")
        ]
        field.initial = self._shown_photo()
        self._old_avatar = profile.avatar.name

        # Los nombres de sus cuentas, por si quiere usar uno: los de Steam, su PSN ID y su gamertag de Xbox.
        names = [account.persona for account in profile.steam_accounts]
        names += [psn.online_id if psn else "", xbox.gamertag if xbox else ""]
        limit = Profile._meta.get_field("display_name").max_length
        self.name_suggestions = [
            name for name in dict.fromkeys(name.strip() for name in names)
            if name and len(name) <= limit and name not in (profile.display_name, user.username)
        ][:3]

        # Los favoritos que ya tiene, en su orden, y detrás los juegos que más ha jugado.
        self.favorites = list(user.favorite_games.select_related("game"))
        favorite_ids = [favorite.game_id for favorite in self.favorites]
        entries = LibraryEntry.objects.filter(user=user).select_related("game")
        in_library = {entry.game_id: entry for entry in entries.filter(game_id__in=favorite_ids)}
        played = entries.exclude(game_id__in=favorite_ids).order_by(F("total_minutes").desc(nulls_last=True), "-pk")
        self.suggestions = [(favorite.game, in_library.get(favorite.game_id)) for favorite in self.favorites]
        self.suggestions += [(entry.game, entry) for entry in played[:max(self.SUGGESTIONS - len(self.favorites), 0)]]
        self.fields["favoritos"].choices = [(game.pk, game.name) for game, _ in self.suggestions]
        self.fields["favoritos"].initial = favorite_ids

    def _automatic(self, uploaded):
        """La foto que pondría la automática: la subida (si uploaded), si no la de Steam, PlayStation o Xbox y, si no
        tiene ninguna, la inicial.

        Pantallas: Configurar NextPlay (Tu perfil › Tu foto).
        """
        has = {**{key: bool(url) for key, url in self.photo_urls.items()}, "upload": uploaded}
        return next((key for key in self.AUTOMATIC if has[key]), "initial")

    def _shown_photo(self):
        """La foto que se ve ahora (una clave de PHOTOS): la elegida, si aún la tiene, o la que pone la automática.

        Pantallas: Configurar NextPlay (Tu perfil › Tu foto: la marcada de entrada).
        """
        source = self.instance.avatar_source
        if source == Profile.AvatarSource.INITIAL:
            return "initial"
        chosen = next((key for key, _, value in self.PHOTOS if value == source), None)
        if chosen and self.photo_urls[chosen]:
            return chosen
        return self._automatic(bool(self.photo_urls["upload"]))

    @property
    def photo_rows(self):
        """Las fotos que puede elegir, para pintarlas: (clave, texto, dirección o "" y si va marcada).

        Pantallas: Configurar NextPlay (Tu perfil › Tu foto).
        """
        value = self["foto"].value() or self.fields["foto"].initial
        return [(key, label, self.photo_urls[key], key == value) for key, label in self.fields["foto"].choices]

    @property
    def favorite_rows(self):
        """Los juegos que se proponen como favoritos, para pintarlos: (juego, su entrada de la biblioteca o None y si va
        marcado).

        Pantallas: Configurar NextPlay (Tu perfil › Tus favoritos).
        """
        marked = {str(value) for value in self["favoritos"].value() or []}
        return [(game, entry, str(game.pk) in marked) for game, entry in self.suggestions]

    def clean_avatar(self):
        """Foto nueva, reducida y en WebP (accounts.images); sin foto nueva deja la que había.

        Pantallas: Configurar NextPlay (Tu perfil › Tu foto: «Subir una foto»).
        """
        value = self.cleaned_data.get("avatar")
        if isinstance(value, UploadedFile):
            return images.process(value, "avatar")
        return value

    def clean_favoritos(self):
        """Los favoritos marcados, sin repetir y como mucho FavoriteGame.MAX_PER_USER.

        Pantallas: Configurar NextPlay (Tu perfil › Tus favoritos).
        """
        chosen = list(dict.fromkeys(self.cleaned_data.get("favoritos") or []))
        if len(chosen) > FavoriteGame.MAX_PER_USER:
            raise forms.ValidationError(f"Como mucho {FavoriteGame.MAX_PER_USER} favoritos: desmarca alguno.")
        return chosen

    def clean(self):
        """Si sube una foto, es la que quiere enseñar; si elige «Una tuya» sin haber subido ninguna, se le pide. Sin foto
        elegida (p. ej. un envío sin las casillas) se queda la que se ve.

        Pantallas: Configurar NextPlay (Tu perfil › Tu foto).
        """
        data = super().clean()
        if isinstance(self.files.get("avatar"), UploadedFile):
            data["foto"] = "upload"
        data["foto"] = data.get("foto") or self.fields["foto"].initial
        if data["foto"] == "upload" and not data.get("avatar") and "avatar" not in self.errors:
            self.add_error("avatar", "Elige la foto que quieres subir, o quédate con otra.")
        return data

    def save(self, commit=True):
        """Guarda el nombre, la biografía, la foto (centrada y sin zoom si es nueva) y cuál se enseña y, con commit, borra
        del disco la foto sustituida y guarda los favoritos.

        Pantallas: Configurar NextPlay (Tu perfil: «Guardar y terminar»), Perfil (nombre, foto, biografía y favoritos),
        todas (tu nombre y tu foto en la barra de arriba).
        """
        profile = super().save(commit=False)
        replaced = profile.avatar.name != self._old_avatar
        if replaced:
            # El encuadre de la foto anterior no le vale a la nueva.
            for name in ("avatar_x", "avatar_y", "avatar_zoom", "avatar_fit"):
                setattr(profile, name, Profile._meta.get_field(name).default)
        choice = self.cleaned_data["foto"]
        if choice == self._automatic(bool(profile.avatar)):
            profile.avatar_source = Profile.AvatarSource.AUTO
        else:
            profile.avatar_source = next(source for key, _, source in self.PHOTOS if key == choice)
        if commit:
            profile.save()
            if replaced and self._old_avatar:
                profile.avatar.storage.delete(self._old_avatar)
            self._save_favorites()
        return profile

    def _save_favorites(self):
        """Deja como favoritos los marcados: los que ya lo eran, en su orden, y detrás los nuevos, en el de la página.
        Sin juegos que proponer no toca nada.

        Pantallas: Configurar NextPlay (Tu perfil › Tus favoritos), Perfil (favoritos del escaparate), Ficha del juego
        (botón de favoritos).
        """
        if not self.suggestions:
            return
        chosen = self.cleaned_data.get("favoritos", [])
        current = [favorite.game_id for favorite in self.favorites]
        FavoriteGame.objects.filter(user=self.user).exclude(game_id__in=chosen).delete()
        order = [game_id for game_id in current if game_id in chosen]
        order += [game_id for game_id in chosen if game_id not in current]
        for position, game_id in enumerate(order):
            FavoriteGame.objects.update_or_create(user=self.user, game_id=game_id, defaults={"position": position})


class PlatformAccountForm(forms.Form):
    platform = forms.ChoiceField(label="Plataforma", choices=PlatformAccount.Platform.choices)
    handle = forms.CharField(label="Nombre o código", max_length=40)

    def clean(self):
        """Normaliza el nombre o código y comprueba que tiene el formato de la plataforma elegida.

        Pantallas: Editar perfil (Cuentas vinculadas › Otras plataformas), Perfil (modal «Vincular cuentas»).
        """
        data = super().clean()
        platform, handle = data.get("platform"), data.get("handle")
        if platform and handle is not None:
            handle = PlatformAccount.normalize(platform, handle)
            if not PlatformAccount.is_valid_handle(platform, handle):
                label, help_text = PlatformAccount.RULES[platform][:2]
                raise forms.ValidationError(f"{label} no válido. {help_text}")
            data["handle"] = handle
        return data
