import io
import json
import re
import shutil
import tempfile
import time
from pathlib import Path
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.core.management import CommandError, call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from PIL import Image

from games import igdb, prices
from games.models import Game, GamePrice, Platform
from library.models import LibraryEntry, PlaySession, Review, WishlistItem
from social.models import Activity, Follow

from . import achievements, banner, csv_import, epic, gog, images, matching, notices, psn, push, steam, vapid, xbox
from .views import importar_archivo, perfil, sincronizar_playnite
from .models import (
    Achievement, EpicAccount, ExternalTitle, FavoriteGame, GOGAccount, ImportedTitle, Notification, PlatformAccount,
    PlayniteAccount, Profile, PSNAccount, PushSubscription, SteamAccount, UnlockedAchievement, XboxAccount,
)

User = get_user_model()

# Las importaciones de Steam y de PlayStation también leen los logros y los trofeos, que serían llamadas de verdad: en
# todo el módulo no leen nada, salvo en AchievementsTests, que dice qué contestan (y prueba las funciones de verdad).
REAL_PLAYER_ACHIEVEMENTS, REAL_TROPHY_TITLES = steam.player_achievements, psn.trophy_titles
REAL_TROPHIES_BY_TITLE_ID, REAL_TROPHY_DETAILS = psn.trophies_by_title_id, psn.trophy_details
REAL_ACHIEVEMENT_SCHEMA, REAL_GLOBAL_PERCENTAGES = steam.achievement_schema, steam.global_percentages
NETWORK_PATCHES = [
    mock.patch.object(steam, "player_achievements", return_value=None),
    mock.patch.object(steam, "achievement_schema", return_value=None),
    mock.patch.object(steam, "global_percentages", return_value=None),
    mock.patch.object(psn, "trophy_titles", return_value=[]),
    mock.patch.object(psn, "trophies_by_title_id", return_value={}),
    mock.patch.object(psn, "trophy_details", return_value=None),
    # Después de importar se piden los precios de los juegos que nunca los han tenido: tampoco, salvo en las pruebas
    # que lo miran (con REAL_FETCH_MISSING y las tiendas simuladas).
    mock.patch.object(prices, "fetch_missing", return_value=0),
]
REAL_FETCH_MISSING = prices.fetch_missing


def setUpModule():
    """Corta las lecturas de logros y trofeos de todo el módulo (NETWORK_PATCHES)."""
    for patcher in NETWORK_PATCHES:
        patcher.start()


def tearDownModule():
    """Deshace los parches de setUpModule."""
    for patcher in NETWORK_PATCHES:
        patcher.stop()


class SignupTests(TestCase):
    def test_signup_creates_user_with_profile_and_logs_in(self):
        response = self.client.post(
            reverse("signup"),
            {"username": "ana", "email": "Ana@example.com", "password1": "s3gura-clave-larga", "password2": "s3gura-clave-larga"},
        )
        # Lleva a Configurar NextPlay, con el perfil aún sin configurar.
        self.assertRedirects(response, reverse("setup"))
        user = User.objects.get(username="ana")
        self.assertEqual(user.email, "ana@example.com")
        self.assertTrue(user.profile.is_public)
        self.assertIsNone(user.profile.setup_done_at)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_signup_rejects_duplicate_email_ignoring_case(self):
        User.objects.create_user("ana", "ana@example.com", "x")
        response = self.client.post(
            reverse("signup"),
            {"username": "otra", "email": "ANA@example.com", "password1": "s3gura-clave-larga", "password2": "s3gura-clave-larga"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="otra").exists())

    def test_signup_texts_are_ours_and_speak_tu(self):
        response = self.client.get(reverse("signup"))
        for text in (
            "Es el de la dirección de tu perfil", "Para recuperar la contraseña si la olvidas", "Repite la contraseña",
            "<li>Al menos 8 caracteres.</li>", "<li>No puede parecerse a tu nombre de usuario ni a tu correo.</li>",
        ):
            self.assertContains(response, text)
        for text in ("Requerido.", "carácteres", "Su contraseña", "introduzca", "(confirmación)"):
            self.assertNotContains(response, text)
        response = self.client.post(
            reverse("signup"),
            {"username": "ana lópez", "email": "ana@example.com", "password1": "s3gura-clave-larga", "password2": "s3gura-clave-larga"},
        )
        self.assertContains(response, "Solo puede llevar letras, números y los signos @ . + - _ (sin espacios).")
        User.objects.create_user("Bea", "bea@example.com", "x")
        response = self.client.post(
            reverse("signup"),
            {"username": "bea", "email": "otra@example.com", "password1": "s3gura-clave-larga", "password2": "s3gura-clave-larga"},
        )
        self.assertContains(response, "Ese nombre de usuario ya lo tiene otra persona: prueba con otro.")

    def test_password_rules_speak_tu(self):
        user = User(username="anagamer", email="ana@example.com")
        with self.assertRaises(ValidationError) as caught:
            password_validation.validate_password("1234", user)
        self.assertEqual(caught.exception.messages, [
            "La contraseña es demasiado corta: tiene que tener al menos 8 caracteres.",
            "La contraseña no puede ser solo números.",
            "Esa contraseña es de las más usadas: elige otra.",
        ])
        with self.assertRaises(ValidationError) as caught:
            password_validation.validate_password("anagamer1", user)
        self.assertEqual(caught.exception.messages, ["La contraseña se parece demasiado a tu nombre de usuario."])
        self.assertEqual(password_validation.password_validators_help_texts(), [
            "Al menos 8 caracteres.",
            "No puede ser solo números.",
            "No puede ser de las más usadas, como «qwerty123» o «barcelona».",
            "No puede parecerse a tu nombre de usuario ni a tu correo.",
        ])
        password_validation.validate_password("s3gura-clave-larga", user)  # una buena pasa sin avisos

    def test_login_and_new_password_speak_tu(self):
        user = User.objects.create_user("ana", "ana@example.com", "s3gura-clave-larga")
        response = self.client.post(reverse("login"), {"username": "ana", "password": "otra"})
        self.assertContains(response, "El usuario o la contraseña no son correctos. Ojo con las mayúsculas, que cuentan.")
        self.assertNotContains(response, "introduzca")
        response = self.client.post(reverse("login"), {"username": "ana", "password": "s3gura-clave-larga"})
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        # La nueva de Recuperar contraseña, con el enlace del correo (el token cuenta con la última vez que entró).
        self.client.logout()
        user.refresh_from_db()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        url = reverse("password_reset_confirm", args=[uid, default_token_generator.make_token(user)])
        response = self.client.get(url, follow=True)
        self.assertContains(response, "Repite la nueva")
        self.assertContains(response, "<li>Al menos 8 caracteres.</li>")
        self.assertNotContains(response, "introduzca")
        response = self.client.post(
            response.redirect_chain[-1][0], {"new_password1": "otra-clave-larga", "new_password2": "otra-clave-larga"},
        )
        self.assertRedirects(response, reverse("password_reset_complete"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("otra-clave-larga"))


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("ana", "ana@example.com", "x")
        cls.other = User.objects.create_user("luis", "luis@example.com", "x")
        cls.playing = Game.objects.create(name="Hades", slug="hades")
        cls.done = Game.objects.create(name="Celeste", slug="celeste")
        LibraryEntry.objects.create(user=cls.owner, game=cls.playing, status=LibraryEntry.Status.PLAYING)
        LibraryEntry.objects.create(user=cls.owner, game=cls.done, status=LibraryEntry.Status.COMPLETED)

    def test_public_profile_shows_library_to_anonymous(self):
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Hades")
        self.assertContains(response, "Celeste")
        self.assertNotContains(response, "Editar perfil")

    def test_status_filter(self):
        response = self.client.get(reverse("profile", args=["ana"]), {"estado": "completed"})
        self.assertContains(response, "Celeste")
        self.assertNotContains(response, "Hades")

    def test_private_profile_is_hidden_from_others_but_not_owner(self):
        self.owner.profile.is_public = False
        self.owner.profile.save()
        url = reverse("profile", args=["ana"])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_edit_profile_only_changes_own_profile(self):
        self.client.force_login(self.other)
        self.client.post(reverse("edit_profile"), {"display_name": "Luis G.", "bio": "Hola", "is_public": "on"})
        self.other.profile.refresh_from_db()
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.other.profile.display_name, "Luis G.")
        self.assertEqual(self.owner.profile.display_name, "")

    def test_profile_stats_and_sort(self):
        # Las notas van en medias estrellas: 9 = 4,5 estrellas y 4 = 2 estrellas.
        LibraryEntry.objects.filter(game=self.done).update(rating=9, steam_playtime_minutes=600)
        LibraryEntry.objects.filter(game=self.playing).update(rating=4, steam_playtime_minutes=30)
        response = self.client.get(reverse("profile", args=["ana"]))
        stats = response.context["stats"]
        self.assertEqual((stats["games"], stats["completed"], stats["hours"]), (2, 1, 10))
        self.assertEqual(stats["average_rating"], 3.25)
        response = self.client.get(reverse("profile", args=["ana"]), {"orden": "nombre"})
        self.assertEqual([e.game.name for e in response.context["entries"]], ["Celeste", "Hades"])
        response = self.client.get(reverse("profile", args=["ana"]), {"orden": "horas"})
        self.assertEqual([e.game.name for e in response.context["entries"]], ["Celeste", "Hades"])

    def test_reviews_tab_lists_published_reviews_and_your_drafts(self):
        Review.objects.create(user=self.owner, game=self.done, text="Preciosa.", published_at=timezone.now())
        Review.objects.create(user=self.owner, game=self.playing, text="A medias.", is_draft=True)
        response = self.client.get(reverse("profile", args=["ana"]), {"vista": "resenas"})
        self.assertContains(response, "Preciosa.")
        self.assertEqual([review.game.name for review in response.context["reviews"]], ["Celeste"])
        self.assertEqual(response.context["stats"]["reviews"], 1)
        self.assertNotContains(response, "Tus borradores")
        self.client.force_login(self.owner)
        response = self.client.get(reverse("profile", args=["ana"]), {"vista": "resenas"})
        self.assertContains(response, "Tus borradores")
        self.assertEqual([draft.game.name for draft in response.context["drafts"]], ["Hades"])

    def test_edit_profile_requires_login(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('edit_profile')}")


class PasswordChangeTests(TestCase):
    """Cambiar la contraseña: páginas de NextPlay (no las del admin de Django) con los textos de tú, enlazadas desde
    la tarjeta Cuenta de Editar perfil; al cambiarla sigue la sesión de ese navegador y se cierran las demás."""

    def setUp(self):
        self.user = User.objects.create_user("ana", "ana@example.com", "vieja-clave-larga")
        self.client.force_login(self.user)

    def test_edit_profile_links_to_it(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, '<a href="#cuenta">Cuenta</a>')
        self.assertContains(response, f'<a class="btn" href="{reverse("password_change")}">Cambiar la contraseña</a>')
        self.assertContains(response, "<strong>ana@example.com</strong>")

    def test_own_page_in_tu(self):
        response = self.client.get(reverse("password_change"))
        self.assertTemplateUsed(response, "registration/password_change_form.html")
        self.assertContains(response, "<h1>Cambiar la contraseña</h1>")
        self.assertContains(response, "Contraseña actual")
        self.assertContains(response, "Repite la nueva")
        self.assertNotContains(response, "administración de Django")
        self.assertNotContains(response, "introduzca")
        response = self.client.post(
            reverse("password_change"),
            {"old_password": "otra", "new_password1": "nueva-clave-larga", "new_password2": "nueva-clave-larga"},
        )
        self.assertContains(response, "Esa no es tu contraseña actual. Vuelve a escribirla.")

    def test_changing_it_keeps_this_session_and_closes_the_others(self):
        other = Client()
        other.force_login(self.user)
        response = self.client.post(
            reverse("password_change"),
            {"old_password": "vieja-clave-larga", "new_password1": "nueva-clave-larga", "new_password2": "nueva-clave-larga"},
        )
        self.assertRedirects(response, reverse("password_change_done"))
        self.assertContains(self.client.get(reverse("password_change_done")), "<h1>Contraseña cambiada</h1>")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("nueva-clave-larga"))
        # Este navegador sigue dentro; el otro tiene que volver a entrar.
        url = reverse("edit_profile")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertRedirects(other.get(url), f"{reverse('login')}?next={url}")

    def test_needs_login(self):
        self.client.logout()
        url = reverse("password_change")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")


class VisibilityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.public = User.objects.create_user("ana", "ana@example.com", "x")
        cls.private = User.objects.create_user("luis", "luis@example.com", "x")
        cls.private.profile.is_public = False
        cls.private.profile.save()

    def test_visible_filter_says_the_same_as_visible_to(self):
        game = Game.objects.create(name="Hades", slug="hades")
        for user in (self.public, self.private):
            Review.objects.create(user=user, game=game, text="Bien.", published_at=timezone.now())
        for viewer in (AnonymousUser(), self.public, self.private):
            expected = {user.pk for user in User.objects.all() if user.profile.visible_to(viewer)}
            users = User.objects.filter(Profile.visible_filter(viewer, path=""))
            self.assertEqual(set(users.values_list("pk", flat=True)), expected)
            reviews = Review.objects.filter(Profile.visible_filter(viewer))
            self.assertEqual(set(reviews.values_list("user_id", flat=True)), expected)
        # El dueño del perfil privado se ve a sí mismo; los demás, solo el público.
        self.assertEqual(expected, {self.public.pk, self.private.pk})


def openid_params(steam_id="76561197960287930", state="abc"):
    """Respuesta de OpenID de Steam tal como llega a la URL de vuelta."""
    return {
        "state": state,
        "openid.ns": steam.OPENID_NS,
        "openid.mode": "id_res",
        "openid.op_endpoint": steam.OPENID_URL,
        "openid.claimed_id": f"https://steamcommunity.com/openid/id/{steam_id}",
        "openid.identity": f"https://steamcommunity.com/openid/id/{steam_id}",
        "openid.return_to": f"http://testserver{reverse('steam_callback')}?state={state}",
        "openid.response_nonce": "2026-10-17T10:00:00Zxyz",
        "openid.assoc_handle": "1234567890",
        "openid.signed": "signed,op_endpoint,claimed_id,identity,return_to,response_nonce,assoc_handle",
        "openid.sig": "abc=",
    }


@override_settings(STEAM_API_KEY="key")
class SteamLinkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")

    def setUp(self):
        self.client.force_login(self.user)
        # Al vincular se trae también la lista de deseos: aquí, vacía (sin llamar a Steam).
        patcher = mock.patch.object(steam, "wishlist", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start_login(self):
        """Pulsa «Vincular Steam» y devuelve el código anti-CSRF que se guardó en la sesión."""
        response = self.client.post(reverse("steam_link"))
        self.assertTrue(response["Location"].startswith(steam.OPENID_URL))
        return self.client.session["steam_openid_state"]

    @mock.patch.object(
        steam, "import_library", return_value={"added": 3, "updated": 0, "unmatched": 1, "private": []}
    )
    @mock.patch.object(
        steam, "player_summary",
        return_value={"persona": "Gabe", "avatar": "https://a/x.jpg", "profile_url": "https://s/gabe"},
    )
    @mock.patch("accounts.steam.requests.post")
    def test_callback_links_account_and_imports(self, post, summary, import_library):
        post.return_value = mock.Mock(text="ns:http://specs.openid.net/auth/2.0\nis_valid:true\n")
        state = self.start_login()
        response = self.client.get(reverse("steam_callback"), openid_params(state=state))
        self.assertRedirects(response, reverse("profile", args=["ana"]))
        account = self.user.steam_accounts.get()
        self.assertEqual((account.steam_id, account.persona), ("76561197960287930", "Gabe"))
        self.assertEqual(post.call_args.kwargs["data"]["openid.mode"], "check_authentication")
        import_library.assert_called_once()

    @mock.patch.object(steam, "import_library", return_value={"added": 1, "updated": 0, "unmatched": 0, "private": []})
    @mock.patch.object(steam, "player_summary", return_value={})
    @mock.patch("accounts.steam.requests.post")
    def test_callback_goes_back_to_where_linking_started(self, post, summary, import_library):
        post.return_value = mock.Mock(text="is_valid:true\n")
        self.client.post(reverse("steam_link"), {"next": reverse("setup_games")})
        state = self.client.session["steam_openid_state"]
        response = self.client.get(reverse("steam_callback"), openid_params(state=state))
        self.assertRedirects(response, reverse("setup_games"), fetch_redirect_response=False)
        self.assertNotIn("linking_next", self.client.session)

    @mock.patch.object(steam, "import_library", return_value={"added": 0, "updated": 0, "unmatched": 0, "private": []})
    @mock.patch.object(steam, "player_summary", return_value={})
    @mock.patch("accounts.steam.requests.post")
    def test_a_second_account_is_added_next_to_the_first(self, post, summary, import_library):
        SteamAccount.objects.create(user=self.user, steam_id="76561190000000001", persona="Principal")
        post.return_value = mock.Mock(text="is_valid:true\n")
        state = self.start_login()
        self.client.get(reverse("steam_callback"), openid_params(state=state))
        self.assertEqual(
            list(self.user.steam_accounts.values_list("steam_id", flat=True)),
            ["76561190000000001", "76561197960287930"],
        )
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Principal")
        self.assertContains(response, "76561197960287930")

    @mock.patch("accounts.steam.requests.post")
    def test_linking_an_account_already_linked_only_warns(self, post):
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287930", persona="Gabe")
        post.return_value = mock.Mock(text="is_valid:true\n")
        state = self.start_login()
        response = self.client.get(reverse("steam_callback"), openid_params(state=state), follow=True)
        self.assertContains(response, "ya estaba vinculada")
        self.assertEqual(self.user.steam_accounts.count(), 1)

    def test_no_more_than_the_maximum_accounts(self):
        for n in range(SteamAccount.MAX_PER_USER):
            SteamAccount.objects.create(user=self.user, steam_id=f"7656119000000000{n}")
        response = self.client.post(reverse("steam_link"))
        self.assertRedirects(response, reverse("edit_profile"))
        self.assertNotIn("steam_openid_state", self.client.session)

    @mock.patch("accounts.steam.requests.post")
    def test_callback_rejects_what_steam_does_not_confirm(self, post):
        post.return_value = mock.Mock(text="ns:http://specs.openid.net/auth/2.0\nis_valid:false\n")
        state = self.start_login()
        self.client.get(reverse("steam_callback"), openid_params(state=state))
        self.assertFalse(SteamAccount.objects.exists())

    @mock.patch("accounts.steam.requests.post")
    def test_callback_rejects_wrong_state_and_foreign_return_to(self, post):
        self.start_login()
        self.client.get(reverse("steam_callback"), openid_params(state="otro"))
        state = self.start_login()
        self.client.get(
            reverse("steam_callback"), {**openid_params(state=state), "openid.return_to": "https://evil.example/"}
        )
        post.assert_not_called()
        self.assertFalse(SteamAccount.objects.exists())

    @mock.patch("accounts.steam.requests.post")
    def test_steam_account_cannot_be_linked_to_two_users(self, post):
        other = User.objects.create_user("luis", "luis@example.com", "x")
        SteamAccount.objects.create(user=other, steam_id="76561197960287930")
        post.return_value = mock.Mock(text="is_valid:true\n")
        state = self.start_login()
        self.client.get(reverse("steam_callback"), openid_params(state=state))
        self.assertFalse(self.user.steam_accounts.exists())
        self.assertEqual(SteamAccount.objects.get().user, other)

    def test_unlink_one_account_keeps_the_rest_and_the_games(self):
        game = Game.objects.create(name="Portal 2", slug="portal-2")
        LibraryEntry.objects.create(user=self.user, game=game, steam_playtime_minutes=120)
        first = SteamAccount.objects.create(user=self.user, steam_id="76561190000000001")
        second = SteamAccount.objects.create(user=self.user, steam_id="76561190000000002")
        self.client.post(reverse("steam_unlink", args=[first.id]))
        self.assertEqual(list(self.user.steam_accounts.all()), [second])
        self.assertTrue(LibraryEntry.objects.filter(user=self.user).exists())

    def test_cannot_unlink_someone_elses_account(self):
        other = User.objects.create_user("luis", "luis@example.com", "x")
        account = SteamAccount.objects.create(user=other, steam_id="76561190000000001")
        self.assertEqual(self.client.post(reverse("steam_unlink", args=[account.id])).status_code, 404)
        self.assertTrue(SteamAccount.objects.filter(pk=account.pk).exists())


@override_settings(STEAM_API_KEY="key", IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class SteamImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.account = SteamAccount.objects.create(user=cls.user, steam_id="76561197960287930", persona="Ana")
        cls.portal = Game.objects.create(name="Portal 2", slug="portal-2", steam_app_id=620)
        cls.hades = Game.objects.create(name="Hades", slug="hades", steam_app_id=1145360)
        cls.celeste = Game.objects.create(name="Celeste", slug="celeste", steam_app_id_override=504230)

    def owned(self, *games):
        """Simula la lista de juegos que devuelve Steam (la misma para todas las cuentas)."""
        return mock.patch.object(steam, "owned_games", return_value=list(games))

    def owned_by_account(self, games_by_steam_id):
        """Simula Steam con una lista de juegos distinta por SteamID; una lista None es una cuenta privada."""
        def fake(steam_id):
            """Devuelve los juegos de esa cuenta o lanza SteamPrivateError si es privada."""
            games = games_by_steam_id[steam_id]
            if games is None:
                raise steam.SteamPrivateError("privada")
            return games
        return mock.patch.object(steam, "owned_games", side_effect=fake)

    def test_imports_played_games_with_status_by_recency(self):
        now = int(time.time())
        with self.owned(
            {"appid": 620, "playtime_forever": 900, "rtime_last_played": now - 400 * 86400},
            {"appid": 1145360, "playtime_forever": 60, "rtime_last_played": now - 86400},
            {"appid": 504230, "playtime_forever": 0},
            {"appid": 999999, "playtime_forever": 5},
        ):
            result = steam.import_library(self.user)
        self.assertEqual(result, {"added": 2, "updated": 0, "unmatched": 1, "private": [], "achievements": 0})
        entries = {e.game: e for e in LibraryEntry.objects.filter(user=self.user)}
        self.assertEqual(entries[self.portal].status, LibraryEntry.Status.PLAYED)
        self.assertEqual([(item["key"], item["hours"]) for item in entries[self.portal].hours_by_platform], [("steam", 15.0)])
        self.assertEqual(entries[self.hades].status, LibraryEntry.Status.PLAYING)
        self.assertNotIn(self.celeste, entries)
        self.account.refresh_from_db()
        self.assertIsNotNone(self.account.synced_at)
        # Lo de Steam se juega en el PC: rellena la plataforma de las reseñas.
        self.assertEqual(ImportedTitle.objects.get(title__external_id="620").platforms, ["PC (Microsoft Windows)"])

    def test_hours_add_up_across_accounts(self):
        second = SteamAccount.objects.create(user=self.user, steam_id="76561190000000002")
        now = int(time.time())
        with self.owned_by_account({
            self.account.steam_id: [{"appid": 620, "playtime_forever": 600, "rtime_last_played": now - 400 * 86400}],
            second.steam_id: [
                {"appid": 620, "playtime_forever": 300, "rtime_last_played": now - 86400},
                {"appid": 1145360, "playtime_forever": 60},
            ],
        }):
            result = steam.import_library(self.user)
        self.assertEqual((result["added"], result["unmatched"]), (2, 0))
        portal = LibraryEntry.objects.get(user=self.user, game=self.portal)
        self.assertEqual(portal.steam_playtime_minutes, 900)
        # La partida más reciente es la de la segunda cuenta, de ayer: entra como «Jugando».
        self.assertEqual(portal.status, LibraryEntry.Status.PLAYING)

    def test_linking_another_account_is_not_a_session(self):
        now = int(time.time())
        with self.owned_by_account({self.account.steam_id: [
            {"appid": 620, "playtime_forever": 600, "rtime_last_played": now - 3 * 86400},
            {"appid": 1145360, "playtime_forever": 0},
        ]}):
            steam.import_library(self.user, include_unplayed=True)
        second = SteamAccount.objects.create(user=self.user, steam_id="76561190000000002")
        with self.owned_by_account({
            self.account.steam_id: [
                {"appid": 620, "playtime_forever": 630, "rtime_last_played": now - 3600},
                {"appid": 1145360, "playtime_forever": 0},
            ],
            second.steam_id: [{"appid": 620, "playtime_forever": 326}, {"appid": 1145360, "playtime_forever": 2150}],
        }):
            steam.import_library(self.user)
        # Lo que trae la cuenta nueva es de antes: de Portal 2 solo cuentan los 30 min jugados en la primera, y de
        # Hades, que en la primera estaba sin abrir, nada.
        self.assertEqual(list(PlaySession.objects.values_list("game", "minutes")), [(self.portal.pk, 30)])
        hours = dict(LibraryEntry.objects.filter(user=self.user).values_list("game", "steam_playtime_minutes"))
        self.assertEqual(hours, {self.portal.pk: 956, self.hades.pk: 2150})
        # En la siguiente importación la segunda cuenta ya no es nueva: lo que suba en ella sí es una sesión.
        with self.owned_by_account({
            self.account.steam_id: [{"appid": 620, "playtime_forever": 630, "rtime_last_played": now - 3600}],
            second.steam_id: [{"appid": 620, "playtime_forever": 326}, {"appid": 1145360, "playtime_forever": 2210}],
        }):
            steam.import_library(self.user)
        self.assertEqual(PlaySession.objects.get(game=self.hades).minutes, 60)

    def test_private_accounts_are_skipped_and_reported(self):
        second = SteamAccount.objects.create(user=self.user, steam_id="76561190000000002", persona="Secreta")
        with self.owned_by_account({
            self.account.steam_id: [{"appid": 620, "playtime_forever": 60}],
            second.steam_id: None,
        }):
            result = steam.import_library(self.user)
        self.assertEqual((result["added"], result["private"]), (1, ["Secreta"]))
        second.refresh_from_db()
        self.assertIsNone(second.synced_at)

    def test_unplayed_games_go_to_backlog_when_asked(self):
        with self.owned({"appid": 504230, "playtime_forever": 0}):
            steam.import_library(self.user, include_unplayed=True)
        self.assertEqual(LibraryEntry.objects.get(user=self.user).status, LibraryEntry.Status.BACKLOG)

    def test_reimport_keeps_status_and_updates_hours(self):
        LibraryEntry.objects.create(user=self.user, game=self.portal, status=LibraryEntry.Status.COMPLETED, rating=5)
        with self.owned({"appid": 620, "playtime_forever": 120}):
            result = steam.import_library(self.user)
        self.assertEqual(result, {"added": 0, "updated": 1, "unmatched": 0, "private": [], "achievements": 0})
        entry = LibraryEntry.objects.get(user=self.user)
        self.assertEqual((entry.status, entry.rating, entry.steam_playtime_minutes), ("completed", 5, 120))

    def wishes(self, *app_ids):
        """Simula la lista de deseos de Steam de todas las cuentas con esos IDs, en ese orden (sin ninguno: vacía o privada)."""
        items = [{"appid": app_id, "priority": n, "date_added": 1700000000 + n} for n, app_id in enumerate(app_ids, 1)]
        return mock.patch.object(steam, "wishlist", return_value=items or None)

    def test_wishlist_comes_to_lo_quiero_without_the_games_you_own(self):
        LibraryEntry.objects.create(user=self.user, game=self.portal)
        knight = Game.objects.create(name="Hollow Knight", slug="hollow-knight", steam_app_id=367520)
        manual = WishlistItem.objects.create(user=self.user, game=knight, target_price=Decimal("5"))
        items = [
            {"appid": 620, "priority": 1, "date_added": 1700000000},
            {"appid": 1145360, "priority": 2, "date_added": 1710000000},
            {"appid": 504230, "priority": 0, "date_added": 1720000000},
            {"appid": 367520, "priority": 3, "date_added": 1690000000},
            {"appid": 999999, "priority": 4, "date_added": 1690000000},
        ]
        with mock.patch.object(steam, "wishlist", return_value=items):
            result = steam.import_wishlist(self.user)
        self.assertEqual(
            (result["total"], [item.game for item in result["added"]], result["owned"], result["unmatched"]),
            (5, [self.hades, self.celeste], 1, 1),
        )
        hades = WishlistItem.objects.get(game=self.hades)
        self.assertEqual((hades.from_steam, hades.steam_priority, hades.steam_added_at.year), (True, 2, 2024))
        self.assertIsNone(WishlistItem.objects.get(game=self.celeste).steam_priority)  # sin ordenar en Steam
        # El que ya tenía en «Lo quiero» solo apunta su puesto en Steam y sigue siendo suyo.
        manual.refresh_from_db()
        self.assertEqual((manual.from_steam, manual.steam_priority, manual.target_price), (False, 3, Decimal("5")))
        self.assertFalse(WishlistItem.objects.filter(game=self.portal).exists())

    def test_wishlist_follows_steam_and_remembers_what_you_removed(self):
        knight = Game.objects.create(name="Hollow Knight", slug="hollow-knight", steam_app_id=367520)
        WishlistItem.objects.create(user=self.user, game=knight)  # puesto a mano en NextPlay

        def run(*app_ids):
            """Importa la lista de deseos con esos juegos en Steam (con el usuario recién leído, como en cada petición)."""
            with self.wishes(*app_ids):
                return steam.import_wishlist(User.objects.get(pk=self.user.pk))

        run(1145360, 504230, 367520)
        self.assertEqual(WishlistItem.objects.filter(user=self.user).count(), 3)
        # Quitar aquí uno que está en Steam lo apunta para no volver a traerlo.
        self.client.force_login(self.user)
        self.client.post(reverse("library:wish_toggle", args=[self.hades.id]))
        self.assertEqual(Profile.objects.get(user=self.user).steam_wishlist_skip, [self.hades.pk])
        result = run(1145360, 504230, 367520)
        self.assertEqual((len(result["added"]), result["skipped"]), (0, 1))
        # Lo que deja de estar en Steam se va si vino de Steam; lo puesto a mano se queda.
        result = run(1145360)
        self.assertEqual(result["removed"], 1)
        self.assertEqual(list(WishlistItem.objects.values_list("game__slug", flat=True)), ["hollow-knight"])
        self.assertFalse(WishlistItem.objects.get(game=knight).on_steam)
        # Una lista privada o vacía no quita nada.
        run(1145360, 504230)
        result = run()
        self.assertEqual((result["unreadable"], result["removed"]), (["Ana"], 0))
        self.assertTrue(WishlistItem.objects.filter(game=self.celeste).exists())
        # Si lo vuelve a añadir él, se olvida que lo quitó.
        self.client.post(reverse("library:wish_toggle", args=[self.hades.id]))
        self.assertEqual(Profile.objects.get(user=self.user).steam_wishlist_skip, [])

    @override_settings(ITAD_API_KEY="")
    def test_sync_button_reports_the_wishlist_with_todays_deals(self):
        Game.objects.filter(pk=self.hades.pk).update(historical_low=Decimal("12.49"))
        prices = [
            (self.hades, 61, "Steam", "12.49", 50), (self.celeste, 61, "Steam", "19.99", 0), (self.celeste, 35, "GOG", "14.99", 25),
        ]
        for game, shop_id, shop, price, cut in prices:
            GamePrice.objects.create(
                game=game, shop_id=shop_id, shop_name=shop, price=Decimal(price), regular_price=Decimal("24.99"),
                currency="EUR", cut=cut, url="https://itad.link/x",
            )
        # La eShop de Nintendo no es una tienda de PC: no cuenta como «más barato fuera de Steam».
        GamePrice.objects.create(
            game=self.hades, source=GamePrice.Source.NINTENDO, shop_id=GamePrice.NINTENDO_SHOP_ID,
            shop_name="Nintendo eShop", price=Decimal("11.99"), regular_price=Decimal("24.99"), currency="EUR", cut=52,
            url="https://ec.nintendo.com/ES/es/titles/70010000033132",
        )
        self.client.force_login(self.user)
        with self.owned({"appid": 620, "playtime_forever": 60}), self.wishes(1145360, 504230, 999999):
            response = self.client.post(reverse("steam_import"), follow=True)
        self.assertContains(
            response,
            "Lista de deseos de Steam: 3 juegos (2 nuevos en «Lo quiero», 1 que no está en el catálogo). "
            "Hoy, 1 está en su mínimo histórico y 1 es más barato fuera de Steam.",
        )
        response = self.client.get(reverse("library:wishlist"), {"orden": "steam"})
        self.assertEqual([row["wish"].game for row in response.context["rows"]], [self.hades, self.celeste])

    def test_wishlist_can_be_turned_off_and_removed_games_brought_back(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("edit_profile")), "También trae tu lista de deseos de Steam")
        self.client.post(reverse("steam_wishlist"), {"steam_wishlist": "0"})
        profile = Profile.objects.get(user=self.user)
        self.assertFalse(profile.steam_wishlist)
        with self.owned(), mock.patch.object(steam, "wishlist") as wishlist:
            self.client.post(reverse("steam_import"))
        wishlist.assert_not_called()
        profile.steam_wishlist, profile.steam_wishlist_skip = True, [self.hades.pk]
        profile.save()
        self.assertContains(self.client.get(reverse("edit_profile")), "1 juego que quitaste a mano no se vuelve a traer")
        self.client.post(reverse("steam_wishlist"), {"restore": "1"})
        self.assertEqual(Profile.objects.get(user=self.user).steam_wishlist_skip, [])

    def test_minutes_on_steam_deck_are_kept_apart(self):
        with self.owned(
            {"appid": 620, "playtime_forever": 900, "playtime_deck_forever": 600},
            {"appid": 1145360, "playtime_forever": 60},
        ):
            steam.import_library(self.user)
        deck = dict(ImportedTitle.objects.values_list("title__external_id", "deck_minutes"))
        self.assertEqual(deck, {"620": 600, "1145360": 0})

    def test_reimport_reminds_to_update_an_outdated_review(self):
        LibraryEntry.objects.create(user=self.user, game=self.portal, steam_playtime_minutes=60)
        review = Review.objects.create(
            user=self.user, game=self.portal, text="Corto.", hours=Decimal("1"), hours_sources="steam",
            published_at=timezone.now(),
        )
        with self.owned({"appid": 620, "playtime_forever": 25 * 60}):
            steam.import_library(self.user)
        notice = Notification.objects.get(user=self.user, kind=Notification.Kind.REVIEW_UPDATE)
        self.assertEqual(notice.text, "Llevas 24 h más en Portal 2 que cuando escribiste tu reseña: ¿la actualizas?")
        self.assertEqual(notice.url, reverse("library:review_edit", args=[review.pk]))

    @override_settings(IGDB_CLIENT_ID="id", IGDB_CLIENT_SECRET="secret")
    def test_unknown_games_are_looked_up_in_igdb(self):
        payload = [{"id": 72, "name": "Portal", "slug": "portal", "external_games": [
            {"uid": "400", "name": "Portal", "external_game_source": 1}]}]
        with self.owned({"appid": 400, "playtime_forever": 30}), mock.patch(
            "games.igdb.IGDBClient.games_by_steam_ids", return_value=(payload, {400: 72})
        ):
            result = steam.import_library(self.user)
        self.assertEqual(result["added"], 1)
        self.assertEqual(LibraryEntry.objects.get(user=self.user).game.igdb_id, 72)

    def test_private_steam_profile_shows_a_hint(self):
        self.client.force_login(self.user)
        with mock.patch.object(steam, "_api", return_value={}):
            response = self.client.post(reverse("steam_import"), follow=True)
        self.assertContains(response, "Detalles del juego")

    def test_sync_button_asks_prices_of_library_games_never_searched(self):
        Game.objects.filter(pk=self.hades.pk).update(prices_updated_at=timezone.now())
        self.client.force_login(self.user)
        with self.owned({"appid": 620, "playtime_forever": 60}, {"appid": 1145360, "playtime_forever": 60}), \
                self.wishes(), mock.patch.object(steam, "refresh_account"), \
                mock.patch.object(prices, "fetch_missing", return_value=1) as fetch:
            self.client.post(reverse("steam_import"))
        # Hades ya tenía sus precios buscados: solo se piden los de Portal 2.
        fetch.assert_called_once()
        self.assertEqual(list(fetch.call_args.args[0]), [self.portal])

    @override_settings(ITAD_API_KEY="key")
    def test_import_works_even_if_isthereanydeal_does_not_answer(self):
        Game.objects.filter(pk=self.portal.pk).update(store_ids={"steam": [620]})
        self.client.force_login(self.user)
        with self.owned({"appid": 620, "playtime_forever": 60}), self.wishes(), \
                mock.patch.object(steam, "refresh_account"), mock.patch.object(prices, "fetch_missing", REAL_FETCH_MISSING), \
                mock.patch("games.prices.requests.post", side_effect=prices.requests.ConnectionError("caído")), \
                self.assertLogs("games.prices", "ERROR"):
            response = self.client.post(reverse("steam_import"), follow=True)
        self.assertContains(response, "Steam: 1 juego añadido")
        self.assertTrue(LibraryEntry.objects.filter(user=self.user, game=self.portal).exists())
        # Sigue sin buscar: se pedirán en la próxima importación, al abrir su ficha o por la noche.
        self.assertIsNone(Game.objects.get(pk=self.portal.pk).prices_updated_at)


@override_settings(STEAM_API_KEY="")
class SteamWithoutKeyTests(TestCase):
    def sync(self, **extra):
        """Intenta sincronizar Steam sin clave con una usuaria que tiene una cuenta vinculada."""
        user = User.objects.create_user("ana", "ana@example.com", "x", **extra)
        SteamAccount.objects.create(user=user, steam_id="76561197960287930")
        self.client.force_login(user)
        return self.client.post(reverse("steam_import"), follow=True)

    def test_import_without_api_key_says_so_without_technical_names(self):
        response = self.sync()
        self.assertContains(response, "Ahora mismo no se pueden importar los juegos de Steam")
        self.assertNotContains(response, "STEAM_API_KEY")
        self.assertNotContains(response, "Sincronizar Steam")

    def test_staff_also_reads_what_is_missing(self):
        self.assertContains(self.sync(is_staff=True), "Falta STEAM_API_KEY en el archivo .env.")


NPSSO = "a" * 64


def psn_title(name, duration, days_ago=400, category="ps4_game", title_id=None):
    """Juego tal como lo devuelve la lista de juegos jugados de PSN, con su ID si se da; la primera partida fue 30 días
    antes de la última."""
    played = timezone.now() - timedelta(days=days_ago)
    return {
        "name": name, "localizedName": name, "category": category,
        "playDuration": duration, "lastPlayedDateTime": played.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "firstPlayedDateTime": (played - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        **({"titleId": title_id} if title_id else {}),
    }


class PSNHelpersTests(TestCase):
    def test_clean_npsso_accepts_code_or_sony_json(self):
        self.assertEqual(psn.clean_npsso(f"  {NPSSO} "), NPSSO)
        self.assertEqual(psn.clean_npsso(f'{{"npsso":"{NPSSO}"}}'), NPSSO)
        self.assertIsNone(psn.clean_npsso("corto"))
        self.assertIsNone(psn.clean_npsso('{"npsso": 5'))

    def test_duration_minutes(self):
        self.assertEqual(psn.duration_minutes("PT228H56M33S"), 228 * 60 + 57)
        self.assertEqual(psn.duration_minutes("P1DT2H"), 26 * 60)
        self.assertEqual(psn.duration_minutes("PT45M"), 45)
        self.assertEqual(psn.duration_minutes(""), 0)

    def test_clean_name_drops_marks_and_platform_suffixes(self):
        self.assertEqual(psn.clean_name("Marvel's Spider-Man™"), "Marvel's Spider-Man")
        self.assertEqual(psn.clean_name("God of War Ragnarök PS4 & PS5"), "God of War Ragnarök")
        self.assertEqual(psn.clean_name("Hades (PS5)"), "Hades")
        self.assertEqual(psn.clean_name("Death Stranding - PS5 Edition"), "Death Stranding")
        self.assertEqual(psn.clean_name("Persona 5"), "Persona 5")

    def test_access_token_needs_the_authorization_code(self):
        with mock.patch("accounts.psn.requests.get", return_value=mock.Mock(headers={"Location": "x://redirect?error=login_required"})):
            with self.assertRaises(psn.PSNAuthError):
                psn.access_token(NPSSO)
        with mock.patch("accounts.psn.requests.get", return_value=mock.Mock(headers={"Location": "x://redirect?code=v3.ABC"})), \
                mock.patch("accounts.psn.requests.post", return_value=mock.Mock(json=lambda: {"access_token": "tok"})) as post:
            self.assertEqual(psn.access_token(NPSSO), "tok")
        self.assertEqual(post.call_args.kwargs["data"]["code"], "v3.ABC")


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class PSNImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.gow = Game.objects.create(name="God of War Ragnarök", slug="god-of-war-ragnarok")

    def fake_psn(self, titles, account_id="111", online_id="AnaPSN"):
        """Simula Sony: token, perfil y lista de juegos jugados."""
        return mock.patch.multiple(
            psn,
            access_token=mock.Mock(return_value="tok"),
            profile=mock.Mock(return_value={"account_id": account_id, "online_id": online_id, "avatar": ""}),
            played_games=mock.Mock(return_value=titles),
        )

    def test_import_links_account_and_adds_games_with_hours(self):
        with self.fake_psn([
            psn_title("Hades (PS5)", "PT10H", days_ago=2, category="ps5_native_game"),
            psn_title("Hades", "PT5H30M"),
            psn_title("God of War Ragnarök PS4 & PS5", "PT40H"),
            psn_title("Juego Desconocido", "PT1H"),
        ]):
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual((result["added"], result["updated"], result["unmatched"]), (2, 0, 1))
        self.assertEqual(self.user.psn_account.online_id, "AnaPSN")
        hades = LibraryEntry.objects.get(user=self.user, game=self.hades)
        # Las versiones de PS4 y PS5 se suman y la partida reciente lo deja como «Jugando».
        self.assertEqual((hades.psn_playtime_minutes, hades.status), (930, LibraryEntry.Status.PLAYING))
        self.assertEqual(LibraryEntry.objects.get(game=self.gow).status, LibraryEntry.Status.PLAYED)
        # Se guardan las dos plataformas y la primera partida más antigua, para rellenar las reseñas.
        imported = ImportedTitle.objects.get(user=self.user, title__game=self.hades)
        self.assertEqual(imported.platforms, ["PlayStation 4", "PlayStation 5"])
        self.assertEqual(imported.first_played.date(), (timezone.now() - timedelta(days=430)).date())

    def test_hours_add_up_with_steam_and_status_is_kept(self):
        LibraryEntry.objects.create(
            user=self.user, game=self.hades, status=LibraryEntry.Status.COMPLETED, steam_playtime_minutes=120
        )
        with self.fake_psn([psn_title("Hades", "PT3H")]):
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual(result["updated"], 1)
        entry = LibraryEntry.objects.get(user=self.user, game=self.hades)
        self.assertEqual((entry.status, entry.playtime_minutes, entry.playtime_hours), ("completed", 300, 5.0))

    def test_psn_account_of_another_user_is_rejected(self):
        other = User.objects.create_user("luis", "luis@example.com", "x")
        PSNAccount.objects.create(user=other, account_id="111")
        with self.fake_psn([psn_title("Hades", "PT3H")]), self.assertRaises(ValueError):
            psn.import_library(self.user, NPSSO)
        self.assertFalse(LibraryEntry.objects.filter(user=self.user).exists())

    def test_sync_view_reports_result_and_never_stores_the_code(self):
        self.client.force_login(self.user)
        with self.fake_psn([psn_title("Hades", "PT3H")]):
            response = self.client.post(reverse("psn_sync"), {"npsso": NPSSO}, follow=True)
        self.assertContains(response, "PlayStation (AnaPSN): 1 juego añadido")
        self.assertContains(response, "AnaPSN")
        stored = [str(v) for v in PSNAccount.objects.values().get().values()]
        self.assertNotIn(NPSSO, stored)

    def test_sync_view_asks_prices_of_the_new_games(self):
        self.client.force_login(self.user)
        with self.fake_psn([psn_title("Hades", "PT3H")]), mock.patch.object(prices, "fetch_missing") as fetch:
            self.client.post(reverse("psn_sync"), {"npsso": NPSSO})
        self.assertEqual(list(fetch.call_args.args[0]), [self.hades])

    def test_sync_view_rejects_bad_or_expired_codes(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("psn_sync"), {"npsso": "nope"}, follow=True)
        self.assertContains(response, "no parece un código NPSSO")
        with mock.patch.object(psn, "access_token", side_effect=psn.PSNAuthError("x")):
            response = self.client.post(reverse("psn_sync"), {"npsso": NPSSO}, follow=True)
        self.assertContains(response, "puede haber caducado")
        self.assertFalse(PSNAccount.objects.exists())

    def test_unlink_keeps_games(self):
        PSNAccount.objects.create(user=self.user, account_id="111")
        LibraryEntry.objects.create(user=self.user, game=self.hades, psn_playtime_minutes=60)
        self.client.force_login(self.user)
        self.client.post(reverse("psn_unlink"))
        self.assertFalse(PSNAccount.objects.exists())
        self.assertTrue(LibraryEntry.objects.filter(user=self.user).exists())


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class ImportStatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.game = Game.objects.create(name="Sifu", slug="sifu")
        cls.cod = Game.objects.create(name="Call of Duty", slug="call-of-duty")

    def test_backlog_game_with_hours_from_psn_becomes_played(self):
        LibraryEntry.objects.create(user=self.user, game=self.game, status=LibraryEntry.Status.BACKLOG, steam_playtime_minutes=0)
        with mock.patch.multiple(
            psn, access_token=mock.Mock(return_value="tok"),
            profile=mock.Mock(return_value={"account_id": "1", "online_id": "a", "avatar": ""}),
            played_games=mock.Mock(return_value=[psn_title("Sifu", "PT7H")]),
        ):
            psn.import_library(self.user, NPSSO)
        self.assertEqual(LibraryEntry.objects.get(user=self.user).status, LibraryEntry.Status.PLAYED)

    def test_user_status_is_kept_when_it_is_not_backlog(self):
        entry = LibraryEntry.objects.create(user=self.user, game=self.game, status=LibraryEntry.Status.DROPPED)
        self.assertTrue(entry.update_import("steam", 90, None))
        entry.refresh_from_db()
        self.assertEqual((entry.status, entry.steam_playtime_minutes), (LibraryEntry.Status.DROPPED, 90))
        self.assertFalse(entry.update_import("steam", 90, None))

    def test_call_of_duty_launcher_is_not_matched(self):
        with mock.patch.multiple(
            psn, access_token=mock.Mock(return_value="tok"),
            profile=mock.Mock(return_value={"account_id": "1", "online_id": "a", "avatar": ""}),
            played_games=mock.Mock(return_value=[psn_title("Call of Duty®", "PT5H")]),
        ):
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual((result["added"], result["unmatched"]), (0, 1))


class PlatformAccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")

    def setUp(self):
        self.client.force_login(self.user)

    def add(self, platform, handle):
        """Envía el formulario de otras plataformas y sigue la redirección."""
        return self.client.post(reverse("platform_add"), {"platform": platform, "handle": handle}, follow=True)

    def test_add_and_show_on_profile(self):
        self.add("battlenet", "Ana#1234")
        self.add("gog", "ana_gamer")
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Ana#1234")
        self.assertContains(response, "https://www.gog.com/u/ana_gamer")

    def test_switch_code_is_normalized(self):
        self.add("nintendo", "1234 5678 9012")
        self.assertEqual(PlatformAccount.objects.get().handle, "SW-1234-5678-9012")

    def test_invalid_formats_are_rejected(self):
        for platform, handle in [
            ("nintendo", "SW-12"), ("battlenet", "Ana"), ("xbox", "este gamertag es larguísimo"), ("gog", "con espacios"),
        ]:
            response = self.add(platform, handle)
            self.assertContains(response, "no válido")
        self.assertFalse(PlatformAccount.objects.exists())

    def test_one_account_per_platform_is_replaced(self):
        self.add("xbox", "AnaPlays")
        self.add("xbox", "AnaPlays#42")
        self.assertEqual(list(PlatformAccount.objects.values_list("handle", flat=True)), ["AnaPlays#42"])

    def test_remove_only_own_account(self):
        other = User.objects.create_user("luis", "luis@example.com", "x")
        PlatformAccount.objects.create(user=other, platform="epic", handle="Luis")
        PlatformAccount.objects.create(user=self.user, platform="epic", handle="Ana")
        self.client.post(reverse("platform_remove", args=["epic"]))
        self.assertEqual(list(PlatformAccount.objects.values_list("handle", flat=True)), ["Luis"])


def fake_response(status=200, data=None, text=""):
    """Respuesta de requests simulada con su código, su JSON y su texto."""
    response = mock.Mock(status_code=status, text=text or json.dumps(data or {}))
    response.json.return_value = data or {}
    response.raise_for_status = mock.Mock()
    return response


@override_settings(XBOX_CLIENT_ID="cid", XBOX_CLIENT_SECRET="secret", IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class XboxTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.halo = Game.objects.create(name="Halo Infinite", slug="halo-infinite")
        cls.forza = Game.objects.create(name="Forza Horizon 5", slug="forza-horizon-5")

    def setUp(self):
        self.client.force_login(self.user)

    def test_tokens_chain_microsoft_user_and_xsts(self):
        responses = [
            fake_response(data={"access_token": "ms"}),
            fake_response(data={"Token": "user"}),
            fake_response(data={"Token": "xsts", "DisplayClaims": {"xui": [{"uhs": "123", "xid": "2535", "gtg": "AnaGT"}]}}),
        ]
        with mock.patch("accounts.xbox.requests.post", side_effect=responses) as post:
            data = xbox.xbox_tokens("code", "http://testserver/vuelta/")
        self.assertEqual(data, {"xuid": "2535", "gamertag": "AnaGT", "auth": "XBL3.0 x=123;xsts"})
        self.assertEqual(post.call_args_list[1].kwargs["json"]["Properties"]["RpsTicket"], "d=ms")

    def test_xsts_errors_are_explained(self):
        responses = [
            fake_response(data={"access_token": "ms"}),
            fake_response(data={"Token": "user"}),
            fake_response(status=401, data={"XErr": 2148916233}),
        ]
        with mock.patch("accounts.xbox.requests.post", side_effect=responses), self.assertRaisesMessage(
            xbox.XboxError, "no tiene perfil de Xbox"
        ):
            xbox.xbox_tokens("code", "http://testserver/vuelta/")

    def test_minutes_played_reads_the_batch(self):
        data = {"statlistscollection": [{"stats": [
            {"titleid": "1", "name": "MinutesPlayed", "value": "600"},
            {"titleid": "2", "name": "MinutesPlayed", "value": None},
        ]}]}
        with mock.patch("accounts.xbox.requests.post", return_value=fake_response(data=data)):
            self.assertEqual(xbox.minutes_played("2535", "auth", ["1", "2"]), {"1": 600})

    def fake_xbox(self, titles, minutes, xuid="2535"):
        """Simula Xbox Live: tokens, historial, minutos y avatar."""
        return mock.patch.multiple(
            xbox,
            xbox_tokens=mock.Mock(return_value={"xuid": xuid, "gamertag": "AnaGT", "auth": "a"}),
            played_titles=mock.Mock(return_value=titles),
            minutes_played=mock.Mock(return_value=minutes),
            avatar=mock.Mock(return_value=""),
        )

    def test_import_links_account_and_adds_games(self):
        recent = (timezone.now() - timedelta(days=1)).isoformat()
        old = (timezone.now() - timedelta(days=300)).isoformat()
        PlatformAccount.objects.create(user=self.user, platform="xbox", handle="AnaManual")
        titles = [
            {"titleId": "1", "name": "Halo Infinite", "type": "Game", "titleHistory": {"lastTimePlayed": recent}},
            {"titleId": "2", "name": "Forza Horizon 5 Xbox Series X|S", "type": "Game", "titleHistory": {"lastTimePlayed": old}},
            {"titleId": "3", "name": "Juego Raro", "type": "Game", "titleHistory": {}},
        ]
        with self.fake_xbox(titles, {"1": 120, "2": 600}):
            result = xbox.import_library(self.user, "code", "http://testserver/vuelta/")
        self.assertEqual((result["added"], result["unmatched"]), (2, 1))
        halo = LibraryEntry.objects.get(game=self.halo)
        self.assertEqual((halo.status, halo.xbox_playtime_minutes), (LibraryEntry.Status.PLAYING, 120))
        self.assertEqual(LibraryEntry.objects.get(game=self.forza).status, LibraryEntry.Status.PLAYED)
        self.assertEqual(self.user.xbox_account.gamertag, "AnaGT")
        # El gamertag escrito a mano se sustituye por la cuenta verificada.
        self.assertFalse(PlatformAccount.objects.filter(user=self.user).exists())

    def test_hours_add_up_with_other_platforms(self):
        LibraryEntry.objects.create(user=self.user, game=self.halo, steam_playtime_minutes=60, psn_playtime_minutes=30)
        with self.fake_xbox([{"titleId": "1", "name": "Halo Infinite", "type": "Game", "titleHistory": {}}], {"1": 90}):
            xbox.import_library(self.user, "code", "http://testserver/vuelta/")
        self.assertEqual(LibraryEntry.objects.get(game=self.halo).playtime_minutes, 180)

    def test_xbox_account_of_another_user_is_rejected(self):
        other = User.objects.create_user("luis", "luis@example.com", "x")
        XboxAccount.objects.create(user=other, xuid="2535")
        with self.fake_xbox([], {}), self.assertRaises(ValueError):
            xbox.import_library(self.user, "code", "http://testserver/vuelta/")

    def test_link_and_callback_check_the_state(self):
        response = self.client.post(reverse("xbox_link"))
        self.assertTrue(response["Location"].startswith(xbox.AUTHORIZE_URL))
        state = self.client.session["xbox_oauth_state"]
        with self.fake_xbox([], {}):
            response = self.client.get(reverse("xbox_callback"), {"code": "c", "state": "otro"}, follow=True)
        self.assertContains(response, "ha caducado")
        self.client.post(reverse("xbox_link"))
        state = self.client.session["xbox_oauth_state"]
        with self.fake_xbox([], {}):
            response = self.client.get(reverse("xbox_callback"), {"code": "c", "state": state})
        self.assertRedirects(response, reverse("profile", args=["ana"]))
        self.assertTrue(XboxAccount.objects.filter(user=self.user).exists())

    def test_callback_asks_prices_of_the_new_games(self):
        self.client.post(reverse("xbox_link"))
        state = self.client.session["xbox_oauth_state"]
        titles = [{"titleId": "1", "name": "Halo Infinite", "type": "Game", "titleHistory": {}}]
        with self.fake_xbox(titles, {"1": 90}), mock.patch.object(prices, "fetch_missing") as fetch:
            self.client.get(reverse("xbox_callback"), {"code": "c", "state": state})
        self.assertEqual(list(fetch.call_args.args[0]), [self.halo])

    @override_settings(XBOX_CLIENT_ID="", XBOX_CLIENT_SECRET="")
    def test_link_without_azure_app_says_it_is_not_there_yet(self):
        response = self.client.post(reverse("xbox_link"), follow=True)
        self.assertContains(response, "Todavía no se pueden traer los juegos de Xbox.")
        self.assertNotContains(response, "XBOX_CLIENT_ID")


class LinkDialogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.other = User.objects.create_user("luis", "luis@example.com", "x")

    def test_owner_sees_the_dialog_starting_with_where_you_play(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Vincular cuentas")
        self.assertContains(response, 'id="link-dialog"')
        self.assertContains(response, "¿Dónde juegas?")
        for key in ("steam", "pc", "playstation", "xbox", "switch"):
            self.assertContains(response, f'name="donde" value="{key}"')

    def test_visitors_do_not_see_it(self):
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("profile", args=["ana"])), 'id="link-dialog"')

    def test_actions_from_the_dialog_return_to_the_profile(self):
        self.client.force_login(self.user)
        profile_url = reverse("profile", args=["ana"])
        response = self.client.post(
            reverse("platform_add"), {"platform": "gog", "handle": "ana", "next": profile_url}
        )
        self.assertRedirects(response, profile_url)
        response = self.client.post(reverse("platform_remove", args=["gog"]), {"next": "https://evil.example/"})
        self.assertRedirects(response, f"{reverse('edit_profile')}#plataformas", fetch_redirect_response=False)


@override_settings(XBOX_CLIENT_ID="", XBOX_CLIENT_SECRET="")
class WhereYouPlayTests(TestCase):
    """«¿Dónde juegas?»: la pregunta del primer uso (Inicio) y de Vincular cuentas, y lo que se enseña con la respuesta."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")

    def setUp(self):
        self.client.force_login(self.user)

    def choose(self, *keys, htmx=False, next_url=""):
        """Contesta a «¿Dónde juegas?» con esas plataformas, con HTMX o como un formulario normal."""
        headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
        return self.client.post(reverse("play_platforms"), {"donde": list(keys), "next": next_url}, **headers)

    def test_signing_up_starts_configuring_nextplay(self):
        self.client.logout()
        response = self.client.post(
            reverse("signup"),
            {"username": "luis", "email": "luis@example.com", "password1": "s3gura-clave-larga", "password2": "s3gura-clave-larga"},
            follow=True,
        )
        self.assertRedirects(response, reverse("setup"))
        self.assertContains(response, "¿Dónde juegas?")
        self.assertContains(response, 'name="donde" value="switch"')
        self.assertContains(response, 'aria-current="step"')

    def test_choosing_keeps_the_known_platforms_in_their_order(self):
        response = self.choose("switch", "steam", "atari", next_url=reverse("home"))
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(Profile.objects.get(user=self.user).play_platforms, ["steam", "switch"])

    def test_with_htmx_only_those_platforms_come_back_and_the_first_one_open(self):
        response = self.choose("playstation", "switch", htmx=True, next_url="/")
        self.assertTemplateUsed(response, "accounts/linking/_where.html")
        self.assertContains(response, 'id="donde-playstation" open')
        self.assertContains(response, 'id="donde-switch">')
        self.assertNotContains(response, 'id="donde-steam"')
        self.assertContains(response, 'name="next" value="/"')

    def test_with_htmx_a_next_from_another_site_is_dropped(self):
        self.assertNotContains(self.choose("steam", htmx=True, next_url="https://evil.example/"), "evil.example")

    def test_choosing_nothing_keeps_what_there_was(self):
        self.choose("steam")
        response = self.choose(htmx=True)
        self.assertContains(response, "Marca al menos una plataforma.")
        self.assertContains(response, '<details class="where-change" open>')
        self.assertEqual(Profile.objects.get(user=self.user).play_platforms, ["steam"])

    def test_linked_accounts_count_as_where_you_play(self):
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287930")
        PlatformAccount.objects.create(user=self.user, platform="nintendo", handle="SW-1234-5678-9012")
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.where_you_play, ["steam", "switch"])
        # Las dos ya tienen lo que piden: no se despliega ninguna.
        self.assertEqual(profile.where_steps, [("steam", True, False), ("switch", True, False)])

    def test_the_open_step_is_the_first_one_missing(self):
        self.choose("steam", "playstation", "xbox")
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287930")
        steps = Profile.objects.get(user=self.user).where_steps
        self.assertEqual(steps, [("steam", True, False), ("playstation", False, True), ("xbox", False, False)])

    def test_xbox_without_its_app_is_soon_and_asks_for_the_gamertag(self):
        self.choose("xbox")
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Pronto podrás traer tus juegos de Xbox")
        self.assertContains(response, 'id="handle-xbox"')
        self.assertNotContains(response, "XBOX_CLIENT_ID")

    def test_staff_reads_what_xbox_is_missing(self):
        User.objects.filter(pk=self.user.pk).update(is_staff=True)
        self.choose("xbox")
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "faltan XBOX_CLIENT_ID")

    def test_switch_asks_for_the_friend_code_and_then_shows_it(self):
        self.choose("switch")
        response = self.client.get(reverse("setup_games"))
        self.assertContains(response, "Nintendo no deja leer desde fuera")
        self.assertContains(response, 'name="platform" value="nintendo"')
        response = self.client.post(
            reverse("platform_add"), {"platform": "nintendo", "handle": "1234 5678 9012", "next": reverse("setup_games")}
        )
        self.assertRedirects(response, reverse("setup_games"))
        response = self.client.get(reverse("setup_games"))
        self.assertContains(response, "SW-1234-5678-9012")
        self.assertNotContains(response, 'id="handle-nintendo"')

    def test_the_empty_library_offers_to_bring_your_games(self):
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Traer mis juegos")
        # El botón de la cabecera y el del vacío abren la misma ventana.
        self.assertContains(response, 'data-open-dialog="link-dialog" aria-haspopup="dialog"', count=2)


class SetupTests(TestCase):
    """Configurar NextPlay: los cuatro pasos tras crear la cuenta (dónde juegas, tus juegos, dónde compras y tu perfil),
    su final y su recordatorio en Inicio."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        # Las tiendas con precios en el catálogo: cuatro destacadas y una de claves.
        for shop_id, name in ((61, "Steam"), (16, "Epic Game Store"), (35, "GOG"), (1000, "Nintendo eShop"), (6, "Fanatical")):
            GamePrice.objects.create(
                game=cls.hades, shop_id=shop_id, shop_name=name, price=Decimal("9.99"), regular_price=Decimal("19.99"),
                currency="EUR", url=f"https://shop.test/{shop_id}",
            )

    def setUp(self):
        self.client.force_login(self.user)

    def profile(self):
        return Profile.objects.get(user=self.user)

    def test_it_needs_a_session(self):
        self.client.logout()
        for name in ("setup", "setup_games", "setup_shops", "setup_profile", "setup_done"):
            self.assertRedirects(
                self.client.get(reverse(name)), f"{reverse('login')}?next={reverse(name)}", fetch_redirect_response=False
            )

    def test_home_reminds_where_to_go_on_until_it_is_done(self):
        self.assertIsNone(self.profile().setup_done_at)  # las cuentas nuevas empiezan sin configurar
        home = reverse("home")
        self.assertContains(self.client.get(home), f'class="btn btn-primary" href="{reverse("setup")}">Seguir')
        self.client.post(reverse("setup"), {"donde": ["steam"]})
        self.assertContains(self.client.get(home), f'href="{reverse("setup_games")}">Seguir')
        LibraryEntry.objects.create(user=self.user, game=self.hades)
        self.assertContains(self.client.get(home), f'href="{reverse("setup_shops")}">Seguir')
        # Con todas las tiendas, Profile.shops se queda vacío, pero ya ha pasado por Dónde compras.
        self.client.post(reverse("setup_shops"), {"shops": ["61", "16", "35", "1000", "6"]})
        self.assertEqual(self.profile().shops, [])
        self.assertContains(self.client.get(home), f'href="{reverse("setup_profile")}">Seguir')
        # «No me hace falta» la da por terminada.
        self.assertRedirects(self.client.post(reverse("setup_later")), home, fetch_redirect_response=False)
        self.assertIsNotNone(self.profile().setup_done_at)
        self.assertNotContains(self.client.get(home), 'id="configurar"')

    def test_step_one_saves_where_you_play(self):
        response = self.client.get(reverse("setup"))
        self.assertContains(response, 'name="donde" value="playstation"')
        self.assertContains(response, f'href="{reverse("setup_games")}">Saltar')
        response = self.client.post(reverse("setup"), {"donde": []})
        self.assertContains(response, "Marca al menos una plataforma")
        response = self.client.post(reverse("setup"), {"donde": ["switch", "steam", "atari"]})
        self.assertRedirects(response, reverse("setup_games"), fetch_redirect_response=False)
        self.assertEqual(self.profile().play_platforms, ["steam", "switch"])

    def test_step_two_brings_your_games_and_comes_back_here(self):
        self.client.post(reverse("setup"), {"donde": ["steam", "playstation"]})
        url = reverse("setup_games")
        response = self.client.get(url)
        self.assertContains(response, 'id="donde-steam" open')
        self.assertContains(response, 'id="donde-playstation">')
        self.assertNotContains(response, 'id="donde-xbox"')
        self.assertContains(response, f'name="next" value="{url}"')
        self.assertContains(response, "Saltar por ahora")
        # Steam se vincula iniciando sesión en su web: la vuelta (SteamLinkTests) vuelve aquí.
        self.client.post(reverse("steam_link"), {"next": url})
        self.assertEqual(self.client.session["linking_next"], url)
        self.client.post(reverse("steam_link"), {"next": "https://evil.example/"})
        self.assertNotIn("linking_next", self.client.session)
        LibraryEntry.objects.create(user=self.user, game=self.hades)
        self.assertContains(self.client.get(url), "Ya tienes <strong>1 juego</strong>")

    def test_step_three_suggests_the_shops_of_where_you_play(self):
        self.client.post(reverse("setup"), {"donde": ["steam", "switch", "playstation"]})
        response = self.client.get(reverse("setup_shops"))
        checked = [shop_id for shop_id, _, _, is_checked in response.context["featured_shops"] if is_checked]
        self.assertEqual(checked, [61, 1000])
        self.assertContains(response, "Las hemos marcado según dónde juegas")
        self.assertContains(response, "De PlayStation Store aún no tenemos precios")
        self.assertEqual([name for _, name, _ in response.context["other_shops"]], ["Fanatical"])
        response = self.client.post(reverse("setup_shops"), {"shops": ["61", "6", "999"]})
        self.assertRedirects(response, reverse("setup_profile"), fetch_redirect_response=False)
        profile = self.profile()
        self.assertEqual(profile.shops, [6, 61])
        self.assertEqual(profile.notification_prefs["precios"]["correo"], False)
        response = self.client.get(reverse("setup_done"))
        self.assertContains(response, "Steam, Fanatical")  # las destacadas, primero
        self.assertContains(response, "<dd>En la campana</dd>")
        self.assertIsNotNone(self.profile().setup_done_at)
        # Volver al paso enseña lo elegido, sin proponer nada.
        response = self.client.get(reverse("setup_shops"))
        self.assertNotContains(response, "Las hemos marcado")
        self.assertTrue(response.context["others_open"])

    def test_every_shop_is_the_same_as_all_and_mail_stays_on(self):
        self.client.post(reverse("setup_shops"), {"shops": ["61", "16", "35", "1000", "6"], "correo": "1"})
        profile = self.profile()
        self.assertEqual(profile.shops, [])
        self.assertTrue(notices.wants(self.user, Notification.Kind.PRICE, notices.EMAIL))
        response = self.client.get(reverse("setup_done"))
        self.assertContains(response, "Todas las tiendas")
        self.assertContains(response, "En la campana y por correo")

    def test_step_four_offers_your_photos_names_and_most_played_games(self):
        SteamAccount.objects.create(
            user=self.user, steam_id="76561190000000001", persona="Anita", avatar="https://avatars.steam.test/ana.jpg"
        )
        games = [Game.objects.create(name=f"Juego {i}", slug=f"juego-{i}") for i in range(12)]
        for hours, game in enumerate(games):
            LibraryEntry.objects.create(user=self.user, game=game, steam_playtime_minutes=hours * 60 or None)
        FavoriteGame.objects.create(user=self.user, game=games[0], position=0)
        response = self.client.get(reverse("setup_profile"))
        self.assertContains(response, 'aria-current="step"')
        form = response.context["form"]
        # La de Steam, una tuya y la inicial; marcada la de Steam, que es la que pone la automática.
        self.assertEqual(
            [(key, checked) for key, _, _, checked in form.photo_rows],
            [("steam", True), ("upload", False), ("initial", False)],
        )
        self.assertContains(response, 'src="https://avatars.steam.test/ana.jpg"')
        self.assertEqual(form.name_suggestions, ["Anita"])
        # Primero el que ya es favorito y después los que más ha jugado, hasta diez.
        rows = form.favorite_rows
        self.assertEqual([game.name for game, _, _ in rows], ["Juego 0", *(f"Juego {i}" for i in range(11, 2, -1))])
        self.assertEqual([checked for _, _, checked in rows], [True] + [False] * 9)
        self.assertContains(response, "11 h")

    def test_step_four_saves_your_name_and_favorites(self):
        games = [Game.objects.create(name=f"Juego {i}", slug=f"juego-{i}") for i in range(7)]
        for game in games:
            LibraryEntry.objects.create(user=self.user, game=game)
        FavoriteGame.objects.create(user=self.user, game=games[6], position=0)
        url = reverse("setup_profile")
        # Más de cinco favoritos: no se guarda nada.
        response = self.client.post(url, {"display_name": "Ana", "favoritos": [game.pk for game in games[:6]]})
        self.assertContains(response, "Como mucho 5 favoritos")
        self.assertEqual(self.profile().display_name, "")
        response = self.client.post(url, {
            "display_name": "Ana", "bio": "Metroidvanias y RPG.", "foto": "initial",
            "favoritos": [games[6].pk, games[2].pk, games[0].pk],
        })
        self.assertRedirects(response, reverse("setup_done"), fetch_redirect_response=False)
        profile = self.profile()
        self.assertEqual((profile.display_name, profile.bio), ("Ana", "Metroidvanias y RPG."))
        # Sin fotos de cuentas ni subida, la inicial es lo que ya pone la automática: se queda en automática.
        self.assertEqual(profile.avatar_source, Profile.AvatarSource.AUTO)
        # El que ya era favorito sigue el primero; los nuevos van detrás.
        names = list(FavoriteGame.objects.filter(user=self.user).values_list("game__name", flat=True))
        self.assertEqual(names, ["Juego 6", "Juego 2", "Juego 0"])
        response = self.client.get(reverse("setup_done"))
        self.assertContains(response, "Juego 6, Juego 2, Juego 0")
        self.assertContains(response, "<strong>Ana</strong>")

    def test_step_four_uploads_your_photo_and_stays_automatic_when_it_is_the_same(self):
        media = tempfile.mkdtemp(prefix="nextplay-media-")
        self.addCleanup(shutil.rmtree, media, True)
        SteamAccount.objects.create(user=self.user, steam_id="76561190000000002", avatar="https://avatars.steam.test/a.jpg")
        url = reverse("setup_profile")
        with self.settings(MEDIA_ROOT=media):
            # «Una tuya» sin subir ninguna: se pide.
            self.assertContains(self.client.post(url, {"foto": "upload"}), "Elige la foto que quieres subir")
            # Quedarse con la de Steam, que es la que pone la automática, la deja en automática; la inicial no.
            self.client.post(url, {"foto": "steam"})
            self.assertEqual(self.profile().avatar_source, Profile.AvatarSource.AUTO)
            self.client.post(url, {"foto": "initial"})
            self.assertEqual(self.profile().avatar_source, Profile.AvatarSource.INITIAL)
            # Subir una la elige, aunque estuviera marcada otra, y la deja centrada y sin zoom.
            Profile.objects.filter(user=self.user).update(avatar_x=10, avatar_zoom=180)
            response = self.client.post(url, {"foto": "initial", "avatar": image_upload()})
            self.assertRedirects(response, reverse("setup_done"), fetch_redirect_response=False)
            profile = self.profile()
            self.assertTrue(profile.avatar.name.endswith(".webp"))
            self.assertEqual(profile.avatar_source, Profile.AvatarSource.AUTO)
            self.assertEqual((profile.avatar_x, profile.avatar_zoom), (50, 100))
            self.assertEqual(profile.avatar_url, profile.avatar.url)
            # Otra la sustituye, y la anterior se borra del disco.
            first = profile.avatar.name
            self.client.post(url, {"foto": "upload", "avatar": image_upload()})
            self.assertFalse(default_storage.exists(first))
            self.assertTrue(default_storage.exists(self.profile().avatar.name))

    def test_step_four_offers_the_notices_on_this_device(self):
        with self.settings(**TEST_VAPID):
            response = self.client.get(reverse("setup_profile"))
            self.assertContains(response, "data-push data-push-stay")
            self.assertContains(response, "Activar en este dispositivo")
            self.assertNotContains(response, "Tus dispositivos")
            PushSubscription.objects.create(user=self.user, endpoint=ENDPOINT, auth="secreto", device="Chrome en Android")
            self.assertContains(self.client.get(reverse("setup_profile")), "Ya los tienes en: Chrome en Android.")
            self.assertContains(self.client.get(reverse("setup_done")), "Avisos activados en 1 dispositivo")
        with self.settings(VAPID_PUBLIC_KEY="", VAPID_PRIVATE_KEY=""):
            response = self.client.get(reverse("setup_profile"))
            self.assertNotContains(response, "data-push ")
            self.assertContains(response, "Pronto podrás recibir los avisos")
            self.assertNotContains(self.client.get(reverse("setup_done")), "<dt>En el móvil</dt>")

    def test_the_end_suggests_people_who_play_the_same(self):
        celeste = Game.objects.create(name="Celeste", slug="celeste")
        hollow = Game.objects.create(name="Hollow Knight", slug="hollow-knight")
        for game, hours in ((self.hades, 30), (celeste, 5), (hollow, 12)):
            LibraryEntry.objects.create(user=self.user, game=game, steam_playtime_minutes=hours * 60)
        FavoriteGame.objects.create(user=self.user, game=celeste, position=0)
        luis, mar, eva, zoe, oculto = (
            User.objects.create_user(name, f"{name}@example.com", "x") for name in ("luis", "mar", "eva", "zoe", "oculto")
        )
        for person, games in (
            (luis, (self.hades, celeste, hollow)), (mar, (self.hades, hollow)), (eva, (self.hades,)),
            (zoe, (self.hades, celeste)), (oculto, (self.hades, celeste, hollow)),
        ):
            for game in games:
                LibraryEntry.objects.create(user=person, game=game)
        # A quien ya sigue no se le propone, y un perfil privado tampoco sale.
        Follow.objects.create(follower=self.user, followed=zoe)
        Profile.objects.filter(user=oculto).update(is_public=False)
        response = self.client.get(reverse("setup_done"))
        self.assertContains(response, "Gente que juega a lo mismo que tú")
        people = response.context["people"]
        self.assertEqual([person.username for person in people], ["luis", "mar", "eva"])
        # Primero su favorito y después lo que más ha jugado; los que no se nombran, contados.
        self.assertEqual(
            [person.shared_label for person in people], ["Celeste, Hades y 1 más", "Hades y Hollow Knight", "Hades"]
        )
        self.assertContains(response, "En común: Celeste, Hades y 1 más")
        self.assertContains(response, f'action="{reverse("social:follow", args=["luis"])}"')

    def test_without_games_the_end_suggests_active_people(self):
        self.assertNotContains(self.client.get(reverse("setup_done")), 'class="setup-people"')
        luis = User.objects.create_user("luis", "luis@example.com", "x")
        Activity.objects.create(user=luis, kind="game", game=self.hades, status="playing")
        response = self.client.get(reverse("setup_done"))
        self.assertContains(response, "Gente activa en NextPlay")
        self.assertEqual([(person.username, person.shared_label) for person in response.context["people"]], [("luis", "")])


def psn_import(user, titles, account_id="111"):
    """Importa de PlayStation con Sony simulado: token, perfil y la lista de juegos jugados."""
    with mock.patch.multiple(
        psn,
        access_token=mock.Mock(return_value="tok"),
        profile=mock.Mock(return_value={"account_id": account_id, "online_id": "AnaPSN", "avatar": ""}),
        played_games=mock.Mock(return_value=titles),
    ):
        return psn.import_library(user, NPSSO)


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class ImportedTitleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.other = User.objects.create_user("luis", "luis@example.com", "x")
        ps2 = Platform.objects.create(name="PlayStation 2", slug="ps2")
        ps4 = Platform.objects.create(name="PlayStation 4", slug="ps4")
        # Dos juegos con el mismo nombre: el de PS2 es más popular, pero en PS4 solo puede ser el de 2018.
        cls.gow_2005 = Game.objects.create(name="God of War", slug="god-of-war-2005", popularity=900)
        cls.gow_2005.platforms.set([ps2])
        cls.gow_2018 = Game.objects.create(name="God of War", slug="god-of-war", popularity=500)
        cls.gow_2018.platforms.set([ps4])
        cls.hades = Game.objects.create(name="Hades", slug="hades")

    def title(self, name, duration="PT2H", title_id=None, **kwargs):
        """Juego de PSN con su titleId (por defecto, sacado del nombre)."""
        return {**psn_title(name, duration, **kwargs), "titleId": title_id or name.upper().replace(" ", "_")}

    def test_remakes_are_told_apart_by_platform(self):
        psn_import(self.user, [self.title("God of War", "PT30H")])
        entry = LibraryEntry.objects.get(user=self.user)
        self.assertEqual((entry.game, entry.psn_playtime_minutes), (self.gow_2018, 1800))

    def test_titles_are_saved_and_reused_without_searching_again(self):
        result = psn_import(self.user, [self.title("Hades"), self.title("Juego Raro")])
        self.assertEqual(result["unmatched"], 1)
        hades = ExternalTitle.objects.get(external_id="HADES")
        self.assertEqual((hades.platform, hades.game, hades.source), ("psn", self.hades, "auto"))
        self.assertEqual(ImportedTitle.objects.get(user=self.user, title=hades).minutes, 120)
        # La segunda vez solo se busca el que seguía sin juego.
        with mock.patch.object(psn, "match_by_name", return_value={}) as search:
            psn_import(self.user, [self.title("Hades", "PT3H"), self.title("Juego Raro")])
        self.assertEqual(list(search.call_args.args[0]), ["JUEGO_RARO"])
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.hades).psn_playtime_minutes, 180)

    def test_unmatched_title_is_assigned_by_hand_for_everyone(self):
        psn_import(self.user, [self.title("Hades Edición Rara", "PT4H")])
        self.client.force_login(self.user)
        response = self.client.get(reverse("imported_titles"))
        self.assertContains(response, "Hades Edición Rara")
        imported = ImportedTitle.objects.get(user=self.user)
        response = self.client.get(reverse("imported_titles"), {"titulo": imported.pk, "q": "hades"})
        self.assertContains(response, "Es este")

        response = self.client.post(
            reverse("imported_title_assign", args=[imported.pk]), {"game": self.hades.pk}, follow=True
        )
        self.assertContains(response, "es ahora Hades")
        entry = LibraryEntry.objects.get(user=self.user, game=self.hades)
        self.assertEqual((entry.psn_playtime_minutes, entry.status), (240, LibraryEntry.Status.PLAYED))
        title = imported.title
        title.refresh_from_db()
        self.assertEqual((title.source, title.assigned_by), ("user", self.user))
        # Otro usuario con el mismo título lo recibe ya emparejado.
        with mock.patch.object(psn, "match_by_name", return_value={}) as search:
            psn_import(self.other, [self.title("Hades Edición Rara", "PT1H")], account_id="222")
        search.assert_not_called()
        self.assertTrue(LibraryEntry.objects.filter(user=self.other, game=self.hades).exists())

    def test_wrong_match_moves_hours_and_drops_the_untouched_game(self):
        psn_import(self.user, [self.title("Hades", "PT5H")])
        imported = ImportedTitle.objects.get(user=self.user)
        self.client.force_login(self.user)
        response = self.client.get(reverse("imported_titles"), {"juego": self.hades.pk})
        self.assertContains(response, "¿No es Hades?")
        self.client.post(reverse("imported_title_assign", args=[imported.pk]), {"game": self.gow_2018.pk})
        self.assertFalse(LibraryEntry.objects.filter(user=self.user, game=self.hades).exists())
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.gow_2018).psn_playtime_minutes, 300)

    def test_a_correction_by_someone_else_moves_hours_on_the_next_import(self):
        psn_import(self.other, [self.title("Hades", "PT2H")], account_id="222")
        psn_import(self.user, [self.title("Hades", "PT5H")])
        matching.reassign(ImportedTitle.objects.get(user=self.other), self.gow_2018, self.other)
        psn_import(self.user, [self.title("Hades", "PT6H")])
        self.assertIsNone(LibraryEntry.objects.get(user=self.user, game=self.hades).psn_playtime_minutes)
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.gow_2018).psn_playtime_minutes, 360)

    def test_hours_from_before_the_titles_existed_are_kept(self):
        # Importado antes de que se guardaran los títulos: no hay nada que diga que esté mal emparejado.
        LibraryEntry.objects.create(user=self.user, game=self.gow_2005, psn_playtime_minutes=0)
        psn_import(self.user, [self.title("Hades")])
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.gow_2005).psn_playtime_minutes, 0)

    def test_wrong_match_keeps_a_rated_game_without_its_hours(self):
        psn_import(self.user, [self.title("Hades", "PT5H")])
        LibraryEntry.objects.filter(user=self.user, game=self.hades).update(rating=4)
        imported = ImportedTitle.objects.get(user=self.user)
        result = matching.reassign(imported, self.gow_2018, self.user)
        self.assertFalse(result["removed"])
        self.assertIsNone(LibraryEntry.objects.get(user=self.user, game=self.hades).psn_playtime_minutes)

    def test_locked_titles_and_other_users_titles_cannot_be_changed(self):
        psn_import(self.user, [self.title("Hades")])
        imported = ImportedTitle.objects.get(user=self.user)
        ExternalTitle.objects.update(locked=True)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("imported_title_assign", args=[imported.pk]), {"game": self.gow_2018.pk}, follow=True
        )
        self.assertContains(response, "ya no se puede cambiar")
        self.assertEqual(ExternalTitle.objects.get().game, self.hades)
        self.client.force_login(self.other)
        response = self.client.post(reverse("imported_title_assign", args=[imported.pk]), {"game": ""})
        self.assertEqual(response.status_code, 404)

    def test_hidden_titles_leave_the_list(self):
        psn_import(self.user, [self.title("Herramienta Rara")])
        imported = ImportedTitle.objects.get(user=self.user)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "1 juego importado sin emparejar")
        response = self.client.post(reverse("imported_title_hide", args=[imported.pk]), {"hidden": "1"}, follow=True)
        self.assertContains(response, "Has ocultado")
        self.assertNotContains(self.client.get(reverse("imported_titles")), "Herramienta Rara")
        self.assertContains(self.client.get(reverse("imported_titles"), {"ocultos": "1"}), "Herramienta Rara")
        self.assertNotContains(self.client.get(reverse("profile", args=["ana"])), "sin emparejar")

    def test_widget_offers_to_review_only_imported_games(self):
        self.client.force_login(self.user)
        LibraryEntry.objects.create(user=self.user, game=self.gow_2005)
        self.assertNotContains(self.client.get(self.gow_2005.get_absolute_url()), "¿No es este el juego")
        psn_import(self.user, [self.title("Hades")])
        self.assertContains(self.client.get(self.hades.get_absolute_url()), "¿No es este el juego")


def match_one(name, platforms=()):
    """El juego que le toca a un solo título (None si no se encuentra)."""
    return matching.match_by_name({"x": (name, platforms)}).get("x")


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class NameMatchingTests(TestCase):
    def test_name_key_ignores_how_a_name_is_written(self):
        for one, other in (
            ("WATCH_DOGS 2", "Watch Dogs 2"),
            ("Tom Clancy’s Ghost Recon Breakpoint", "Tom Clancy's Ghost Recon: Breakpoint"),
            ("Ghostrunner2", "Ghostrunner 2"),
            ("God of War Ragnarök", "God of War: Ragnarok"),
            ("DOOM™", "Doom"),
        ):
            self.assertEqual(matching.name_key(one), matching.name_key(other))
        self.assertNotEqual(matching.name_key("Hades"), matching.name_key("Hades II"))
        self.assertEqual(matching.name_key("!!!"), "")

    def test_signs_do_not_stop_a_match(self):
        game = Game.objects.create(name="Infamous: Second Son", slug="infamous-second-son")
        self.assertEqual(match_one("inFAMOUS Second Son"), game)
        self.assertIsNone(match_one("!!!"))

    def test_other_names_find_the_game(self):
        siege = Game.objects.create(
            name="Rainbow Six Siege", slug="rainbow-six-siege", search_names="tom clancy's rainbow six siege | r6 siege",
        )
        sims = Game.objects.create(name="The Sims 4", slug="the-sims-4", name_es="Los Sims 4")
        self.assertEqual(match_one("Tom Clancy’s Rainbow Six Siege"), siege)
        self.assertEqual(match_one("Los Sims 4"), sims)
        self.assertIsNone(match_one("Rainbow Six"))

    def test_own_name_beats_another_games_other_name(self):
        real = Game.objects.create(name="Control", slug="control", popularity=1)
        Game.objects.create(name="Control Ultimate", slug="control-ultimate", popularity=900, search_names="control")
        self.assertEqual(match_one("Control"), real)

    def test_other_name_on_the_right_platform_beats_own_name_on_another(self):
        ps4 = Platform.objects.create(name="PlayStation 4", slug="ps4")
        atari = Platform.objects.create(name="Atari 2600", slug="atari")
        old = Game.objects.create(name="Ghostbusters", slug="ghostbusters-1984", popularity=900)
        old.platforms.set([atari])
        remaster = Game.objects.create(name="Ghostbusters Remastered", slug="ghostbusters-remastered", search_names="ghostbusters")
        remaster.platforms.set([ps4])
        self.assertEqual(match_one("Ghostbusters", ["PlayStation 4"]), remaster)
        self.assertEqual(match_one("Ghostbusters", ["Atari 2600"]), old)

    def test_other_name_on_another_platform_is_not_enough(self):
        atari = Platform.objects.create(name="Atari 2600", slug="atari")
        game = Game.objects.create(name="Pitfall Clásico", slug="pitfall-clasico", search_names="pitfall")
        game.platforms.set([atari])
        self.assertIsNone(match_one("Pitfall", ["PlayStation 4"]))
        self.assertEqual(match_one("Pitfall", ["Atari 2600"]), game)
        # Sin plataformas conocidas, cualquiera vale.
        self.assertEqual(match_one("Pitfall"), game)

    def test_same_name_already_matched_on_another_platform_gives_the_game(self):
        ps4 = Platform.objects.create(name="PlayStation 4", slug="ps4")
        witcher = Game.objects.create(name="The Witcher 3: Wild Hunt", slug="the-witcher-3")
        witcher.platforms.set([ps4])
        ExternalTitle.objects.create(platform="steam", external_id="292030", name="The Witcher 3: Wild Hunt — Remastered™", game=witcher)
        self.assertEqual(match_one("The Witcher 3: Wild Hunt — Remastered", ["PlayStation 4"]), witcher)
        # Si ese juego no sale en la plataforma, no basta.
        self.assertIsNone(match_one("The Witcher 3: Wild Hunt — Remastered", ["Nintendo Switch"]))

    def test_own_name_beats_the_same_name_on_another_platform(self):
        original = Game.objects.create(name="Resident Evil 4 HD", slug="re4-hd")
        remake = Game.objects.create(name="Resident Evil 4", slug="re4-remake")
        ExternalTitle.objects.create(platform="steam", external_id="254700", name="Resident Evil 4", game=original)
        self.assertEqual(match_one("Resident Evil 4"), remake)

    def test_year_in_the_title_picks_the_game_of_that_year(self):
        original = Game.objects.create(name="Resident Evil 4", slug="re4", first_release_date=date(2005, 1, 11), popularity=10)
        remake = Game.objects.create(name="Resident Evil 4", slug="re4-remake", first_release_date=date(2023, 3, 24), popularity=900)
        self.assertEqual(match_one("resident evil 4 (2005)"), original)
        self.assertEqual(match_one("Resident Evil 4 (2022)"), remake)
        self.assertEqual(match_one("Resident Evil 4"), remake)

    def test_region_at_the_end_is_ignored(self):
        game = Game.objects.create(name="LittleBigPlanet 3", slug="littlebigplanet-3")
        self.assertEqual(match_one("LittleBigPlanet3 (LATAM)"), game)

    def test_launchers_stay_unmatched(self):
        Game.objects.create(name="Call of Duty", slug="call-of-duty")
        self.assertIsNone(match_one("Call of Duty"))


def igdb_data(igdb_id, name, **extra):
    """Juego tal como lo devuelve IGDB, con lo mínimo para guardarlo."""
    return {"id": igdb_id, "name": name, "slug": name.casefold().replace(" ", "-").replace(":", ""), **extra}


class NameMatchingWithIGDBTests(TestCase):
    def setUp(self):
        """Simula IGDB: de partida no encuentra nada por nombre exacto ni buscando."""
        self.exact = self.patch("games_by_names", [])
        self.search = self.patch("search", [])
        self.patch("__init__", None)
        patcher = mock.patch.object(igdb, "is_configured", return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def patch(self, method, answer):
        """Cambia un método de IGDBClient por uno que devuelve answer y lo deshace al acabar el test."""
        patcher = mock.patch.object(igdb.IGDBClient, method, return_value=answer)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_search_keeps_only_the_results_with_that_name(self):
        self.search.return_value = [igdb_data(10, "Sniper Elite 3"), igdb_data(11, "Sniper: Ghost Warrior 3")]
        game = match_one("Sniper Ghost Warrior 3")
        self.assertEqual(game.igdb_id, 11)
        self.assertFalse(Game.objects.filter(igdb_id=10).exists())

    def test_search_ignores_results_on_other_platforms(self):
        # El caso real: en IGDB, «The Witcher 3: Wild Hunt Remastered» es una actualización de 2026 sin versión de PS4.
        self.search.return_value = [igdb_data(
            15, "The Witcher 3: Wild Hunt Remastered", platforms=[{"id": 1, "name": "PlayStation 5", "slug": "ps5"}],
        )]
        self.assertIsNone(match_one("The Witcher 3: Wild Hunt — Remastered", ["PlayStation 4"]))
        self.assertFalse(Game.objects.filter(igdb_id=15).exists())
        self.assertEqual(match_one("The Witcher 3: Wild Hunt — Remastered", ["PlayStation 5"]).igdb_id, 15)

    def test_search_also_looks_at_the_other_names_igdb_gives(self):
        self.search.return_value = [igdb_data(12, "Outlast II", alternative_names=[{"name": "Outlast 2"}])]
        self.assertEqual(match_one("Outlast 2").igdb_id, 12)

    def test_exact_name_in_igdb_beats_another_games_other_name(self):
        Game.objects.create(name="Alien: Isolation", slug="alien-isolation", search_names="alien")
        self.exact.return_value = [igdb_data(13, "Alien")]
        self.assertEqual(match_one("Alien").igdb_id, 13)
        self.search.assert_not_called()

    def test_year_or_region_is_left_out_when_asking_igdb(self):
        self.exact.return_value = [igdb_data(14, "Lords of the Fallen", first_release_date=1414972800)]
        self.assertEqual(match_one("Lords of the Fallen (2014)").igdb_id, 14)
        self.assertIn("Lords of the Fallen", self.exact.call_args.args[0])

    def test_searches_have_a_limit(self):
        matching.match_by_name({i: (f"Juego Raro {i}", ()) for i in range(matching.MAX_SEARCHES + 5)})
        self.assertEqual(self.search.call_count, matching.MAX_SEARCHES)


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class RematchTitlesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")

    def rematch(self, *args):
        """Lanza el comando y devuelve lo que escribe."""
        out = io.StringIO()
        call_command("rematch_titles", *args, stdout=out)
        return out.getvalue()

    def import_title(self, user, duration="PT10H", account_id="111"):
        """Importa «inFAMOUS Second Son» de PlayStation para user, cuando aún no se encuentra en el catálogo."""
        return psn_import(user, [psn_title("inFAMOUS Second Son", duration, title_id="CUSA00001_00")], account_id=account_id)

    def test_hours_reach_everyones_library_without_syncing(self):
        self.import_title(self.ana)
        self.import_title(self.luis, "PT2H", account_id="222")
        self.assertFalse(LibraryEntry.objects.exists())
        game = Game.objects.create(name="Infamous: Second Son", slug="infamous-second-son")

        output = self.rematch()

        self.assertIn("«inFAMOUS Second Son» es Infamous: Second Son (12.0 h)", output)
        self.assertIn("1 título emparejado de 1 pendiente", output)
        title = ExternalTitle.objects.get()
        self.assertEqual((title.game, title.source), (game, ExternalTitle.Source.AUTO))
        entry = LibraryEntry.objects.get(user=self.ana, game=game)
        self.assertEqual((entry.psn_playtime_minutes, entry.status), (600, LibraryEntry.Status.PLAYED))
        self.assertEqual(LibraryEntry.objects.get(user=self.luis, game=game).psn_playtime_minutes, 120)
        # No es algo que hayan hecho ahora: ni actividad ni sesiones.
        self.assertFalse(Activity.objects.exists())
        self.assertFalse(PlaySession.objects.exists())

    def test_hours_add_up_with_a_game_already_in_the_library(self):
        game = Game.objects.create(name="Infamous: Second Son", slug="infamous-second-son")
        ExternalTitle.objects.create(platform="psn", external_id="CUSA00001_00", name="inFAMOUS Second Son")
        ImportedTitle.objects.create(user=self.ana, title=ExternalTitle.objects.get(), minutes=600)
        LibraryEntry.objects.create(
            user=self.ana, game=game, status=LibraryEntry.Status.COMPLETED, steam_playtime_minutes=60,
        )
        self.rematch()
        entry = LibraryEntry.objects.get(user=self.ana, game=game)
        self.assertEqual((entry.status, entry.playtime_minutes), (LibraryEntry.Status.COMPLETED, 660))

    def test_what_someone_decided_is_left_alone(self):
        Game.objects.create(name="Herramienta", slug="herramienta")
        Game.objects.create(name="Bloqueado", slug="bloqueado")
        Game.objects.create(name="Oculto", slug="oculto")
        by_hand = ExternalTitle.objects.create(
            platform="psn", external_id="A", name="Herramienta", source=ExternalTitle.Source.USER,
        )
        locked = ExternalTitle.objects.create(platform="psn", external_id="B", name="Bloqueado", locked=True)
        hidden = ExternalTitle.objects.create(platform="psn", external_id="C", name="Oculto")
        for title in (by_hand, locked):
            ImportedTitle.objects.create(user=self.ana, title=title, minutes=60)
        ImportedTitle.objects.create(user=self.ana, title=hidden, minutes=60, hidden=True)

        self.assertIn("0 títulos emparejados de 0 pendientes", self.rematch())
        self.assertFalse(ExternalTitle.objects.filter(game__isnull=False).exists())
        self.assertFalse(LibraryEntry.objects.exists())

    def test_steam_titles_are_not_searched_by_name(self):
        Game.objects.create(name="Herramienta", slug="herramienta")
        title = ExternalTitle.objects.create(platform="steam", external_id="1", name="Herramienta")
        ImportedTitle.objects.create(user=self.ana, title=title, minutes=60)
        self.rematch()
        title.refresh_from_db()
        self.assertIsNone(title.game)

    def test_dry_run_saves_nothing(self):
        self.import_title(self.ana)
        Game.objects.create(name="Infamous: Second Son", slug="infamous-second-son")
        output = self.rematch("--dry-run")
        self.assertIn("es Infamous: Second Son", output)
        self.assertIn("no se ha guardado nada", output)
        self.assertIsNone(ExternalTitle.objects.get().game)
        self.assertFalse(LibraryEntry.objects.exists())

    def test_what_is_still_missing_is_listed(self):
        psn_import(self.ana, [psn_title("Trilogía Mafia", "PT3H", title_id="CUSA00002_00")])
        self.assertIn("Sigue sin emparejar: PlayStation: «Trilogía Mafia»", self.rematch())


@override_settings(STEAM_API_KEY="key", IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class SyncLibrariesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.portal = Game.objects.create(name="Portal 2", slug="portal-2", steam_app_id=620)
        cls.users = {}
        for name in ("ana", "luis", "eva", "sin_auto"):
            user = User.objects.create_user(name, f"{name}@example.com", "x")
            SteamAccount.objects.create(user=user, steam_id=str(76561197960287930 + len(cls.users)))
            cls.users[name] = user
        cls.users["sin_auto"].profile.auto_sync = False
        cls.users["sin_auto"].profile.save()
        # Eva sincronizó a mano hace una hora: no hace falta repetirlo esta noche.
        SteamAccount.objects.filter(user=cls.users["eva"]).update(synced_at=timezone.now() - timedelta(hours=1))

    def run_sync(self, owned, wishes=None, **options):
        """Lanza sync_libraries sin pausas con Steam simulado (owned es el side_effect de owned_games y wishes, la
        lista de deseos de todas las cuentas; None = vacía o privada)."""
        out = io.StringIO()
        with mock.patch.object(steam, "owned_games", side_effect=owned), \
                mock.patch.object(steam, "player_summary", return_value={}), \
                mock.patch.object(steam, "wishlist", return_value=wishes):
            call_command("sync_libraries", pause=0, stdout=out, stderr=io.StringIO(), **options)
        return out.getvalue()

    def test_nightly_sync_also_brings_the_wishlist_if_wanted(self):
        hades = Game.objects.create(name="Hades", slug="hades", steam_app_id=1145360)
        self.users["luis"].profile.steam_wishlist = False
        self.users["luis"].profile.save()
        out = self.run_sync(
            lambda steam_id: [{"appid": 620, "playtime_forever": 90}], wishes=[{"appid": 1145360, "date_added": 1700000000}]
        )
        self.assertIn("ana: lista de deseos de Steam con 1 juego, 1 nuevo en «Lo quiero» y 0 quitados.", out)
        self.assertEqual(list(WishlistItem.objects.values_list("user__username", "game")), [("ana", hades.pk)])

    def test_syncs_only_users_with_auto_sync_and_not_synced_recently(self):
        out = self.run_sync(lambda steam_id: [{"appid": 620, "playtime_forever": 90}])
        synced = set(LibraryEntry.objects.values_list("user__username", flat=True))
        self.assertEqual(synced, {"ana", "luis"})
        self.assertIn("2 bibliotecas sincronizadas", out)
        self.assertIsNotNone(User.objects.get(username="ana").profile.auto_synced_at)

    def test_one_failing_user_does_not_stop_the_rest(self):
        ana_id = self.users["ana"].steam_accounts.get().steam_id

        def owned(steam_id):
            """Steam falla con Ana y responde con los demás."""
            if steam_id == ana_id:
                raise steam.SteamError("caído")
            return [{"appid": 620, "playtime_forever": 90}]

        with self.assertLogs("accounts.management.commands.sync_libraries", "ERROR"):
            out = self.run_sync(owned)
        self.assertIn("1 bibliotecas sincronizadas, 1 con error", out)
        self.assertTrue(LibraryEntry.objects.filter(user=self.users["luis"]).exists())

    def test_user_option_forces_one_user(self):
        self.run_sync(lambda steam_id: [{"appid": 620, "playtime_forever": 90}], user="sin_auto")
        self.assertEqual(list(LibraryEntry.objects.values_list("user__username", flat=True)), ["sin_auto"])
        with self.assertRaises(CommandError):
            self.run_sync(lambda steam_id: [], user="nadie")

    @override_settings(STEAM_API_KEY="")
    def test_without_steam_key_it_fails_and_nightly_still_runs_prices(self):
        with self.assertRaisesMessage(CommandError, "sync_libraries"), \
                mock.patch("games.management.commands.update_prices.Command.handle", return_value=None) as prices, \
                mock.patch("games.management.commands.localize_games.Command.handle", return_value=None) as spanish:
            call_command("nightly", stdout=io.StringIO(), stderr=io.StringIO())
        prices.assert_called_once()
        spanish.assert_called_once()

    def test_toggle_from_the_steam_panel(self):
        user = self.users["ana"]
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse("edit_profile")), "Se sincroniza sola cada noche")
        self.client.post(reverse("steam_auto_sync"), {"auto_sync": "0"})
        user.profile.refresh_from_db()
        self.assertFalse(user.profile.auto_sync)
        self.assertContains(self.client.get(reverse("edit_profile")), "Sincronización nocturna desactivada")


def image_upload(name="foto.jpg", size=(800, 600), fmt="JPEG", orientation=None):
    """Imagen de prueba lista para subir. Con orientation lleva EXIF como las fotos del móvil (marca y giro)."""
    buffer = io.BytesIO()
    extra = {}
    if orientation:
        exif = Image.Exif()
        exif[0x010F] = "Movil de prueba"  # Make
        exif[0x0112] = orientation  # Orientation
        extra["exif"] = exif
    Image.new("RGB", size, (200, 30, 90)).save(buffer, fmt, **extra)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f"image/{fmt.lower()}")


# Carpeta temporal para las imágenes que suben los tests (se borra al terminar la clase).
TEST_MEDIA = tempfile.mkdtemp(prefix="nextplay-media-")


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class ProfileCustomizationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.other = User.objects.create_user("luis", "luis@example.com", "x")
        cls.games = [Game.objects.create(name=f"Juego {i}", slug=f"juego-{i}", cover_image_id=f"co{i}") for i in range(7)]
        for game in cls.games[:3]:
            LibraryEntry.objects.create(user=cls.user, game=game, status=LibraryEntry.Status.PLAYING)

    @classmethod
    def tearDownClass(cls):
        """Borra las imágenes que han subido los tests."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.force_login(self.user)
        cache.clear()

    def post_profile(self, **data):
        """Envía Editar perfil con los datos dados (perfil público salvo que se diga otra cosa)."""
        return self.client.post(reverse("edit_profile"), {"is_public": "on", **data})

    def profile(self):
        """El perfil de ana tal como está guardado ahora."""
        return Profile.objects.get(user=self.user)

    def test_avatar_is_converted_and_loses_exif_but_is_not_cropped(self):
        response = self.post_profile(avatar=image_upload(size=(1600, 900), orientation=1))
        self.assertRedirects(response, reverse("profile", args=["ana"]))
        avatar = self.profile().avatar
        self.assertTrue(avatar.name.startswith(f"perfiles/{self.user.pk}/avatar-"))
        self.assertTrue(avatar.name.endswith(".webp"))
        with Image.open(avatar.path) as saved:
            # Entera y reducida hasta caber en 800 × 800: la parte que se ve la elige el encuadre.
            self.assertEqual((saved.format, saved.size), ("WEBP", (800, 450)))
            self.assertEqual(len(saved.getexif()), 0)

    def test_background_follows_exif_orientation_and_keeps_its_ratio(self):
        # Orientación 6: la foto está tumbada y hay que girarla 90°.
        self.post_profile(background_mode="image", background=image_upload(size=(800, 600), orientation=6))
        with Image.open(self.profile().background.path) as saved:
            self.assertEqual(saved.size, (600, 800))

    def test_rejects_files_that_are_not_images(self):
        response = self.post_profile(avatar=SimpleUploadedFile("foto.png", b"no soy una imagen", "image/png"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors["avatar"])
        self.assertFalse(self.profile().avatar)

    def test_rejects_too_heavy_images(self):
        upload = SimpleUploadedFile("enorme.jpg", b"x" * (5 * 1024 * 1024 + 1), "image/jpeg")
        with self.assertRaisesMessage(ValidationError, "el máximo son 5 MB"):
            images.process(upload, "avatar")

    def test_replaced_and_removed_images_are_deleted_from_disk(self):
        self.post_profile(avatar=image_upload())
        first = self.profile().avatar.name
        self.post_profile(avatar=image_upload())
        second = self.profile().avatar.name
        self.assertNotEqual(first, second)
        self.assertFalse(default_storage.exists(first))
        self.assertTrue(default_storage.exists(second))
        self.post_profile(**{"avatar-clear": "on"})
        self.assertFalse(self.profile().avatar)
        self.assertFalse(default_storage.exists(second))

    def test_deleting_the_user_deletes_their_images(self):
        user = User.objects.create_user("eva", "eva@example.com", "x")
        self.client.force_login(user)
        self.post_profile(avatar=image_upload())
        name = Profile.objects.get(user=user).avatar.name
        user.delete()
        self.assertFalse(default_storage.exists(name))

    def test_avatar_source(self):
        response = self.client.get(reverse("edit_profile"))
        sources = [value for value, _ in response.context["form"].fields["avatar_source"].choices]
        # Sin cuentas vinculadas no se ofrecen sus fotos.
        self.assertEqual(sources, ["auto", "upload", "initial"])
        self.post_profile(avatar=image_upload(), avatar_source="initial")
        self.assertEqual(self.profile().avatar_url, "")
        self.post_profile(avatar_source="auto")
        self.assertTrue(self.profile().avatar_url.endswith(".webp"))

    def test_steam_avatar_can_be_chosen_over_the_uploaded_one(self):
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287930", avatar="https://steam/a.jpg")
        self.post_profile(avatar=image_upload(), avatar_source="steam")
        self.assertEqual(self.profile().avatar_url, "https://steam/a.jpg")

    def test_accent_color(self):
        self.post_profile(accent_color="#22E0F0")
        self.assertEqual(self.profile().accent_color, "#22e0f0")
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "--violet: #22e0f0;")
        response = self.post_profile(accent_color="rojo")
        self.assertTrue(response.context["form"].errors["accent_color"])
        # El violeta de siempre se guarda vacío: si cambia el de la web, cambia también en el perfil.
        self.post_profile(accent_color="#9d5cff")
        self.assertEqual(self.profile().accent_color, "")

    def test_text_on_the_accent_color_is_readable(self):
        self.assertEqual(Profile(accent_color="").accent_text, "#ffffff")
        self.assertEqual(Profile(accent_color="#ffc84a").accent_text, "#0b0d18")
        self.assertEqual(Profile(accent_color="#ffc84a").accent_rgb, "255, 200, 74")

    def test_status_pronouns_location_and_background_on_the_profile(self):
        self.post_profile(
            status_emoji="🎮", status_text="Platineando Bloodborne", pronouns="elle", location="Madrid",
            background_mode="image", background=image_upload(), background_dim="40", layout="centered",
            avatar_shape="hexagon",
        )
        response = self.client.get(reverse("profile", args=["ana"]))
        for text in ("🎮", "Platineando Bloodborne", "elle", "Madrid", "--dim: 0.40", "profile-layout-centered",
                     "avatar-shape-hexagon"):
            self.assertContains(response, text)

    def test_fields_missing_from_the_post_keep_their_value(self):
        self.post_profile(layout="centered", avatar_shape="rounded", background_dim="30")
        self.post_profile(display_name="Ana")
        profile = self.profile()
        self.assertEqual((profile.display_name, profile.layout, profile.avatar_shape, profile.background_dim),
                         ("Ana", "centered", "rounded", 30))

    def test_social_links_are_normalized(self):
        self.post_profile(
            link_twitch="@Ana_Juega", link_x="https://x.com/ana_x", link_bluesky="https://bsky.app/profile/ana.bsky.social",
            link_discord="Ana.Discord", link_web="ana.dev",
        )
        self.assertEqual(self.profile().links, {
            "twitch": "Ana_Juega", "x": "ana_x", "bluesky": "ana.bsky.social", "discord": "ana.discord",
            "web": "https://ana.dev",
        })
        response = self.client.get(reverse("profile", args=["ana"]))
        for url in ("https://www.twitch.tv/Ana_Juega", "https://x.com/ana_x", "https://bsky.app/profile/ana.bsky.social",
                    "https://ana.dev"):
            self.assertContains(response, f'href="{url}"')
        self.assertContains(response, "ana.discord")

    def test_invalid_social_links_are_rejected(self):
        response = self.post_profile(link_twitch="no vale!", link_web="ftp://ana.dev")
        errors = response.context["form"].errors
        self.assertIn("link_twitch", errors)
        self.assertIn("link_web", errors)
        self.assertEqual(self.profile().links, {})

    def test_sections_order_and_visibility(self):
        FavoriteGame.objects.create(user=self.user, game=self.games[0])
        self.post_profile(
            secciones=[
                "estadisticas", "favoritos", "jugando", "resena", "generos", "listas", "tier-lists", "logros", "retos",
            ],
            secciones_visibles=["estadisticas", "jugando"],
        )
        profile = self.profile()
        self.assertEqual(profile.visible_sections, ["estadisticas", "jugando"])
        self.assertEqual(profile.sections[1], ["favoritos", False])
        content = self.client.get(reverse("profile", args=["ana"])).content.decode()
        self.assertNotIn("Juegos favoritos", content)
        self.assertLess(content.index("Completados"), content.index("Jugando ahora"))

    def test_section_layout_ignores_unknown_and_repeated_keys(self):
        profile = Profile(sections=[["no-existe", True], "basura", ["jugando", False], ["jugando", True]])
        layout = profile.section_layout
        self.assertEqual(layout[0], ("jugando", "Jugando ahora", False))
        self.assertEqual(
            [key for key, _, _ in layout[1:]],
            ["favoritos", "resena", "estadisticas", "generos", "listas", "tier-lists", "logros", "retos"],
        )

    def test_showcase_is_only_on_the_main_view(self):
        url = reverse("profile", args=["ana"])
        self.assertContains(self.client.get(url), "Jugando ahora")
        self.assertNotContains(self.client.get(url, {"estado": "playing"}), "Jugando ahora")
        self.assertNotContains(self.client.get(url, {"vista": "resenas"}), "Jugando ahora")
        self.assertNotContains(self.client.get(url, {"vista": "listas"}), "Jugando ahora")

    def test_library_cards_show_the_stars_of_the_rating(self):
        LibraryEntry.objects.filter(user=self.user, game=self.games[0]).update(rating=9)
        response = self.client.get(reverse("profile", args=["ana"]), {"estado": "playing"})
        self.assertContains(response, 'class="stars stars-sm" role="img" aria-label="4,5 estrellas"')

    def test_favorites_toggle_with_limit(self):
        for game in self.games[:5]:
            self.client.post(reverse("favorite_toggle", args=[game.pk]))
        self.assertEqual(
            list(self.user.favorite_games.values_list("game_id", flat=True)), [g.pk for g in self.games[:5]]
        )
        response = self.client.post(reverse("favorite_toggle", args=[self.games[5].pk]), HTTP_HX_REQUEST="true")
        self.assertContains(response, "Ya tienes 5 favoritos")
        self.assertEqual(self.user.favorite_games.count(), 5)
        response = self.client.post(reverse("favorite_toggle", args=[self.games[0].pk]), HTTP_HX_REQUEST="true")
        self.assertContains(response, "Añadir a mis favoritos")
        self.assertEqual(self.user.favorite_games.count(), 4)

    def test_game_page_shows_the_favorite_button(self):
        response = self.client.get(self.games[0].get_absolute_url())
        self.assertContains(response, "Añadir a mis favoritos")
        self.assertContains(response, "0 de 5")

    def test_reorder_and_remove_favorites_from_edit_profile(self):
        for position, game in enumerate(self.games[:4]):
            FavoriteGame.objects.create(user=self.user, game=game, position=position)
        g0, g1, g2, g3 = (game.pk for game in self.games[:4])
        self.post_profile(favoritos=[g2, g0, g3], quitar_favoritos=[g3])
        self.assertEqual(list(self.user.favorite_games.values_list("game_id", flat=True)), [g2, g0, g1])
        content = self.client.get(reverse("profile", args=["ana"])).content.decode()
        positions = [content.index(f"Juego {i}</p>") for i in (2, 0, 1)]
        self.assertEqual(positions, sorted(positions))

    def test_pinned_review_must_be_one_of_your_published_reviews(self):
        own = Review.objects.create(user=self.user, game=self.games[0], text="Me ha encantado.", published_at=timezone.now())
        draft = Review.objects.create(user=self.user, game=self.games[1], text="A medias.", is_draft=True)
        theirs = Review.objects.create(user=self.other, game=self.games[1], text="Del otro.", published_at=timezone.now())
        for pk in (theirs.pk, draft.pk):
            response = self.post_profile(pinned_review=pk)
            self.assertIn("pinned_review", response.context["form"].errors)
        self.post_profile(pinned_review=own.pk)
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "Reseña destacada")
        self.assertContains(response, "Me ha encantado.")

    def test_banner_from_a_game_of_the_library(self):
        game = self.games[0]
        self.post_profile(banner_mode="game", banner_game=game.pk)
        profile = self.profile()
        self.assertEqual(profile.banner_url, "https://images.igdb.com/igdb/image/upload/t_1080p/co0.jpg")
        self.assertTrue(profile.banner_blurred)
        self.post_profile(banner_mode="game", banner_game=game.pk, banner_art="ar5l8")
        profile = self.profile()
        self.assertEqual(profile.banner_url, "https://images.igdb.com/igdb/image/upload/t_1080p/ar5l8.jpg")
        self.assertFalse(profile.banner_blurred)
        # Al cambiar de juego sin elegir imagen, la del juego anterior no vale: se usa la portada del nuevo.
        self.post_profile(banner_mode="game", banner_game=self.games[1].pk, banner_art="ar5l8")
        self.assertEqual(self.profile().banner_art, "")

    def test_banner_errors(self):
        errors = self.post_profile(banner_mode="game", banner_game=self.games[6].pk).context["form"].errors
        self.assertIn("banner_game", errors)  # no está en su biblioteca
        errors = self.post_profile(banner_mode="game", banner_game=self.games[0].pk, banner_art="<script>").context["form"].errors
        self.assertIn("banner_art", errors)
        errors = self.post_profile(banner_mode="image").context["form"].errors
        self.assertIn("banner", errors)
        errors = self.post_profile(background_mode="image").context["form"].errors
        self.assertIn("background", errors)

    def test_uploaded_banner_and_background_from_banner(self):
        self.post_profile(banner_mode="image", banner=image_upload(size=(3000, 1000)), background_mode="banner")
        profile = self.profile()
        with Image.open(profile.banner.path) as saved:
            self.assertEqual(saved.size, (2000, 667))
        self.assertEqual(profile.background_url, profile.banner_url)
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "profile-backdrop")

    def test_framing_is_saved_and_drawn_on_the_profile(self):
        self.post_profile(
            avatar=image_upload(), avatar_x="30", avatar_y="20.5", avatar_zoom="150",
            banner_mode="image", banner=image_upload(size=(1600, 900)), banner_fit="on",
            background_mode="banner", background_x="0", background_y="100", background_zoom="200",
        )
        profile = self.profile()
        self.assertEqual((profile.avatar_x, profile.avatar_y, profile.avatar_zoom), (30, 20.5, 150))
        self.assertTrue(profile.banner_fit)
        content = self.client.get(reverse("profile", args=["ana"])).content.decode()
        self.assertIn('style="--focus-x: 30%; --focus-y: 20.5%; --zoom: 1.5;"', content)
        self.assertIn("--focus-x: 0%; --focus-y: 100%; --zoom: 2;", content)
        # La cabecera, entera: encima de una copia suya desenfocada que llena el hueco.
        self.assertIn("profile-banner is-fit", content)
        self.assertEqual(content.count('class="img-fill"'), 1)

    def test_framing_values_are_checked(self):
        errors = self.post_profile(avatar_x="150", banner_zoom="50", background_zoom="900").context["form"].errors
        for name in ("avatar_x", "banner_zoom", "background_zoom"):
            self.assertIn(name, errors)

    def test_avatar_framing_only_applies_to_the_uploaded_photo(self):
        self.assertEqual(self.profile().avatar_image, {})
        self.post_profile(avatar=image_upload(), avatar_x="10", avatar_fit="on")
        image = self.profile().avatar_image
        self.assertEqual((image["framing"], image["fit"]), ("--focus-x: 10%; --focus-y: 50%; --zoom: 1;", True))
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287930", avatar="https://steam/a.jpg")
        self.post_profile(avatar_source="steam", avatar_fit="on")
        self.assertEqual(self.profile().avatar_image, {"url": "https://steam/a.jpg", "framing": "", "fit": False})

    def test_edit_profile_has_a_framer_per_image(self):
        response = self.client.get(reverse("edit_profile"))
        for name in ("avatar", "banner", "background"):
            self.assertContains(response, f'data-framer="{name}"')
        # Las casillas de «Entera» no se cuelan entre los interruptores de privacidad ni entre los de los avisos.
        page = response.content.decode()
        privacy = page.split('id="privacidad"')[1].split("</section>")[0]
        # Solo los dos de privacidad: el perfil público y el diario de partidas visible.
        self.assertEqual(privacy.count('class="switch-row"'), 2)
        notice_section = page.split('id="avisos"')[1].split("</section>")[0]
        # Por grupo, la campana y la notificación; y el correo en los que lo admiten.
        emails = sum(1 for group in notices.GROUPS.values() if group.email)
        self.assertEqual(notice_section.count('type="checkbox"'), 2 * len(notices.GROUPS) + emails)

    @override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
    def test_banner_arts_without_igdb(self):
        response = self.client.get(reverse("banner_arts"), {"banner_game": self.games[0].pk})
        self.assertContains(response, "Portada")
        self.assertContains(response, "Sin IGDB configurado")
        response = self.client.get(reverse("banner_arts"), {"banner_game": self.games[6].pk})
        self.assertContains(response, "Elige un juego")
        response = self.client.get(reverse("banner_arts"), {"banner_game": "abc"})
        self.assertContains(response, "Elige un juego")

    def test_banner_arts_from_igdb_are_cached(self):
        game = self.games[0]
        game.igdb_id = 1942
        game.save()
        with mock.patch.object(igdb, "is_configured", return_value=True), \
                mock.patch.object(igdb.IGDBClient, "__init__", return_value=None), \
                mock.patch.object(igdb.IGDBClient, "artworks", return_value=["ar1", "sc2"]) as artworks:
            for _ in range(2):
                response = self.client.get(reverse("banner_arts"), {"banner_game": game.pk})
        self.assertContains(response, "t_screenshot_med/ar1.jpg")
        self.assertContains(response, 'value="sc2"')
        artworks.assert_called_once_with(1942)

    def test_igdb_artworks_fills_with_screenshots(self):
        client = igdb.IGDBClient("id", "secret")
        answers = [[{"image_id": "ar1"}], [{"image_id": "sc1"}, {"image_id": "sc2"}]]
        with mock.patch.object(igdb.IGDBClient, "query", side_effect=answers) as query:
            self.assertEqual(client.artworks(1942, limit=3), ["ar1", "sc1", "sc2"])
        self.assertIn("where game = 1942; limit 2;", query.call_args_list[1].args[1])

    def test_banner_from_the_game_page_viewer(self):
        game = self.games[0]  # está en la biblioteca de ana
        game.media = {
            "arts": [{"id": "ar1", "type": 2, "w": 1920, "h": 1080}, {"id": "ar2", "type": 1, "w": 500, "h": 900}],
            "shots": [{"id": "sc1", "w": 1920, "h": 1080}],
        }
        game.save()
        profile = self.profile()
        profile.banner_x, profile.banner_zoom = 10, 150
        profile.save()
        url = reverse("banner_from_game", args=[game.pk])
        response = self.client.post(url, {"art": "sc1"}, HTTP_HX_REQUEST="true")
        self.assertContains(response, "Hecho: es la nueva cabecera de tu perfil")
        profile = self.profile()
        self.assertEqual((profile.banner_mode, profile.banner_game, profile.banner_art), (Profile.BannerMode.GAME, game, "sc1"))
        self.assertEqual((profile.banner_x, profile.banner_zoom), (50, 100))  # el encuadre vuelve al centro
        # No valen una imagen vertical, una que no es del juego ni un juego que no está en la biblioteca.
        for game_pk, art in ((game.pk, "ar2"), (game.pk, "zz9"), (self.games[5].pk, "sc1")):
            response = self.client.post(reverse("banner_from_game", args=[game_pk]), {"art": art}, HTTP_HX_REQUEST="true")
            self.assertContains(response, 'role="alert"')
        self.assertEqual(self.profile().banner_art, "sc1")
        # Sin HTMX vuelve a la ficha con el aviso.
        response = self.client.post(url, {"art": "ar1"})
        self.assertRedirects(response, game.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual(self.profile().banner_art, "ar1")
        self.client.logout()
        response = self.client.post(url, {"art": "sc1"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.profile().banner_art, "ar1")

    def preview(self, **data):
        """Pide la vista previa de Editar perfil con los datos dados (perfil público salvo que se diga otra cosa)."""
        return self.client.post(reverse("profile_preview"), {"is_public": "on", **data})

    def test_edit_profile_has_the_desktop_and_phone_preview(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, reverse("profile_preview"))
        # En el panel de al lado y en la ventana ampliada.
        self.assertContains(response, 'title="Tu perfil en un ordenador"', count=2)
        self.assertContains(response, 'title="Tu perfil en un móvil"', count=2)

    def test_preview_shows_the_changes_without_saving_them(self):
        response = self.preview(
            display_name="Ana Previa", status_text="Probando", accent_color="#22e0f0", layout="centered",
            link_twitch="ana_juega",
        )
        for text in ("Ana Previa", "Probando", "--violet: #22e0f0;", "profile-layout-centered",
                     "https://www.twitch.tv/ana_juega"):
            self.assertContains(response, text)
        profile = self.profile()
        self.assertEqual((profile.display_name, profile.accent_color, profile.layout, profile.links), ("", "", "classic", {}))

    def test_preview_is_what_others_see_and_cannot_be_used(self):
        response = self.preview()
        self.assertTrue(response.context["preview"])
        self.assertNotContains(response, "Vincular cuentas")
        self.assertContains(response, 'class="has-tabbar is-preview" inert')
        # Sin JavaScript: el marco no lo ejecutaría y el navegador se quejaría de cada script.
        self.assertNotContains(response, "<script")
        self.assertNotContains(response, "onchange=")

    def test_preview_keeps_saved_values_for_invalid_fields(self):
        response = self.preview(display_name="Ana Previa", link_twitch="no vale!", accent_color="rojo")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ana Previa")
        self.assertNotContains(response, "twitch.tv")
        self.assertContains(response, "--violet: #9d5cff;")

    def test_preview_shows_images_chosen_in_the_browser(self):
        avatar, banner = "blob:http://testserver/7f9c-avatar", "blob:http://testserver/0a1b-banner"
        response = self.preview(local_avatar=avatar, local_banner=banner, banner_mode="image", background_mode="banner")
        self.assertContains(response, f'src="{avatar}"')
        # La cabecera y, como el fondo es «la imagen de la cabecera», también el fondo de la página.
        self.assertContains(response, f'src="{banner}"', count=2)
        # Solo valen direcciones blob: del navegador.
        response = self.preview(
            local_avatar="javascript:alert(1)", local_banner="https://ejemplo.com/a.png", banner_mode="image"
        )
        self.assertNotContains(response, "javascript:")
        self.assertNotContains(response, "ejemplo.com")

    def test_preview_shows_the_framing(self):
        response = self.preview(local_avatar="blob:http://testserver/a", avatar_x="25", avatar_fit="on")
        self.assertContains(response, "--focus-x: 25%")
        self.assertContains(response, 'class="img-fill" src="blob:http://testserver/a"')

    def test_preview_follows_favorites_and_sections_of_the_form(self):
        for position, game in enumerate(self.games[:3]):
            FavoriteGame.objects.create(user=self.user, game=game, position=position)
        g0, g1, g2 = (game.pk for game in self.games[:3])
        response = self.preview(
            favoritos=[g2, g0, g1], quitar_favoritos=[g1],
            secciones=["favoritos", "jugando", "resena", "estadisticas", "generos"], secciones_visibles=["favoritos"],
        )
        favorites = response.content.decode().split('<ol class="favorites">')[1].split("</ol>")[0]
        positions = [favorites.find(f"Juego {i}</p>") for i in (2, 0, 1)]
        self.assertGreaterEqual(positions[0], 0)
        self.assertLess(positions[0], positions[1])
        self.assertEqual(positions[2], -1)
        self.assertNotContains(response, "Jugando ahora")
        # Nada se ha guardado.
        self.assertEqual(list(self.user.favorite_games.values_list("game_id", flat=True)), [g0, g1, g2])
        self.assertEqual(self.profile().sections, [])

    def test_preview_cuts_the_library_but_not_the_stats(self):
        with mock.patch.object(perfil, "PREVIEW_LIBRARY", 2):
            response = self.preview()
        self.assertEqual(len(response.context["entries"]), 2)
        self.assertEqual(response.context["stats"]["games"], 3)

    def test_private_profile_has_a_preview_too(self):
        response = self.client.post(reverse("profile_preview"), {})
        self.assertContains(response, "Perfil privado")

    def test_preview_does_not_use_up_pending_messages(self):
        for position, game in enumerate(self.games[:5]):
            FavoriteGame.objects.create(user=self.user, game=game, position=position)
        # Sin HTMX deja el aviso para la página siguiente.
        self.client.post(reverse("favorite_toggle", args=[self.games[5].pk]))
        self.assertNotContains(self.preview(), "Ya tienes 5 favoritos")
        self.assertContains(self.client.get(reverse("edit_profile")), "Ya tienes 5 favoritos")

    def test_preview_needs_login_and_post(self):
        url = reverse("profile_preview")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")


def trophy_title(name, defined, earned):
    """Juego con trofeos tal como lo devuelve PSN: los que tiene y los conseguidos, de bronce a platino."""
    return {
        "trophyTitleName": name,
        "definedTrophies": dict(zip(psn.TROPHY_GRADES, defined)),
        "earnedTrophies": dict(zip(psn.TROPHY_GRADES, earned)),
    }


def steam_achievements(unlocked, total, when=None):
    """Logros de un juego como los da steam.player_achievements: total, con los unlocked primeros conseguidos, el
    primero en when (ahora, si no se da) y cada uno de los demás un día antes."""
    when = when or timezone.now()
    return [(f"ACH_{i}", i < unlocked, when - timedelta(days=i) if i < unlocked else None) for i in range(total)]


def steam_schema(total, hidden=()):
    """Logros de un juego como los da steam.achievement_schema: total, ocultos (y sin descripción) los de hidden."""
    return [
        {
            "api_name": f"ACH_{i}", "name": f"Logro {i}", "description": "" if i in hidden else f"Consigue {i} cosas",
            "icon": f"https://cdn.example.com/{i}.jpg", "icon_locked": f"https://cdn.example.com/{i}-gris.jpg",
            "hidden": i in hidden,
        }
        for i in range(total)
    ]


def steam_percentages(total):
    """Rareza de los logros de steam_schema(total): el primero lo tiene el 90 % y cada uno, 1,7 puntos menos."""
    return {f"ACH_{i}": round(90 - i * 1.7, 1) for i in range(total)}


# Cuántos logros tiene cada juego de AchievementsTests en Steam, por su ID de app.
SCHEMA_TOTALS = {620: 51, 1145360: 2, 504230: 31}


@override_settings(STEAM_API_KEY="key", IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class AchievementsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        SteamAccount.objects.create(user=cls.user, steam_id="76561197960287930", persona="Ana")
        cls.portal = Game.objects.create(name="Portal 2", slug="portal-2", steam_app_id=620)
        cls.hades = Game.objects.create(name="Hades", slug="hades", steam_app_id=1145360)
        cls.celeste = Game.objects.create(name="Celeste", slug="celeste", steam_app_id=504230)

    def setUp(self):
        """Steam da los logros de cada juego (SCHEMA_TOTALS) y su rareza; cada prueba puede cambiar lo que contesta con
        self.schema y self.percentages."""
        self.schema = self.patch("achievement_schema", lambda app_id: steam_schema(SCHEMA_TOTALS.get(int(app_id), 0)))
        self.percentages = self.patch(
            "global_percentages", lambda app_id: steam_percentages(SCHEMA_TOTALS.get(int(app_id), 0)),
        )

    def patch(self, name, fake):
        """Sustituye steam.<name> por fake mientras dura la prueba y devuelve el simulacro."""
        patcher = mock.patch.object(steam, name, side_effect=fake)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def import_steam(self, games, achievements):
        """Importa de Steam games (como los da GetOwnedGames) con los logros de achievements ({appid: lo que da
        player_achievements})."""
        with mock.patch.object(steam, "owned_games", return_value=games), mock.patch.object(
            steam, "player_achievements", side_effect=lambda steam_id, app_id: achievements.get(int(app_id)),
        ) as read:
            result = steam.import_library(self.user)
        return result, read

    def achievements_of(self, game):
        """(conseguidos, totales, platino) del título importado de game."""
        row = ImportedTitle.objects.get(user=self.user, title__game=game)
        return row.achievements_unlocked, row.achievements_total, row.platinum

    def steam_games(self):
        """Los tres juegos jugados en Steam: Hades hace un día, Celeste hace dos y Portal 2 hace tres."""
        now = int(time.time())
        return [
            {"appid": 620, "playtime_forever": 900, "rtime_last_played": now - 3 * 86400},
            {"appid": 1145360, "playtime_forever": 60, "rtime_last_played": now - 86400},
            {"appid": 504230, "playtime_forever": 30, "rtime_last_played": now - 2 * 86400},
        ]

    def test_steam_reads_what_was_played_since_last_time(self):
        games = self.steam_games()
        # Hades no tiene logros y los de Celeste no se pueden leer.
        result, read = self.import_steam(games, {620: steam_achievements(10, 51), 1145360: []})
        self.assertEqual((result["achievements"], read.call_count), (2, 3))
        self.assertEqual(self.achievements_of(self.portal), (10, 51, False))
        self.assertEqual(self.achievements_of(self.hades), (0, 0, False))
        self.assertIsNone(ImportedTitle.objects.get(title__game=self.celeste).achievements_at)
        # La vez siguiente solo se pide lo que no se pudo leer y lo que se ha vuelto a jugar.
        games[0]["rtime_last_played"] = int(time.time()) + 60
        result, read = self.import_steam(games, {620: steam_achievements(12, 51), 504230: steam_achievements(5, 31)})
        self.assertEqual(sorted(call.args[1] for call in read.call_args_list), ["504230", "620"])
        self.assertEqual(self.achievements_of(self.portal), (12, 51, False))
        self.assertEqual(self.achievements_of(self.celeste), (5, 31, False))

    def test_steam_reads_the_latest_first_and_the_best_account(self):
        self.import_steam(self.steam_games(), {})
        with mock.patch.object(steam, "player_achievements", return_value=steam_achievements(1, 2)) as read:
            self.assertEqual(steam.import_achievements(self.user, limit=1), 1)
        self.assertEqual(read.call_args.args[1], "1145360")
        # Con dos cuentas de Steam, cuenta la que más lleva de cada juego.
        SteamAccount.objects.create(user=self.user, steam_id="76561197960287931", persona="Ana 2")
        with mock.patch.object(
            steam, "player_achievements",
            side_effect=lambda steam_id, app_id: steam_achievements(3 if steam_id.endswith("31") else 1, 31),
        ):
            self.assertEqual(steam.import_achievements(self.user, limit=None), 2)
        self.assertEqual(self.achievements_of(self.celeste), (3, 31, False))
        self.assertEqual(self.achievements_of(self.hades), (1, 2, False))

    def test_steam_answers(self):
        answers = [
            fake_response(data={"playerstats": {"success": True, "achievements": [
                {"apiname": "ACH_A", "achieved": 1, "unlocktime": 1700000000},
                {"apiname": "ACH_B", "achieved": 0, "unlocktime": 0},
                # De algunos logros muy antiguos Steam no guarda la fecha.
                {"apiname": "ACH_C", "achieved": 1, "unlocktime": 0},
            ]}}),
            fake_response(status=400, data={"playerstats": {"success": False, "error": "Requested app has no stats"}}),
            fake_response(status=403, data={"playerstats": {"success": False, "error": "Profile is not public"}}),
            steam.requests.ConnectionError("caído"),
        ]
        with mock.patch("accounts.steam.requests.get", side_effect=answers):
            results = [REAL_PLAYER_ACHIEVEMENTS("76561197960287930", 620) for _ in answers]
        unlocked_at = datetime(2023, 11, 14, 22, 13, 20, tzinfo=dt_timezone.utc)
        self.assertEqual(results, [[("ACH_A", True, unlocked_at), ("ACH_B", False, None), ("ACH_C", True, None)], [], None, None])

    def test_steam_schema_and_rarity_answers(self):
        rejected = fake_response(status=400)
        rejected.raise_for_status.side_effect = steam.requests.HTTPError("400")
        answers = [
            fake_response(data={"game": {"availableGameStats": {"achievements": [
                # Los iconos llegan con la dirección antigua de Steam, que ya no tiene los nuevos.
                {"name": "ACH_A", "displayName": "Primera sangre", "description": "Gana una partida.", "hidden": 0,
                 "icon": "https://steamcdn-a.akamaihd.net/steamcommunity/public/images/apps/620/a.jpg",
                 "icongray": "https://cdn.akamai.steamstatic.com/steamcommunity/public/images/apps/620/a-gris.jpg"},
                # De los ocultos Steam no da la descripción.
                {"name": "ACH_B", "displayName": "El final", "hidden": 1, "icon": "https://cdn.example.com/b.jpg"},
            ]}}}),
            fake_response(data={"game": {}}),
            rejected,
            steam.requests.ConnectionError("caído"),
        ]
        with mock.patch("accounts.steam.requests.get", side_effect=answers) as get:
            results = [REAL_ACHIEVEMENT_SCHEMA(620) for _ in answers]
        self.assertEqual(get.call_args_list[0].kwargs["params"]["l"], "spanish")
        self.assertEqual(
            (results[0][0]["icon"], results[0][0]["icon_locked"]),
            (f"{steam.ICON_URL}620/a.jpg", f"{steam.ICON_URL}620/a-gris.jpg"),
        )
        self.assertEqual(results[0][1], {
            "api_name": "ACH_B", "name": "El final", "description": "", "icon": "https://cdn.example.com/b.jpg",
            "icon_locked": "", "hidden": True,
        })
        self.assertEqual(results[1:], [[], None, None])
        # La rareza llega como texto y no necesita la clave.
        answers = [
            fake_response(data={"achievementpercentages": {"achievements": [
                {"name": "ACH_A", "percent": "63.14"}, {"name": "ACH_B", "percent": 0.4},
            ]}}),
            rejected,
        ]
        with mock.patch("accounts.steam.requests.get", side_effect=answers) as get:
            results = [REAL_GLOBAL_PERCENTAGES(620) for _ in answers]
        self.assertNotIn("key", get.call_args.kwargs["params"])
        self.assertEqual(results, [{"ACH_A": 63.1, "ACH_B": 0.4}, None])

    def test_steam_saves_each_achievement_with_its_date_and_rarity(self):
        when = timezone.now() - timedelta(days=3)
        self.import_steam(self.steam_games(), {620: steam_achievements(2, 51, when)})
        title = ExternalTitle.objects.get(platform=ExternalTitle.Platform.STEAM, external_id="620")
        self.assertIsNotNone(title.achievements_read_at)
        self.assertEqual(title.achievements.count(), 51)
        first, last = title.achievements.get(api_name="ACH_0"), title.achievements.get(api_name="ACH_50")
        self.assertEqual((first.name, first.description, first.percent, first.rarity), ("Logro 0", "Consigue 0 cosas", 90, ""))
        self.assertEqual((last.position, last.percent, last.rarity), (50, 5, "Muy raro"))
        unlocks = UnlockedAchievement.objects.filter(imported__user=self.user)
        self.assertEqual(
            sorted(unlocks.values_list("achievement__api_name", "unlocked_at")),
            [("ACH_0", when), ("ACH_1", when - timedelta(days=1))],
        )

    def test_steam_reads_the_achievements_of_each_game_once(self):
        games = self.steam_games()
        self.import_steam(games, {620: steam_achievements(2, 51)})
        self.assertEqual((self.schema.call_count, self.percentages.call_count), (1, 1))
        # Otra persona con el mismo juego no los vuelve a pedir...
        bea = User.objects.create_user("bea", "bea@example.com", "x")
        SteamAccount.objects.create(user=bea, steam_id="76561197960287999", persona="Bea")
        with mock.patch.object(steam, "owned_games", return_value=games[:1]), mock.patch.object(
            steam, "player_achievements", return_value=steam_achievements(5, 51),
        ):
            steam.import_library(bea)
        self.assertEqual(self.schema.call_count, 1)
        self.assertEqual(UnlockedAchievement.objects.filter(imported__user=bea).count(), 5)
        # ... hasta que tienen más de ACHIEVEMENTS_INFO_DAYS días, cuando se vuelve a jugar.
        ExternalTitle.objects.filter(external_id="620").update(
            achievements_read_at=timezone.now() - timedelta(days=steam.ACHIEVEMENTS_INFO_DAYS + 1),
        )
        games[0]["rtime_last_played"] = int(time.time()) + 60
        self.import_steam(games, {620: steam_achievements(2, 51)})
        self.assertEqual((self.schema.call_count, self.percentages.call_count), (2, 2))

    def test_steam_keeps_achievements_that_its_game_does_not_list(self):
        self.import_steam(self.steam_games(), {620: steam_achievements(52, 52)})
        self.assertEqual(self.schema.call_count, 1)
        self.assertEqual(Achievement.objects.get(title__external_id="620", api_name="ACH_51").name, "ACH_51")
        self.assertEqual(self.achievements_of(self.portal), (52, 52, False))
        self.assertEqual(UnlockedAchievement.objects.filter(imported__user=self.user).count(), 52)

    def test_steam_waits_until_it_knows_the_achievements_of_the_game(self):
        self.schema.side_effect = lambda app_id: None
        games = self.steam_games()
        result, _ = self.import_steam(games, {620: steam_achievements(10, 51)})
        self.assertEqual(result["achievements"], 0)
        self.assertIsNone(ImportedTitle.objects.get(user=self.user, title__game=self.portal).achievements_at)
        self.assertFalse(UnlockedAchievement.objects.exists())
        # Con Steam respondiendo, la siguiente vez se guardan.
        self.schema.side_effect = lambda app_id: steam_schema(51)
        result, _ = self.import_steam(games, {620: steam_achievements(10, 51)})
        self.assertEqual(result["achievements"], 1)
        self.assertEqual(UnlockedAchievement.objects.count(), 10)

    def test_steam_keeps_the_rarity_if_it_cannot_read_it_again(self):
        games = self.steam_games()
        self.import_steam(games, {620: steam_achievements(2, 51)})
        ExternalTitle.objects.filter(external_id="620").update(achievements_read_at=timezone.now() - timedelta(days=60))
        self.percentages.side_effect = lambda app_id: None
        games[0]["rtime_last_played"] = int(time.time()) + 60
        self.import_steam(games, {620: steam_achievements(2, 51)})
        self.assertEqual(self.schema.call_count, 2)
        self.assertEqual(Achievement.objects.get(title__external_id="620", api_name="ACH_0").percent, 90)

    def test_steam_unlocks_follow_what_steam_says(self):
        games = self.steam_games()
        self.import_steam(games, {620: steam_achievements(3, 51)})
        # Si deja de tener uno (Steam deja reiniciarlos) se quita, y si cambia la fecha, se corrige.
        games[0]["rtime_last_played"] = int(time.time()) + 60
        when = timezone.now() - timedelta(days=100)
        self.import_steam(games, {620: steam_achievements(2, 51, when)})
        self.assertEqual(
            sorted(UnlockedAchievement.objects.values_list("achievement__api_name", "unlocked_at")),
            [("ACH_0", when), ("ACH_1", when - timedelta(days=1))],
        )
        self.assertEqual(self.achievements_of(self.portal), (2, 51, False))

    def fake_psn(self, trophies, by_title=None):
        """Simula Sony con Hades (CUSA00001_00) y God of War Ragnarök (PPSA00002_00) jugados, la lista de trofeos de la
        cuenta trophies (o el error que lanza) y las listas de trofeos de cada ID de juego by_title."""
        gow = Game.objects.create(name="God of War Ragnarök", slug="god-of-war-ragnarok")
        played = [
            psn_title("Hades", "PT10H", title_id="CUSA00001_00"),
            psn_title("God of War Ragnarök PS4 & PS5", "PT40H", title_id="PPSA00002_00"),
        ]
        answer = {"side_effect": trophies} if isinstance(trophies, Exception) else {"return_value": trophies}
        return gow, mock.patch.multiple(
            psn,
            access_token=mock.Mock(return_value="tok"),
            profile=mock.Mock(return_value={"account_id": "111", "online_id": "AnaPSN", "avatar": ""}),
            played_games=mock.Mock(return_value=played),
            trophy_titles=mock.Mock(**answer),
            trophies_by_title_id=mock.Mock(return_value=by_title or {}),
        )

    def test_psn_trophies_are_matched_by_name(self):
        gow, fake = self.fake_psn([
            trophy_title("Hades", (30, 10, 5, 1), (30, 10, 5, 1)),
            # La versión de PS4 y la de PS5 tienen trofeos aparte: cuenta la que más lleva.
            trophy_title("God of War Ragnarök", (25, 8, 2, 1), (10, 2, 0, 0)),
            trophy_title("God of War® Ragnarök", (25, 8, 2, 1), (20, 5, 1, 0)),
            trophy_title("Juego Sin Importar", (10, 0, 0, 0), (5, 0, 0, 0)),
        ])
        with fake:
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual(result["trophies"], 2)
        self.assertEqual(self.achievements_of(self.hades), (46, 46, True))
        self.assertEqual(self.achievements_of(gow), (26, 36, False))

    def test_psn_trophies_one_by_one(self):
        trophy_list = {
            **trophy_title("Hades", (2, 1, 0, 0), (1, 0, 0, 0)), "npCommunicationId": "NPWR00001_00", "npServiceName": "trophy",
        }
        _, fake = self.fake_psn([], by_title={"CUSA00001_00": [trophy_list], "PPSA00002_00": []})
        now = timezone.now()
        defined = [
            {
                "trophyId": n, "trophyName": f"Trofeo {n}", "trophyDetail": f"Haz {n} cosas",
                "trophyIconUrl": f"https://psn.example.com/{n}.png", "trophyHidden": n == 2,
            }
            for n in range(3)
        ]
        earned = [
            {"trophyId": 0, "earned": True, "earnedDateTime": (now - timedelta(days=1)).isoformat(), "trophyEarnedRate": "3.2"},
            {"trophyId": 1, "earned": False, "trophyEarnedRate": "40.0"},
            {"trophyId": 2, "earned": False, "trophyEarnedRate": "1.5"},
        ]

        def rows(url, token, service):
            """Lo que da PlayStation: los trofeos de la lista o, en la dirección de la cuenta, los conseguidos."""
            self.assertEqual(service, "trophy")
            return earned if "/users/me/" in url else defined

        with fake, mock.patch.object(psn, "trophy_details", side_effect=REAL_TROPHY_DETAILS), \
                mock.patch.object(psn, "_trophy_rows", side_effect=rows):
            psn.import_library(self.user, NPSSO)
        detail = achievements.detail(self.user, self.hades, platform="psn")
        self.assertEqual(
            (detail["label"], detail["noun"], detail["unlocked"], detail["total"]), ("PlayStation", "trofeos", 1, 3),
        )
        self.assertEqual((detail["rarest"].name, detail["rarest"].percent), ("Trofeo 0", 3.2))
        self.assertEqual([a.api_name for a in detail["locked_shown"]], ["NPWR00001_00:1", "NPWR00001_00:2"])
        # El rarísimo recién conseguido sale en la actividad.
        trophy = Activity.objects.get(kind=Activity.Kind.TROPHY)
        self.assertEqual((trophy.trophy_verb, trophy.data["rare"][0]["name"]), ("consiguió un trofeo rarísimo en", "Trofeo 0"))
        # Sin cambios, la siguiente sincronización no los vuelve a pedir.
        with fake, mock.patch.object(psn, "trophy_details", side_effect=REAL_TROPHY_DETAILS) as read:
            psn.import_library(self.user, NPSSO)
        read.assert_not_called()
        # En la ficha, cada plataforma despliega los suyos.
        self.client.force_login(self.user)
        response = self.client.get(reverse("game_achievements", args=[self.hades.pk]) + "?plataforma=psn")
        self.assertContains(response, "Tu trofeo más raro")
        self.assertContains(response, 'id="achievement-panel-psn"')

    def test_psn_games_still_import_if_trophies_fail(self):
        _, fake = self.fake_psn(psn.PSNError("caído"))
        with fake:
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual((result["added"], result["trophies"]), (2, 0))

    def test_psn_trophy_titles_go_page_by_page(self):
        pages = [{"trophyTitles": [{"trophyTitleName": "A"}], "nextOffset": 1}, {"trophyTitles": [{"trophyTitleName": "B"}]}]
        with mock.patch.object(psn, "_get", side_effect=pages) as get:
            titles = REAL_TROPHY_TITLES("tok")
        self.assertEqual([title["trophyTitleName"] for title in titles], ["A", "B"])
        self.assertEqual(get.call_args_list[1].kwargs["offset"], 1)

    def test_psn_trophies_are_read_by_game_id(self):
        gow, fake = self.fake_psn([trophy_title("Hades", (30, 10, 5, 1), (12, 3, 0, 0))], by_title={
            # Una colección trae una lista por cada juego: se suman y cuenta como platino si tiene alguno.
            "PPSA00002_00": [
                trophy_title("God of War Ragnarök", (25, 8, 2, 1), (25, 8, 2, 1)),
                trophy_title("God of War Ragnarök: Valhalla", (10, 0, 0, 0), (3, 0, 0, 0)),
            ],
            # PlayStation no da listas para el ID de Hades: se busca por nombre.
            "CUSA00001_00": [],
        })
        with fake:
            result = psn.import_library(self.user, NPSSO)
        self.assertEqual(result["trophies"], 2)
        self.assertEqual(self.achievements_of(gow), (39, 46, True))
        self.assertEqual(self.achievements_of(self.hades), (15, 46, False))

    def test_psn_trophies_by_name_ignore_signs_and_drop_the_year_only_if_needed(self):
        names = [
            "resident evil 4 (2005)", "DOOM (1993)", "LittleBigPlanet3 (LATAM)", "Tom Clancy’s Ghost Recon Breakpoint",
            "Ghostrunner2", "Hades II",
        ]
        for name in names:
            title = ExternalTitle.objects.create(platform=ExternalTitle.Platform.PSN, external_id=f"name:{name}", name=name)
            ImportedTitle.objects.create(user=self.user, title=title)
        saved = psn.save_trophies(self.user, [
            trophy_title("resident evil 4", (30, 10, 5, 1), (5, 0, 0, 0)),
            # DOOM (1993) tiene su propia lista: no se lleva la de DOOM.
            trophy_title("DOOM", (20, 5, 2, 1), (20, 5, 2, 1)),
            trophy_title("DOOM (1993)", (10, 0, 0, 0), (1, 0, 0, 0)),
            trophy_title("LittleBigPlanet™3", (50, 10, 3, 1), (2, 0, 0, 0)),
            trophy_title("Tom Clancy's Ghost Recon® Breakpoint", (40, 8, 2, 1), (4, 0, 0, 0)),
            trophy_title("Ghostrunner 2", (30, 10, 4, 1), (3, 0, 0, 0)),
            trophy_title("Hades", (10, 0, 0, 0), (1, 0, 0, 0)),
        ])
        self.assertEqual(saved, 5)
        found = {
            row.title.name: (row.achievements_unlocked, row.achievements_total)
            for row in ImportedTitle.objects.filter(user=self.user).select_related("title")
        }
        self.assertEqual(found, {
            "resident evil 4 (2005)": (5, 46), "DOOM (1993)": (1, 10), "LittleBigPlanet3 (LATAM)": (2, 64),
            "Tom Clancy’s Ghost Recon Breakpoint": (4, 51), "Ghostrunner2": (3, 45), "Hades II": (None, None),
        })

    def test_psn_trophies_by_game_id_go_five_by_five(self):
        def answer(url, token, npTitleIds):
            """Contesta como Sony: rechaza las peticiones con CUSA00003_00, que no conoce, y falla con CUSA00006_00."""
            batch = npTitleIds.split(",")
            if "CUSA00003_00" in batch:
                raise psn.PSNRejectedError("Resource not found")
            if "CUSA00006_00" in batch:
                raise psn.PSNError("caído")
            return {"titles": [{"npTitleId": title_id, "trophyTitles": [{"trophyTitleName": title_id}]} for title_id in batch]}

        ids = [f"CUSA0000{number}_00" for number in range(7)] + ["name:juego sin id"]
        with mock.patch.object(psn, "_get", side_effect=answer) as get:
            found = REAL_TROPHIES_BY_TITLE_ID("tok", ids)
        # Los cinco primeros van juntos y, como hay uno que no conoce, después de uno en uno; el que falla se lleva su
        # petición entera, y el título sin ID no se pide.
        self.assertEqual(sorted(found), ["CUSA00000_00", "CUSA00001_00", "CUSA00002_00", "CUSA00004_00"])
        self.assertEqual(found["CUSA00001_00"], [{"trophyTitleName": "CUSA00001_00"}])
        requested = sorted(call.kwargs["npTitleIds"] for call in get.call_args_list)
        self.assertEqual(requested, sorted([",".join(ids[:5]), *ids[:5], "CUSA00005_00,CUSA00006_00"]))

    def test_psn_tells_rejected_requests_apart(self):
        answers = []
        for status in (404, 500):
            response = fake_response(status=status)
            response.raise_for_status.side_effect = psn.requests.HTTPError(response=response)
            answers.append(response)
        with mock.patch("accounts.psn.requests.get", side_effect=answers):
            with self.assertRaises(psn.PSNRejectedError):
                psn._get(psn.GAME_TROPHIES_URL, "tok", npTitleIds="CUSA00001_00")
            with self.assertRaises(psn.PSNError) as caught:
                psn._get(psn.GAME_TROPHIES_URL, "tok", npTitleIds="CUSA00001_00")
        self.assertNotIsInstance(caught.exception, psn.PSNRejectedError)

    def test_xbox_achievements_come_with_the_history(self):
        halo = Game.objects.create(name="Halo Infinite", slug="halo-infinite")
        recent = (timezone.now() - timedelta(days=1)).isoformat()
        titles = [
            {"titleId": "1", "name": "Halo Infinite", "type": "Game", "titleHistory": {"lastTimePlayed": recent},
             "achievement": {"currentAchievements": 20, "totalAchievements": 119}},
            {"titleId": "2", "name": "Juego Raro", "type": "Game", "titleHistory": {}},
        ]
        with mock.patch.multiple(
            xbox,
            xbox_tokens=mock.Mock(return_value={"xuid": "2535", "gamertag": "AnaGT", "auth": "a"}),
            played_titles=mock.Mock(return_value=titles),
            minutes_played=mock.Mock(return_value={"1": 120}),
            avatar=mock.Mock(return_value=""),
        ):
            result = xbox.import_library(self.user, "code", "http://testserver/vuelta/")
        self.assertEqual(result["achievements"], 1)
        self.assertEqual(self.achievements_of(halo), (20, 119, False))

    def imported(self, platform, external_id, game, unlocked, total, platinum=False):
        """Título importado de game con sus logros ya leídos."""
        title = ExternalTitle.objects.create(platform=platform, external_id=external_id, name=game.name, game=game)
        row = ImportedTitle(user=self.user, title=title, game=game)
        row.set_achievements(unlocked, total, platinum)
        row.save()

    def test_the_game_page_and_the_profile_show_them(self):
        self.client.force_login(self.user)
        LibraryEntry.objects.create(user=self.user, game=self.hades, status=LibraryEntry.Status.COMPLETED)
        LibraryEntry.objects.create(user=self.user, game=self.portal, status=LibraryEntry.Status.PLAYING)
        self.imported("steam", "1145360", self.hades, 49, 49)
        # Versión de PS5 a medias y de PS4 con el platino: cuenta la de PS4.
        self.imported("psn", "PPSA00001_00", self.hades, 30, 46)
        self.imported("psn", "CUSA00001_00", self.hades, 46, 46, platinum=True)
        self.imported("steam", "620", self.portal, 10, 51)
        response = self.client.get(self.hades.get_absolute_url())
        self.assertContains(response, "Tus logros")
        progress = [(item["label"], item["unlocked"], item["platinum"]) for item in response.context["entry"].achievements]
        self.assertEqual(progress, [("Steam", 49, False), ("PlayStation", 46, True)])
        # Van en su propia tarjeta, aparte del widget de la biblioteca, que HTMX cambia sin tocarlos.
        response = self.client.post(
            reverse("library:set_status", args=[self.portal.pk]), {"status": "completed"}, HTTP_HX_REQUEST="true",
        )
        self.assertNotContains(response, "Tus logros")
        self.assertContains(self.client.get(self.portal.get_absolute_url()), "10 de 51 logros")
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, '<span class="card-trophy is-platinum">', count=1)
        self.assertEqual((response.context["stats"]["platinums"], response.context["stats"]["complete"]), (1, 1))
        # Solo contados (sin leer aún uno a uno), no se pueden desplegar.
        self.assertNotContains(self.client.get(self.hades.get_absolute_url()), "Ver tus logros de")

    def test_your_achievements_one_by_one_on_the_game_page(self):
        self.schema.side_effect = lambda app_id: steam_schema(SCHEMA_TOTALS.get(int(app_id), 0), hidden={1, 49})
        self.import_steam(self.steam_games(), {620: steam_achievements(2, 51, timezone.now() - timedelta(days=10))})
        url = reverse("game_achievements", args=[self.portal.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(self.portal.get_absolute_url()), "Ver tus logros de Steam")
        response = self.client.get(url)
        self.assertContains(response, "<strong>2 de 51</strong>", html=True)
        # Los que tienes, del más reciente al más antiguo; los que te faltan, del más común al más raro y, pasados los
        # primeros, plegados.
        context = response.context
        self.assertEqual([achievement.api_name for achievement in context["unlocked_shown"]], ["ACH_0", "ACH_1"])
        self.assertEqual(context["locked_shown"][0].api_name, "ACH_2")
        self.assertEqual((len(context["locked_shown"]), len(context["locked_more"])), (12, 37))
        self.assertEqual(context["rarest"].api_name, "ACH_1")
        # El oculto que tienes se ve; el que te falta va tapado hasta pulsarlo.
        self.assertContains(response, "<strong>Logro 1</strong>", html=True)
        self.assertContains(response, 'title="Logro oculto: pulsa para ver su nombre">Logro 49</span>')
        self.assertEqual(self.client.get(url, {"orden": "raros"}).context["locked_shown"][0].api_name, "ACH_50")
        in_order = self.client.get(url, {"orden": "juego"}).context["locked_shown"]
        self.assertEqual([achievement.api_name for achievement in in_order[:2]], ["ACH_2", "ACH_3"])
        # De un juego sin logros leídos uno a uno no hay nada que enseñar.
        self.assertEqual(self.client.get(reverse("game_achievements", args=[self.hades.pk])).status_code, 404)

    def test_the_profile_shows_the_latest_and_the_rarest(self):
        self.schema.side_effect = lambda app_id: steam_schema(SCHEMA_TOTALS.get(int(app_id), 0), hidden={1})
        when = timezone.now() - timedelta(days=10)
        self.import_steam(self.steam_games(), {
            620: steam_achievements(2, 51, when), 504230: steam_achievements(1, 31, when - timedelta(days=30)),
        })
        url = reverse("profile", args=["ana"])
        response = self.client.get(url)
        showcase = response.context["achievement_showcase"]
        self.assertEqual(showcase["count"], 3)
        self.assertEqual(
            [(unlock.achievement.title.external_id, unlock.achievement.api_name) for unlock in showcase["latest"]],
            [("620", "ACH_0"), ("620", "ACH_1"), ("504230", "ACH_0")],
        )
        self.assertEqual(showcase["rarest"].achievement.name, "Logro 1")
        # El oculto va tapado para los demás (en «El más raro» y en «Los últimos»), pero no para su dueño.
        covered = 'title="Logro oculto: pulsa para ver su nombre">Logro 1</span>'
        self.assertContains(response, covered, count=2)
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(url), covered)
        # Sin la sección en el escaparate no se pide nada.
        Profile.objects.filter(user=self.user).update(sections=[["logros", False]])
        self.assertIsNone(self.client.get(url).context["achievement_showcase"])


class NoticesTests(TestCase):
    """accounts.notices: que nadie reciba avisos de lo que hace él mismo, las reglas para no repetirlos y que solo
    llegue lo que cada uno deja encendido."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")

    def notify(self, kind, url="/algo/", actor=None, **kwargs):
        """Avisa a ana de algo de tipo kind; devuelve el aviso o None si no se ha creado."""
        return notices.notify(self.ana, kind, "Ha pasado algo.", url, actor=actor, **kwargs)

    def test_every_kind_has_its_rule_and_all_but_reports_their_group(self):
        self.assertEqual(set(notices.REPEAT), set(Notification.Kind))
        grouped = [kind for group in notices.GROUPS.values() for kind in group.kinds]
        self.assertEqual(len(grouped), len(set(grouped)))  # cada tipo, en un solo grupo
        self.assertEqual(set(grouped), set(Notification.Kind) - {Notification.Kind.REPORT})

    def test_nobody_is_notified_of_what_they_do(self):
        self.assertIsNone(self.notify(Notification.Kind.FOLLOW, actor=self.ana))
        self.assertIsNotNone(self.notify(Notification.Kind.FOLLOW, actor=self.luis))

    def test_likes_once_per_person_and_thing_even_after_reading_them(self):
        kind = Notification.Kind.LIST_LIKE
        self.assertIsNotNone(self.notify(kind, actor=self.luis))
        Notification.objects.update(read_at=timezone.now())
        self.assertIsNone(self.notify(kind, actor=self.luis))
        self.assertIsNotNone(self.notify(kind, actor=self.eva))
        self.assertIsNotNone(self.notify(kind, url="/otra/", actor=self.luis))

    def test_comments_again_once_the_previous_one_is_read(self):
        kind = Notification.Kind.POST_COMMENT
        self.assertIsNotNone(self.notify(kind, actor=self.luis))
        self.assertIsNone(self.notify(kind, actor=self.luis))
        self.assertIsNotNone(self.notify(kind, actor=self.eva))
        Notification.objects.update(read_at=timezone.now())
        self.assertIsNotNone(self.notify(kind, actor=self.luis))

    def test_follows_once_per_person_whatever_the_link(self):
        self.assertIsNotNone(self.notify(Notification.Kind.FOLLOW, url="/u/luis/", actor=self.luis))
        self.assertIsNone(self.notify(Notification.Kind.FOLLOW, url="/u/ana/seguidores/", actor=self.luis))

    def test_outdated_reviews_once_until_the_review_is_saved_again(self):
        kind, saved = Notification.Kind.REVIEW_UPDATE, timezone.now()
        self.assertIsNotNone(self.notify(kind, since=saved))
        self.assertIsNone(self.notify(kind, since=saved))
        self.assertIsNotNone(self.notify(kind, since=timezone.now()))  # la ha vuelto a guardar

    def test_prices_and_invitations_always_arrive(self):
        for kind in (Notification.Kind.PRICE, Notification.Kind.LIST_INVITE):
            self.assertIsNotNone(self.notify(kind, actor=self.luis))
            self.assertIsNotNone(self.notify(kind, actor=self.luis))

    def test_what_is_turned_off_does_not_arrive(self):
        self.ana.profile.notification_prefs = {"me_gusta": {"campana": False}}
        self.ana.profile.save()
        for kind in (Notification.Kind.LIKE, Notification.Kind.POST_LIKE, Notification.Kind.LIST_LIKE):
            self.assertIsNone(self.notify(kind, actor=self.luis))
        self.assertIsNotNone(self.notify(Notification.Kind.COMMENT, actor=self.luis))
        # Las denuncias no se pueden apagar ni salen como notificación. Por correo solo pueden llegar las bajadas de
        # precio y, de los retos, que se acaban y cómo han terminado.
        self.ana.profile.notification_prefs = {key: {"campana": False} for key in notices.GROUPS}
        self.ana.profile.save()
        self.assertIsNotNone(self.notify(Notification.Kind.REPORT))
        self.assertFalse(notices.wants(self.ana, Notification.Kind.REPORT, notices.PUSH))
        self.assertTrue(notices.wants(self.ana, Notification.Kind.PRICE, notices.EMAIL))
        self.assertTrue(notices.wants(self.ana, Notification.Kind.CHALLENGE_ENDING, notices.EMAIL))
        self.assertFalse(notices.wants(self.ana, Notification.Kind.CHALLENGE_WON, notices.EMAIL))
        self.assertFalse(notices.wants(self.ana, Notification.Kind.FOLLOW, notices.EMAIL))
        self.assertFalse(notices.wants(self.ana, Notification.Kind.REPORT, notices.EMAIL))

    def test_the_text_is_cut_to_what_fits(self):
        notice = notices.notify(self.ana, Notification.Kind.PRICE, "x" * 400, "/juegos/hades/")
        self.assertEqual(len(notice.text), 300)

    def test_following_someone_who_turned_it_off_does_not_notify(self):
        self.luis.profile.notification_prefs = {"seguidores": {"campana": False}}
        self.luis.profile.save()
        self.client.force_login(self.ana)
        self.client.post(reverse("social:follow", args=["luis"]))
        self.assertTrue(self.ana.following.filter(followed=self.luis).exists())
        self.assertFalse(Notification.objects.filter(user=self.luis).exists())


class NoticePrefsTests(TestCase):
    """La sección «Avisos» de Editar perfil."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")

    def setUp(self):
        self.client.force_login(self.user)

    def prefs(self):
        """Lo que tiene guardado ana en notification_prefs."""
        return Profile.objects.get(user=self.user).notification_prefs

    def test_everything_starts_on(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, '<a href="#avisos">Avisos</a>')
        self.assertContains(response, "Nuevos seguidores")
        self.assertContains(response, "A ana@example.com.")
        rows = response.context["form"].notice_rows
        self.assertEqual(len(rows), len(notices.GROUPS))
        self.assertTrue(all(field.value() for row in rows for field in row if field is not None))

    def test_saves_what_is_turned_off_and_shows_it(self):
        data = {
            "is_public": "on", "avisos": "1",
            **{f"aviso_{key}": "on" for key in notices.GROUPS},
            **{f"notificacion_{key}": "on" for key in notices.GROUPS},
        }
        del data["aviso_me_gusta"]
        del data["notificacion_comentarios"]
        self.client.post(reverse("edit_profile"), data)  # sin correo_precios ni correo_retos: el correo, apagado
        prefs = self.prefs()
        self.assertEqual(prefs["me_gusta"], {"campana": False, "notificacion": True})
        self.assertEqual(prefs["precios"], {"campana": True, "notificacion": True, "correo": False})
        self.assertEqual(prefs["comentarios"], {"campana": True, "notificacion": False})
        self.assertEqual(prefs["retos"], {"campana": True, "notificacion": True, "correo": False})
        form = self.client.get(reverse("edit_profile")).context["form"]
        self.assertFalse(form["aviso_me_gusta"].value())
        self.assertFalse(form["notificacion_comentarios"].value())
        self.assertFalse(form["correo_precios"].value())
        self.assertTrue(form["aviso_seguidores"].value())

    def test_a_form_without_the_section_turns_nothing_off(self):
        self.client.post(reverse("edit_profile"), {"display_name": "Ana", "is_public": "on"})
        self.assertEqual(self.prefs(), {})
        self.assertEqual(Profile.objects.get(user=self.user).display_name, "Ana")

    def test_unsaved_changes_warning_starts_hidden(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, '<span class="unsaved" data-unsaved role="status" hidden>Cambios sin guardar</span>')
        self.assertContains(response, '<button class="btn" type="button" data-discard hidden>Descartar</button>')
        self.assertContains(response, 'window.addEventListener("beforeunload"')


# Las claves VAPID de los tests: las del ejemplo de RFC 6979 (A.2.5), cuya firma se conoce.
RFC_PRIVATE = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
RFC_PUBLIC = bytes.fromhex(
    "04"
    "60FED4BA255A9D31C961EB74C6356D68C049B8923B61FA6CE669622E60F29FB6"
    "7903FE1008B8BC99A41AE9E95628BC64F2F1B20C2D7E9F5177A3C294D4462299"
)
TEST_VAPID = {
    "VAPID_PUBLIC_KEY": vapid.b64url(RFC_PUBLIC),
    "VAPID_PRIVATE_KEY": vapid.b64url(RFC_PRIVATE.to_bytes(32, "big")),
    "VAPID_SUBJECT": "mailto:equipo@nextplay.test",
}
ENDPOINT = "https://fcm.googleapis.com/fcm/send/dispositivo-de-ana"


class VapidTests(TestCase):
    """accounts.vapid: la firma ECDSA P-256 de VAPID, solo con la biblioteca estándar, contra los vectores de RFC 6979."""

    def test_public_key_and_signatures_match_rfc_6979(self):
        self.assertEqual(vapid.public_key(RFC_PRIVATE), RFC_PUBLIC)
        vectors = (
            (b"sample", "EFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716",
             "F7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8"),
            (b"test", "F1ABB023518351CD71D881567B1EA663ED3EFCF6C5132B354F28D3B0B7D38367",
             "019F4113742A2B14BD25926B49C649155F267E60D3814B4C0CC84250E46F0083"),
        )
        for message, r, s in vectors:
            signature = vapid.sign(message, RFC_PRIVATE)
            self.assertEqual(signature.hex().upper(), r + s)
            self.assertTrue(vapid.verify(message, signature, RFC_PUBLIC))
            self.assertFalse(vapid.verify(message + b"!", signature, RFC_PUBLIC))

    def test_generated_keys_are_a_pair(self):
        public, private = vapid.generate_keys()
        self.assertEqual(len(vapid.b64url_decode(public)), 65)
        self.assertTrue(vapid.valid_keys(public, private))
        self.assertFalse(vapid.valid_keys(public, vapid.generate_keys()[1]))
        self.assertFalse(vapid.valid_keys("", ""))
        self.assertFalse(vapid.valid_keys("falsa", "falsa"))

    def test_the_jwt_is_signed_for_the_push_service(self):
        header = vapid.authorization(
            ENDPOINT, "mailto:equipo@nextplay.test", TEST_VAPID["VAPID_PUBLIC_KEY"], TEST_VAPID["VAPID_PRIVATE_KEY"],
        )
        self.assertTrue(header.startswith("vapid t="))
        token, key = header.removeprefix("vapid t=").split(", k=")
        self.assertEqual(key, TEST_VAPID["VAPID_PUBLIC_KEY"])
        head, body, signature = token.split(".")
        claims = json.loads(vapid.b64url_decode(body))
        self.assertEqual(claims["aud"], "https://fcm.googleapis.com")
        self.assertEqual(claims["sub"], "mailto:equipo@nextplay.test")
        self.assertLessEqual(claims["exp"] - time.time(), 24 * 3600)
        self.assertEqual(json.loads(vapid.b64url_decode(head)), {"typ": "JWT", "alg": "ES256"})
        self.assertTrue(vapid.verify(f"{head}.{body}".encode(), vapid.b64url_decode(signature), RFC_PUBLIC))

    def test_the_command_prints_the_lines_for_env(self):
        out, err = io.StringIO(), io.StringIO()
        call_command("vapid_keys", stdout=out, stderr=err)
        lines = dict(line.split("=", 1) for line in out.getvalue().split())
        self.assertTrue(vapid.valid_keys(lines["VAPID_PUBLIC_KEY"], lines["VAPID_PRIVATE_KEY"]))
        self.assertIn(".env", err.getvalue())


@override_settings(**TEST_VAPID)
class PushTests(TestCase):
    """Los avisos push (accounts.push y sus vistas): activarlos en un dispositivo, mandarlos firmados y sin contenido, lo
    que enseña el dispositivo al despertarlo y cuándo no se manda nada."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")

    def setUp(self):
        push._queued.clear()
        self.client.force_login(self.ana)

    def tearDown(self):
        push._queued.clear()

    def device(self, user=None, endpoint=ENDPOINT, **fields):
        """Un dispositivo con los avisos activados (de ana, si no se dice otra cosa)."""
        return PushSubscription.objects.create(user=user or self.ana, endpoint=endpoint, auth="secreto", **fields)

    def subscribe(self, endpoint=ENDPOINT, auth="secreto", user_agent=""):
        """Lo que manda el navegador al activarlos en Editar perfil."""
        body = json.dumps({"endpoint": endpoint, "keys": {"auth": auth, "p256dh": "clave"}})
        return self.client.post(
            reverse("push_subscribe"), body, content_type="application/json", HTTP_USER_AGENT=user_agent,
        )

    def pending(self, endpoint=ENDPOINT, auth="secreto"):
        """Lo que pide el service worker al despertarlo un aviso push (sin sesión)."""
        body = json.dumps({"endpoint": endpoint, "auth": auth})
        return self.client_class().post(reverse("push_pending"), body, content_type="application/json")

    def test_only_known_push_services_are_accepted(self):
        for endpoint in (ENDPOINT, "https://updates.push.services.mozilla.com/wpush/v2/x", "https://web.push.apple.com/x"):
            self.assertTrue(push.allowed_endpoint(endpoint), endpoint)
        for endpoint in ("http://fcm.googleapis.com/x", "https://localhost:8000/admin/", "https://evilfcm.googleapis.com.evil.test/", ""):
            self.assertFalse(push.allowed_endpoint(endpoint), endpoint)
        self.assertEqual(self.subscribe("https://localhost:8000/admin/").status_code, 400)
        self.assertFalse(PushSubscription.objects.exists())

    def test_subscribing_saves_the_device_from_now_on(self):
        old = notices.notify(self.ana, Notification.Kind.FOLLOW, "Luis te sigue.", "/u/luis/", actor=self.luis)
        agent = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
        self.assertEqual(self.subscribe(user_agent=agent).status_code, 201)
        device = PushSubscription.objects.get()
        self.assertEqual((device.user, device.auth, device.device), (self.ana, "secreto", "Chrome en Android"))
        self.assertEqual(device.last_notification_id, old.pk)  # lo que ya había no se manda
        # El mismo navegador vuelve a decirlo: no cambia nada. Con otra cuenta, pasa a ser de esa.
        self.assertEqual(self.subscribe(user_agent=agent).status_code, 200)
        self.client.force_login(self.luis)
        self.subscribe()
        self.assertEqual(PushSubscription.objects.get().user, self.luis)

    def test_unsubscribing_and_removing_a_device(self):
        here, other = self.device(), self.device(endpoint=f"{ENDPOINT}-2")
        theirs = self.device(user=self.luis, endpoint=f"{ENDPOINT}-3")
        body = json.dumps({"endpoint": here.endpoint})
        self.client.post(reverse("push_unsubscribe"), body, content_type="application/json")
        self.assertFalse(PushSubscription.objects.filter(pk=here.pk).exists())
        response = self.client.post(reverse("push_remove", args=[other.pk]))
        self.assertRedirects(response, f"{reverse('edit_profile')}#dispositivos", fetch_redirect_response=False)
        self.client.post(reverse("push_remove", args=[theirs.pk]))  # el de otro no se toca
        self.assertEqual(list(PushSubscription.objects.all()), [theirs])

    def test_sending_is_signed_and_empty_and_forgets_expired_devices(self):
        device = self.device()
        with mock.patch("accounts.push.requests.post", return_value=fake_response(201)) as post:
            self.assertTrue(push.send(device))
        args, kwargs = post.call_args
        self.assertEqual((args[0], kwargs["data"]), (ENDPOINT, b""))
        headers = kwargs["headers"]
        self.assertEqual((headers["TTL"], headers["Topic"], headers["Urgency"]), (str(push.TTL), "avisos", "normal"))
        token = headers["Authorization"].removeprefix("vapid t=").split(", k=")[0]
        head, body, signature = token.split(".")
        self.assertTrue(vapid.verify(f"{head}.{body}".encode(), vapid.b64url_decode(signature), RFC_PUBLIC))
        self.assertIsNotNone(PushSubscription.objects.get().last_push_at)
        with mock.patch("accounts.push.requests.post", return_value=fake_response(500, text="error")):
            self.assertFalse(push.send(device))
        self.assertTrue(PushSubscription.objects.exists())
        with mock.patch("accounts.push.requests.post", return_value=fake_response(410)):
            self.assertFalse(push.send(device))
        self.assertFalse(PushSubscription.objects.exists())

    def test_new_notices_are_sent_after_saving_them(self):
        self.device()
        with mock.patch.object(push, "_submit") as submit, self.captureOnCommitCallbacks(execute=True):
            notices.notify(self.ana, Notification.Kind.FOLLOW, "Luis te sigue.", "/u/luis/", actor=self.luis)
            notices.notify(self.ana, Notification.Kind.POST_LIKE, "A Luis le gusta.", "/p/1/", actor=self.luis)
        # Los dos viajan en el mismo envío: el dispositivo enseña todo lo que tenga pendiente.
        submit.assert_called_once_with(push._in_background, self.ana.pk)

    def test_nothing_is_sent_without_devices_keys_or_wish(self):
        with mock.patch.object(push, "_submit") as submit, self.captureOnCommitCallbacks(execute=True):
            notices.notify(self.ana, Notification.Kind.FOLLOW, "Luis te sigue.", "/u/luis/", actor=self.luis)
            self.device()
            self.ana.profile.notification_prefs = {"seguidores": {"notificacion": False}}
            self.ana.profile.save()
            notices.notify(self.ana, Notification.Kind.FOLLOW, "Eva te sigue.", "/u/eva/", actor=self.ana_friend())
            notices.notify(self.ana, Notification.Kind.REPORT, "Denuncia.", "/admin/")
            with override_settings(VAPID_PUBLIC_KEY="", VAPID_PRIVATE_KEY=""):
                notices.notify(self.ana, Notification.Kind.POST_LIKE, "A Luis le gusta.", "/p/1/", actor=self.luis)
        submit.assert_not_called()

    def ana_friend(self):
        """Una tercera persona, para avisos de gente distinta."""
        return User.objects.create_user("eva", "eva@example.com", "x")

    def test_delivering_wakes_every_device_of_the_user(self):
        self.device(), self.device(endpoint=f"{ENDPOINT}-2"), self.device(user=self.luis, endpoint=f"{ENDPOINT}-3")
        with mock.patch("accounts.push.requests.post", return_value=fake_response(201)) as post:
            self.assertEqual(push.deliver(self.ana.pk), 2)
        self.assertEqual(post.call_count, 2)

    def test_the_device_shows_what_it_has_not_shown_yet(self):
        device = self.device()
        game = Game.objects.create(name="Hades", slug="hades", cover_image_id="abc")
        notices.notify(self.ana, Notification.Kind.PRICE, "Hades ha bajado a 9,99 €.", "/juegos/hades/", game=game)
        notices.notify(self.ana, Notification.Kind.POST_LIKE, "A Luis le gusta.", "/p/1/", actor=self.luis)
        self.ana.profile.notification_prefs = {"me_gusta": {"notificacion": False}}
        self.ana.profile.save()
        response = self.pending()
        self.assertEqual(response.status_code, 200)
        shown = response.json()["avisos"]
        # El «me gusta» no, porque ahora no lo quiere como notificación.
        self.assertEqual([(item["title"], item["body"], item["url"]) for item in shown], [
            ("Bajada de precio", "Hades ha bajado a 9,99 €.", "/juegos/hades/"),
        ])
        self.assertIn("abc", shown[0]["icon"])
        # La siguiente vez no los repite.
        self.assertEqual(self.pending().json()["avisos"], [])
        self.assertGreater(PushSubscription.objects.get(pk=device.pk).last_notification_id, 0)

    def test_the_device_has_to_prove_who_it_is(self):
        self.device()
        notices.notify(self.ana, Notification.Kind.FOLLOW, "Luis te sigue.", "/u/luis/", actor=self.luis)
        self.assertEqual(self.pending(auth="otro").status_code, 404)
        self.assertEqual(self.pending(endpoint=f"{ENDPOINT}-falso").status_code, 404)
        self.assertEqual(len(self.pending().json()["avisos"]), 1)

    def test_a_test_from_edit_profile(self):
        self.device()
        body = json.dumps({"endpoint": ENDPOINT})
        with mock.patch("accounts.push.requests.post", return_value=fake_response(201)):
            response = self.client.post(reverse("push_test"), body, content_type="application/json")
        self.assertEqual(response.json(), {"ok": True})
        shown = self.pending().json()["avisos"]
        self.assertEqual(shown[0]["body"], "Así te llegarán los avisos a este dispositivo.")
        self.assertEqual(self.pending().json()["avisos"], [])
        response = self.client.post(reverse("push_test"), json.dumps({"endpoint": "x"}), content_type="application/json")
        self.assertEqual(response.status_code, 404)

    def test_edit_profile_lists_the_devices_and_offers_to_activate_this_one(self):
        self.device(device="Chrome en Android")
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, 'id="dispositivos"')
        self.assertContains(response, f'data-vapid-key="{TEST_VAPID["VAPID_PUBLIC_KEY"]}"')
        self.assertContains(response, "Chrome en Android")
        self.assertContains(response, "Activar en este dispositivo")
        self.assertNotContains(self.client.get(reverse("notifications")), "Actívalos en Editar perfil")

    @override_settings(VAPID_PUBLIC_KEY="", VAPID_PRIVATE_KEY="")
    def test_without_keys_it_is_soon_and_only_staff_reads_why(self):
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, "Pronto podrás recibir los avisos en el móvil")
        self.assertNotContains(response, "data-push ")
        self.assertNotContains(response, "VAPID_PUBLIC_KEY")
        self.assertEqual(self.subscribe().status_code, 503)
        User.objects.filter(pk=self.ana.pk).update(is_staff=True)
        self.assertContains(self.client.get(reverse("edit_profile")), "VAPID_PUBLIC_KEY")

    def test_notifications_page_suggests_activating_them(self):
        self.assertContains(self.client.get(reverse("notifications")), "Actívalos en Editar perfil")

    def test_challenge_notices_also_go_by_email(self):
        notices.notify(self.ana, Notification.Kind.CHALLENGE_ENDING, "Te quedan 2 días para el reto «Mayo».", "/retos/1/")
        notices.notify(self.ana, Notification.Kind.CHALLENGE_WON, "¡Has conseguido el reto «Mayo»!", "/retos/1/")
        notices.notify(self.ana, Notification.Kind.PRICE, "Hades ha bajado.", "/juegos/hades/")  # van en su propio correo
        self.assertEqual([message.subject for message in mail.outbox], ["Te quedan 2 días para el reto «Mayo»."])
        self.assertIn("http://localhost:8000/retos/1/", mail.outbox[0].body)
        self.assertIn("/cuenta/perfil/#avisos", mail.outbox[0].body)
        self.ana.profile.notification_prefs = {"retos": {"correo": False}}
        self.ana.profile.save()
        notices.notify(self.ana, Notification.Kind.CHALLENGE_RESULT, "El reto «Mayo» ha terminado.", "/retos/1/")
        self.assertEqual(len(mail.outbox), 1)


class AppTests(TestCase):
    """NextPlay como aplicación: el manifiesto, el service worker y Sin conexión."""

    def test_the_manifest_names_icons_and_shortcuts(self):
        response = self.client.get(reverse("manifest"))
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        data = response.json()
        self.assertEqual((data["name"], data["display"], data["start_url"], data["lang"]), ("NextPlay", "standalone", "/", "es"))
        self.assertEqual({icon["purpose"] for icon in data["icons"]}, {"any", "maskable"})
        self.assertIn(reverse("library:next"), [shortcut["url"] for shortcut in data["shortcuts"]])
        self.assertContains(self.client.get(reverse("home")), f'<link rel="manifest" href="{reverse("manifest")}">')

    def test_the_service_worker_is_served_from_the_root(self):
        response = self.client.get(reverse("service_worker"))
        self.assertEqual(reverse("service_worker"), "/sw.js")
        self.assertEqual(response["Content-Type"], "application/javascript")
        self.assertIn("no-cache", response["Cache-Control"])
        # Con re y no partiendo por líneas: en Windows, git puede dejar la plantilla con CRLF.
        config = json.loads(re.search(r"var CONFIG = (\{.*?\});", response.content.decode()).group(1))
        self.assertEqual(config["offline"], reverse("offline"))
        self.assertIn(reverse("offline"), config["precache"])
        self.assertEqual(config["pending"], reverse("push_pending"))
        self.assertEqual(len(config["version"]), 12)

    def test_offline_page_needs_no_session(self):
        response = self.client.get(reverse("offline"))
        self.assertContains(response, "Sin conexión")
        self.assertNotContains(response, "account-menu")


# Lo que exporta Playnite (Library Exporter Advanced) con Windows y Playnite en castellano: el tiempo en segundos, las
# fechas con el día delante y la nota sobre 100. La descripción, con celdas larguísimas, no puede ser ningún campo.
PLAYNITE_CSV = (
    "﻿Nombre,Fuentes,Tiempo jugado,Jugado por última vez,Estado de finalización,Puntuación del usuario,Descripción\n"
    'Hades,Epic,36000,01/03/2026 18:54:03,Completado,85,"' + "Un roguelike de dioses griegos. " * 20 + '"\n'
    "Control,GOG,0,,,,\n"
    "Celeste,Epic,7200,15/02/2026 10:00:00,Completado,70,\n"
    "Juego Raro,Epic,3600,,,,\n"
    "Portal 2,Steam,18000,,Completado,,\n"
    ",,,,,,\n"
    ",Epic,60,,,,\n"
)


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class FileImportTests(TestCase):
    """Importar desde un archivo (accounts.csv_import y su pantalla): el CSV de Playnite y el de otros trackers."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        pc = Platform.objects.create(name="PC (Microsoft Windows)", slug="win")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.control = Game.objects.create(name="Control", slug="control")
        cls.celeste = Game.objects.create(name="Celeste", slug="celeste")
        for game in (cls.hades, cls.control, cls.celeste):
            game.platforms.set([pc])

    def items(self, text=PLAYNITE_CSV):
        """Las filas de text como las lee NextPlay con las columnas que reconoce solo."""
        headers, rows = csv_import.read(text.encode("utf-8"))
        mapping = csv_import.guess(headers)
        unit = csv_import.guess_unit(rows, mapping["time"])
        return csv_import.interpret(rows, mapping, unit, csv_import.guess_scale(rows, mapping["rating"]))

    def test_reads_playnite_in_spanish_and_recognizes_every_column(self):
        headers, rows = csv_import.read(PLAYNITE_CSV.encode("utf-8"))
        self.assertNotIn("Descripción", headers)
        self.assertEqual(len(rows), 6)  # la fila vacía del todo no cuenta
        mapping = csv_import.guess(headers)
        self.assertEqual(mapping, {
            "name": "Nombre", "store": "Fuentes", "time": "Tiempo jugado", "last": "Jugado por última vez",
            "status": "Estado de finalización", "rating": "Puntuación del usuario",
        })
        self.assertEqual(csv_import.guess_unit(rows, mapping["time"]), "segundos")
        self.assertEqual(csv_import.guess_scale(rows, mapping["rating"]), "100")
        hades, control, _, _, portal, nameless = self.items()
        self.assertEqual((hades["platform"], hades["minutes"], hades["hours"]), ("epic", 600, 10.0))
        self.assertEqual(hades["last_played"], timezone.make_aware(datetime(2026, 3, 1, 18, 54, 3)))
        # Completado, y 85 sobre 100 son cuatro estrellas y media.
        self.assertEqual((hades["status"], hades["rating"], hades["stars"]), ("completed", 9, 4.5))
        self.assertEqual((control["platform_label"], control["minutes"], control["status"]), ("GOG", 0, None))
        self.assertEqual(portal["skip"], "Steam: se importa desde tu cuenta")
        self.assertEqual(nameless["skip"], "Sin nombre")

    def test_english_playnite_and_other_trackers(self):
        headers = ["Name", "Sources", "Platforms", "Time Played", "Last Played", "Completion Status", "User Score"]
        self.assertEqual(csv_import.guess(headers), {
            "name": "Name", "store": "Sources", "time": "Time Played", "last": "Last Played",
            "status": "Completion Status", "rating": "User Score",
        })
        # Punto y coma, Latin-1 y horas con coma decimal, como lo guarda Excel en España.
        headers, rows = csv_import.read("Título;Plataforma;Horas;Nota\nCañón;GOG;12,5;4\n".encode("latin-1"))
        mapping = csv_import.guess(headers)
        self.assertEqual(
            (mapping["name"], mapping["store"], mapping["time"], mapping["rating"]), ("Título", "Plataforma", "Horas", "Nota"),
        )
        self.assertEqual(rows[0]["Título"], "Cañón")
        self.assertEqual((csv_import.guess_unit(rows, "Horas"), csv_import.parse_time("12,5", "horas")), ("horas", 750))
        self.assertEqual(csv_import.guess_scale(rows, "Nota"), "5")
        # Otras formas del tiempo: «horas:minutos:segundos», minutos dichos en la cabecera y segundos sin decirlo.
        self.assertEqual(csv_import.guess_unit([{"t": "12:30:00"}], "t"), "hms")
        self.assertEqual(csv_import.parse_time("12:30:00", "hms"), 750)
        self.assertEqual(csv_import.guess_unit([{"Minutes played": "90"}], "Minutes played"), "minutos")
        self.assertEqual(csv_import.guess_unit([{"Playtime": "93600"}], "Playtime"), "segundos")
        for bad in (b"", b"   \n", b",,\n1,2\n"):
            with self.assertRaises(csv_import.CSVError):
                csv_import.read(bad)

    def test_states_stores_and_dates(self):
        self.assertEqual(csv_import.status_of("Not Played"), LibraryEntry.Status.BACKLOG)
        self.assertEqual(csv_import.status_of("Sin jugar"), LibraryEntry.Status.BACKLOG)
        self.assertEqual(csv_import.status_of("Beaten"), LibraryEntry.Status.COMPLETED)
        self.assertEqual(csv_import.status_of("Abandoned"), LibraryEntry.Status.DROPPED)
        self.assertEqual(csv_import.status_of("Played"), LibraryEntry.Status.PLAYED)
        self.assertIsNone(csv_import.status_of("Wishlist"))
        self.assertEqual(csv_import.store_of("EA app"), "ea")
        self.assertEqual(csv_import.store_of("Ubisoft Connect"), "ubisoft")
        self.assertEqual(csv_import.store_of("itch.io"), "otras")
        self.assertEqual(csv_import.store_of("", "gog"), "gog")
        # Con el mes delante lo dice el AM/PM o un número de más de 12; si no hay pistas, el día va delante.
        self.assertTrue(csv_import.month_first(["11/12/2025 6:54:03 PM"]))
        self.assertTrue(csv_import.month_first(["03/25/2025"]))
        self.assertFalse(csv_import.month_first(["25/03/2025", "05/03/2025"]))
        self.assertEqual(
            csv_import.parse_when("11/12/2025 6:54:03 PM", True), timezone.make_aware(datetime(2025, 11, 12, 18, 54, 3)),
        )
        self.assertEqual(csv_import.parse_when("2025-11-12"), timezone.make_aware(datetime(2025, 11, 12, 12)))
        # Sin pistas, una fecha que con el día delante saldría en el futuro se lee con el mes delante.
        now = timezone.make_aware(datetime(2026, 11, 20))
        with mock.patch.object(csv_import.timezone, "now", return_value=now):
            self.assertTrue(csv_import.month_first(["11/12/2026 10:00"]))
            self.assertFalse(csv_import.month_first(["11/10/2026 10:00"]))

    def test_import_adds_games_with_hours_and_keeps_what_you_had(self):
        celeste = LibraryEntry.objects.create(user=self.user, game=self.celeste, status=LibraryEntry.Status.PLAYING)
        result = csv_import.import_items(self.user, self.items())
        self.assertEqual(
            (result["added"], result["updated"], result["unmatched"], result["skipped"]), (2, 1, 1, 2),
        )
        self.assertEqual(sorted(result["platforms"]), ["Epic Games", "GOG"])
        hades = LibraryEntry.objects.get(user=self.user, game=self.hades)
        # Las horas, en su plataforma; el estado y la nota del archivo, porque es nuevo; la fecha de completado, la de
        # su última partida.
        self.assertEqual((hades.minutes_on("epic"), hades.playtime_minutes, hades.total_minutes), (600, 600, 600))
        self.assertEqual((hades.status, hades.rating), (LibraryEntry.Status.COMPLETED, 9))
        self.assertEqual(hades.completed_at, timezone.make_aware(datetime(2026, 3, 1, 18, 54, 3)))
        self.assertEqual(hades.hours_by_platform[0]["name"], "Epic Games")
        # Sin horas ni partida entra como «Pendiente»: Playnite lista también lo que nunca se ha abierto.
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.control).status, LibraryEntry.Status.BACKLOG)
        # Lo que ya tenías se queda como estaba, con las horas de la tienda sumadas.
        celeste.refresh_from_db()
        self.assertEqual((celeste.status, celeste.rating, celeste.minutes_on("epic")), ("playing", None, 120))
        # Lo que no se encuentra queda para emparejarlo a mano, como lo de PlayStation.
        rare = ImportedTitle.objects.get(user=self.user, title__game__isnull=True)
        self.assertEqual((rare.title.platform, rare.title.external_id, rare.minutes), ("epic", "name:juego raro", 60))
        # Una sola actividad para todo el archivo, con lo que trajo de cada tienda (no una tarjeta por tienda).
        imported = Activity.objects.get(user=self.user, kind=Activity.Kind.IMPORT)
        self.assertEqual((imported.import_count, imported.import_sources), (2, "Epic Games y GOG"))

        # Al volver a importarlo con más horas, la subida es una sesión de juego de esa tienda.
        csv_import.import_items(self.user, self.items(PLAYNITE_CSV.replace("Hades,Epic,36000", "Hades,Epic,39600")))
        session = PlaySession.objects.get(user=self.user, game=self.hades)
        self.assertEqual((session.platform, session.minutes), ("epic", 60))

    def test_file_hours_are_not_verified(self):
        csv_import.import_items(self.user, self.items())
        entry = LibraryEntry.objects.get(user=self.user, game=self.hades)
        review = Review(user=self.user, game=self.hades, text="Muy bueno")
        review.snapshot(entry)
        self.assertEqual((review.status, review.hours, review.hours_sources), ("completed", None, ""))
        self.assertEqual(self.hades.community_rating()["verified_count"], 0)
        LibraryEntry.objects.filter(pk=entry.pk).update(steam_playtime_minutes=120)
        entry.refresh_from_db()
        review.snapshot(entry)
        self.assertEqual((review.hours, review.hours_sources), (Decimal("2.0"), "steam"))
        self.assertEqual(self.hades.community_rating()["verified_count"], 1)

    def test_page_upload_review_and_import(self):
        self.assertRedirects(
            self.client.get(reverse("import_file")), f"{reverse('login')}?next={reverse('import_file')}",
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("import_file"))
        self.assertContains(response, "Library Exporter Advanced")
        response = self.client.post(reverse("import_file"), {"paso": "subir", "archivo": SimpleUploadedFile("vacio.csv", b"  \n")})
        self.assertContains(response, "El archivo está vacío.")

        upload = SimpleUploadedFile("playnite.csv", PLAYNITE_CSV.encode("utf-8"), content_type="text/csv")
        response = self.client.post(reverse("import_file"), {"paso": "subir", "archivo": upload})
        self.assertContains(response, '<option value="Tiempo jugado" selected>Tiempo jugado</option>', html=True)
        self.assertContains(response, '<option value="segundos" selected>En segundos (Playnite)</option>', html=True)
        self.assertContains(response, "Se importarán <strong>4</strong> juegos")
        self.assertContains(response, "Steam: se importa desde tu cuenta")
        self.assertNotContains(response, "Descripción")
        stored = self.client.session[importar_archivo.SESSION_KEY]
        self.assertEqual(stored["mapping"]["store"], "Fuentes")

        # Sin la columna de la tienda, las filas van a la que se elija para ellas.
        data = {f"col_{field}": header for field, header in stored["mapping"].items()}
        response = self.client.post(reverse("import_file"), {**data, "col_store": "", "tienda": "gog", "paso": "revisar"})
        self.assertContains(response, "GOG · 5")
        response = self.client.post(reverse("import_file"), {**data, "col_name": "", "paso": "importar"})
        self.assertContains(response, "Elige qué columna tiene el nombre de cada juego.")

        response = self.client.post(reverse("import_file"), {**data, "paso": "importar"}, follow=True)
        self.assertRedirects(response, reverse("profile", args=["ana"]))
        self.assertContains(response, "playnite.csv: 3 juegos añadidos y 2 filas sin importar. 1 no se encontró en el catálogo")
        self.assertContains(response, reverse("imported_titles"))
        self.assertNotIn(importar_archivo.SESSION_KEY, self.client.session)
        self.assertEqual(LibraryEntry.objects.filter(user=self.user).count(), 3)

    def test_linked_accounts_lead_to_the_page(self):
        self.client.force_login(self.user)
        for page in (reverse("edit_profile"), reverse("profile", args=["ana"])):
            self.assertContains(self.client.get(page), f'href="{reverse("import_file")}"')


class AutoBannerTests(TestCase):
    """La cabecera «Lo que estoy jugando» y el color del perfil sacado de la cabecera (accounts.banner)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        art = {"id": "arthades", "w": 1920, "h": 1080, "type": igdb.KEY_ART_WITHOUT_LOGO}
        cls.hades = Game.objects.create(name="Hades", slug="hades", cover_image_id="cohades", media={"arts": [art]})
        cls.celeste = Game.objects.create(name="Celeste", slug="celeste", cover_image_id="coceleste")
        cls.doom = Game.objects.create(name="Doom", slug="doom")

    def setUp(self):
        cache.clear()

    def entry(self, game, status, days_ago=None):
        """Mete game en la biblioteca con status y, si days_ago, una hora de Steam jugada hace esos días."""
        played = timezone.now() - timedelta(days=days_ago) if days_ago is not None else None
        return LibraryEntry.objects.create(
            user=self.user, game=game, status=status, steam_playtime_minutes=60 if played else None,
            steam_last_played=played,
        )

    def playing_profile(self, **fields):
        """El perfil de ana con la cabecera «Lo que estoy jugando» (y fields)."""
        profile = Profile.objects.get(user=self.user)
        profile.banner_mode = Profile.BannerMode.PLAYING
        for name, value in fields.items():
            setattr(profile, name, value)
        profile.save()
        return profile

    def test_the_game_is_what_you_play_now(self):
        self.assertIsNone(banner.playing_game(self.user))
        self.entry(self.doom, LibraryEntry.Status.PLAYED, days_ago=60)
        self.assertIsNone(banner.playing_game(self.user))  # hace demasiado
        LibraryEntry.objects.filter(game=self.doom).delete()
        self.entry(self.doom, LibraryEntry.Status.PLAYED, days_ago=3)
        self.assertEqual(banner.playing_game(self.user), self.doom)  # sin nada en «Jugando», lo último jugado
        celeste = self.entry(self.celeste, LibraryEntry.Status.PLAYING)
        self.assertEqual(banner.playing_game(self.user), self.celeste)  # «Jugando» va antes, aunque no tenga partidas
        self.entry(self.hades, LibraryEntry.Status.PLAYING, days_ago=1)
        self.assertEqual(banner.playing_game(self.user), self.hades)  # y en «Jugando», la última partida
        # Celeste puesta en «Jugando» a mano hace un momento: cuenta como jugada ahora, por delante de la partida de ayer...
        LibraryEntry.objects.filter(pk=celeste.pk).update(marked_playing_at=timezone.now())
        self.assertEqual(banner.playing_game(self.user), self.celeste)
        # ...pero no si fue hace una semana.
        LibraryEntry.objects.filter(pk=celeste.pk).update(marked_playing_at=timezone.now() - timedelta(days=7))
        self.assertEqual(banner.playing_game(self.user), self.hades)

    def test_refresh_puts_the_game_its_art_and_its_color(self):
        profile = self.playing_profile(accent_from_banner=True, banner_x=10, banner_zoom=180)
        self.entry(self.hades, LibraryEntry.Status.PLAYING, days_ago=1)
        with mock.patch.object(banner, "banner_color", return_value="#c04040"):
            self.assertTrue(banner.refresh_playing(profile))
        profile.refresh_from_db()
        self.assertEqual((profile.banner_game, profile.banner_art), (self.hades, "arthades"))
        self.assertEqual((profile.banner_x, profile.banner_zoom, profile.accent_color), (50, 100, "#c04040"))
        self.assertIn("arthades", profile.banner_url)
        self.assertFalse(profile.banner_blurred)
        self.assertFalse(banner.refresh_playing(profile))  # sin cambios, no vuelve a hacer nada
        profile.banner_mode = Profile.BannerMode.GRADIENT
        self.assertFalse(banner.refresh_playing(profile))  # con otra cabecera, no la toca

    def test_a_game_without_art_shows_its_blurred_cover(self):
        profile = self.playing_profile()
        self.entry(self.celeste, LibraryEntry.Status.PLAYING)
        banner.refresh_playing(profile)
        self.assertEqual((profile.banner_game, profile.banner_art), (self.celeste, ""))
        self.assertIn("coceleste", profile.banner_url)
        self.assertTrue(profile.banner_blurred)

    def test_status_change_and_import_move_it(self):
        self.playing_profile()
        self.client.force_login(self.user)
        self.entry(self.doom, LibraryEntry.Status.PLAYING, days_ago=0)
        # Una partida antigua de Celeste no importa: ponerla en «Jugando» a mano cuenta como jugarla ahora.
        LibraryEntry.objects.create(
            user=self.user, game=self.celeste, status=LibraryEntry.Status.PLAYED,
            steam_playtime_minutes=90, steam_last_played=timezone.now() - timedelta(days=400),
        )
        self.client.post(reverse("library:set_status", args=[self.celeste.pk]), {"status": "playing"})
        self.assertEqual(Profile.objects.get(user=self.user).banner_game, self.celeste)
        # Y sigue saliendo al guardar Editar perfil, que vuelve a mirarlo.
        self.client.post(reverse("edit_profile"), {"display_name": "Ana", "is_public": "on", "banner_mode": "playing"})
        self.assertEqual(Profile.objects.get(user=self.user).banner_game, self.celeste)
        # Dos días después, una importación con una partida de ayer: Hades pasa delante.
        LibraryEntry.objects.filter(game=self.celeste).update(marked_playing_at=timezone.now() - timedelta(days=2))
        LibraryEntry.objects.filter(game=self.doom).update(last_played=timezone.now() - timedelta(days=3))
        played = (timezone.now() - timedelta(days=1)).strftime("%d/%m/%Y %H:%M:%S")
        text = f"Nombre,Fuentes,Tiempo jugado,Jugado por última vez\nHades,Epic,7200,{played}\n"
        headers, rows = csv_import.read(text.encode("utf-8"))
        with override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET=""):
            csv_import.import_items(self.user, csv_import.interpret(rows, csv_import.guess(headers), "segundos"))
        self.assertEqual(Profile.objects.get(user=self.user).banner_game, self.hades)

    def test_dominant_color_skips_greys_and_reads_on_dark(self):
        import colorsys

        def png(image):
            """La imagen en PNG."""
            buffer = io.BytesIO()
            image.save(buffer, "PNG")
            return buffer.getvalue()

        image = Image.new("RGB", (100, 100), (128, 128, 128))
        image.paste((20, 60, 160), (0, 0, 60, 100))  # un azul oscuro sobre gris
        color = banner.dominant_color(png(image))
        red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(blue, max(red, green))  # sigue siendo azul
        _, lightness, saturation = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
        self.assertGreaterEqual(round(lightness, 2), banner.MIN_LIGHTNESS)  # aclarado para leerse sobre el fondo
        self.assertGreaterEqual(round(saturation, 2), banner.MIN_SATURATION)
        self.assertEqual(banner.dominant_color(png(Image.new("RGB", (40, 40), (90, 90, 90)))), "")
        # Una imagen apagada, de grises azulados y negros (como el arte de The Witcher 3): un azul, no nada.
        night = Image.new("RGB", (100, 100), (11, 8, 14))
        night.paste((70, 76, 79), (0, 0, 70, 100))
        red, green, blue = (int(banner.dominant_color(png(night))[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(blue, red)
        self.assertEqual(banner.dominant_color(b"no es una imagen"), "")

    def test_banner_color_reads_the_igdb_thumbnail_once(self):
        profile = self.playing_profile(banner_game=self.hades, banner_art="arthades")
        image = Image.new("RGB", (60, 30), (200, 40, 40))
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        answer = mock.Mock(content=buffer.getvalue(), raise_for_status=mock.Mock())
        with mock.patch("accounts.banner.requests.get", return_value=answer) as get:
            first, second = banner.banner_color(profile), banner.banner_color(profile)
        self.assertEqual(first, second)
        self.assertTrue(first.startswith("#"))
        self.assertEqual(get.call_count, 1)  # la segunda vez, de la caché
        self.assertIn("arthades", get.call_args.args[0])
        profile.banner_mode = Profile.BannerMode.GRADIENT
        self.assertEqual(banner.banner_color(profile), "")

    def test_edit_profile_offers_it_and_saves_it(self):
        self.entry(self.hades, LibraryEntry.Status.PLAYING, days_ago=1)
        self.client.force_login(self.user)
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, "Lo que estoy jugando")
        self.assertContains(response, "Ahora sale <strong>Hades</strong>")
        self.assertContains(response, "Sacarlo de la cabecera")
        data = {"display_name": "Ana", "is_public": "on", "banner_mode": "playing", "accent_from_banner": "on"}
        with mock.patch.object(banner, "banner_color", return_value="#3f7fd0"):
            self.client.post(reverse("edit_profile"), data)
            preview = self.client.post(reverse("profile_preview"), data)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(
            (profile.banner_mode, profile.banner_game, profile.banner_art, profile.accent_color, profile.accent_from_banner),
            ("playing", self.hades, "arthades", "#3f7fd0", True),
        )
        self.assertContains(preview, "arthades")


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class PlayniteSyncTests(TestCase):
    """La extensión NextPlay Sync de Playnite: su código, su descarga y la dirección que recibe la biblioteca
    (accounts.playnite y accounts.views.sincronizar_playnite)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.hades.platforms.set([Platform.objects.create(name="PC (Microsoft Windows)", slug="win")])

    def send(self, token, payload):
        """Manda payload a la dirección de la extensión con el código token, como lo hace NextPlayClient."""
        return self.client.post(
            reverse("playnite_api"), json.dumps(payload), content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    def library(self, playtime=36000, kind="biblioteca"):
        """Lo que manda la extensión: Hades de Epic (terminado y con un 90), Portal 2 de Steam, un juego sin tienda y
        otro de GOG con una fecha que no se entiende."""
        played = (timezone.now() - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"version": 1, "kind": kind, "games": [
            {
                "id": "a", "name": "Hades", "source": "Epic", "platforms": ["PC (Windows)"], "playtime": playtime,
                "last_activity": played, "completion_status": "Completed", "user_score": 90, "hidden": False,
            },
            {"id": "b", "name": "Portal 2", "source": "Steam", "playtime": 600, "last_activity": None},
            {"id": "c", "name": "Juego Casero", "source": "", "playtime": 120, "user_score": None},
            {"id": "d", "name": "Raro", "source": "GOG", "playtime": 60, "last_activity": "no es una fecha"},
        ]}

    def test_the_code_is_shown_once_and_only_its_fingerprint_is_kept(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("playnite_token"), follow=True)
        token = response.context["playnite_token"]
        self.assertTrue(token.startswith("np_"))
        self.assertContains(response, token)
        account = PlayniteAccount.objects.get(user=self.user)
        self.assertEqual(account.token_hash, PlayniteAccount.fingerprint(token))
        self.assertNotIn(token, account.token_hash)
        self.assertNotContains(self.client.get(reverse("edit_profile")), token)  # solo se enseña una vez
        self.client.post(reverse("playnite_token"))
        self.assertIsNone(PlayniteAccount.for_token(token))  # uno nuevo invalida el anterior

    def test_the_api_needs_a_valid_code_and_a_list_of_games(self):
        self.assertEqual(self.client.get(reverse("playnite_api")).status_code, 405)
        self.assertEqual(self.send("np_falso", self.library()).status_code, 401)
        self.assertEqual(self.client.post(reverse("playnite_api"), "{}", content_type="application/json").status_code, 401)
        token = PlayniteAccount.issue(self.user)
        bad = self.client.post(
            reverse("playnite_api"), "esto no es JSON", content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.send(token, {"games": "no"}).status_code, 400)
        self.assertFalse(LibraryEntry.objects.filter(user=self.user).exists())

    def test_the_library_and_then_a_finished_session(self):
        token = PlayniteAccount.issue(self.user)
        data = self.send(token, self.library()).json()
        # Hades entra; el casero (en «Otras tiendas») y el de GOG no están en el catálogo; Portal 2 es de Steam.
        self.assertEqual((data["ok"], data["added"], data["unmatched"], data["skipped"]), (True, 1, 2, 1))
        self.assertTrue(data["message"].startswith("1 juego añadido"))
        entry = LibraryEntry.objects.get(user=self.user, game=self.hades)
        self.assertEqual((entry.minutes_on("epic"), entry.status, entry.rating), (600, "completed", 9))
        self.assertEqual(
            set(ImportedTitle.objects.filter(user=self.user).values_list("title__platform", flat=True)),
            {"epic", "otras", "gog"},
        )
        account = PlayniteAccount.objects.get(user=self.user)
        self.assertEqual(account.games, 3)
        self.assertIsNotNone(account.synced_at)
        # Al cerrar una partida llega solo ese juego, con una hora más: es una sesión de juego y no cambia la cuenta.
        data = self.send(token, {"version": 1, "kind": "partida", "games": [self.library(39600)["games"][0]]}).json()
        self.assertEqual(data["updated"], 1)
        session = PlaySession.objects.get(user=self.user, game=self.hades)
        self.assertEqual((session.platform, session.minutes), ("epic", 60))
        self.assertEqual(PlayniteAccount.objects.get(user=self.user).games, 3)

    def test_the_card_in_linked_accounts_and_unlinking(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("edit_profile"))
        self.assertContains(response, "Generar el código")
        self.assertContains(response, reverse("playnite_extension"))
        self.assertContains(response, "<code>http://testserver</code>")
        PlayniteAccount.issue(self.user)
        self.assertContains(self.client.get(reverse("edit_profile")), "Generar otro código")
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "Generar otro código")  # en el modal
        self.client.post(reverse("playnite_unlink"))
        self.assertFalse(PlayniteAccount.objects.filter(user=self.user).exists())
        self.assertTrue(Profile.objects.get(user=self.user).playnite is None)

    def test_the_extension_download(self):
        self.client.force_login(self.user)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "NextPlaySync.pext"
            with mock.patch.object(sincronizar_playnite, "EXTENSION_FILE", path):
                self.assertEqual(self.client.get(reverse("playnite_extension")).status_code, 404)
                path.write_bytes(b"PK")
                response = self.client.get(reverse("playnite_extension"))
                self.assertEqual(response.status_code, 200)
                self.assertIn("NextPlaySync.pext", response["Content-Disposition"])
                self.assertEqual(b"".join(response.streaming_content), b"PK")
                response.close()


def gog_item(title, minutes=None, last=None):
    """Un juego del perfil público de GOG tal como lo da GOG: con sus minutos y su última partida de GOG Galaxy, o sin
    estadísticas (una lista vacía) si nunca lo ha abierto con él."""
    stats = {"46989086008219842": {"playtime": minutes or 0, "lastSession": last}} if minutes or last else []
    return {"game": {"id": "1", "title": title, "url": "", "achievementSupport": False, "image": ""}, "stats": stats}


def gog_page(items, pages=1):
    """Una página del perfil público de GOG con esos juegos, de las pages que hay."""
    return fake_response(200, {"page": 1, "limit": 50, "pages": pages, "total": len(items), "_embedded": {"items": items}})


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class GOGImportTests(TestCase):
    """La biblioteca de GOG desde el perfil público (accounts.gog), sin iniciar sesión: al vincularla en Cuentas
    vinculadas y cada noche (sync_gog), con GOG simulado."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        pc = Platform.objects.create(name="PC (Microsoft Windows)", slug="win")
        cls.witcher = Game.objects.create(name="The Witcher 3: Wild Hunt", slug="the-witcher-3")
        cls.disco = Game.objects.create(name="Disco Elysium", slug="disco-elysium")
        cls.witcher.platforms.set([pc])
        cls.disco.platforms.set([pc])

    def setUp(self):
        self.enterContext(mock.patch.object(gog, "PAUSE", 0))

    def pages(self, *pages):
        """Simula GOG: cada petición se lleva la siguiente respuesta de pages."""
        return mock.patch("accounts.gog.requests.get", side_effect=list(pages))

    def library(self):
        """El perfil de Ana en dos páginas: The Witcher 3 jugado con Galaxy hace dos días y un juego que no está en el
        catálogo; en la segunda, Disco Elysium, que nunca ha abierto con Galaxy."""
        played = (timezone.now() - timedelta(days=2)).isoformat()
        return (
            gog_page([gog_item("The Witcher 3: Wild Hunt", 600, played), gog_item("Juego Raro de GOG", 30)], pages=2),
            gog_page([gog_item("Disco Elysium")], pages=2),
        )

    def test_imports_the_played_games_of_every_page_without_logging_in(self):
        with self.pages(*self.library()) as get:
            result = gog.import_library(self.user, "AnaGOG")
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.kwargs["params"]["page"], 2)
        self.assertNotIn("Authorization", get.call_args.kwargs["headers"])
        self.assertEqual((result["added"], result["unmatched"], result["total"]), (1, 1, 3))
        entry = LibraryEntry.objects.get(user=self.user, game=self.witcher)
        self.assertEqual((entry.minutes_on("gog"), entry.status), (600, LibraryEntry.Status.PLAYING))
        # Sin «los que no he abierto nunca», Disco Elysium no entra.
        self.assertFalse(LibraryEntry.objects.filter(user=self.user, game=self.disco).exists())
        account = GOGAccount.objects.get(user=self.user)
        self.assertEqual((account.username, account.games, account.include_unplayed, account.problem), ("AnaGOG", 2, False, ""))
        # La primera vez se pone en «Otras plataformas», para que se vea en su perfil.
        self.assertTrue(PlatformAccount.objects.filter(user=self.user, platform="gog", handle="AnaGOG").exists())

    def test_unplayed_games_and_the_nightly_sync_records_the_session(self):
        with self.pages(*self.library()):
            gog.import_library(self.user, "AnaGOG", include_unplayed=True)
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.disco).status, LibraryEntry.Status.BACKLOG)
        # A la noche siguiente The Witcher 3 tiene una hora más: es una sesión de juego en GOG.
        with self.pages(gog_page([gog_item("The Witcher 3: Wild Hunt", 660, timezone.now().isoformat())])):
            call_command("sync_gog", "--user", "ana", stdout=io.StringIO())
        session = PlaySession.objects.get(user=self.user, game=self.witcher)
        self.assertEqual((session.platform, session.minutes), ("gog", 60))
        self.assertTrue(GOGAccount.objects.get(user=self.user).include_unplayed)
        from accounts.management.commands.nightly import Command

        self.assertLess(Command.TASKS.index("sync_gog"), Command.TASKS.index("close_challenges"))

    def test_private_or_missing_profiles_and_the_warning_after_a_night(self):
        with self.pages(fake_response(403)), self.assertRaises(gog.GOGPrivateError):
            gog.import_library(self.user, "AnaGOG")
        self.assertFalse(GOGAccount.objects.exists())
        GOGAccount.objects.create(user=self.user, username="AnaGOG", synced_at=timezone.now() - timedelta(days=1))
        out = io.StringIO()
        with self.pages(fake_response(403)):
            call_command("sync_gog", stdout=out)
        self.assertIn("ya no es público", out.getvalue())
        self.assertEqual(GOGAccount.objects.get(user=self.user).problem, GOGAccount.Problem.PRIVATE)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("edit_profile")), "tu perfil de GOG ya no es público")
        with self.pages(fake_response(404)):
            call_command("sync_gog", "--user", "ana", stdout=io.StringIO())
        self.assertEqual(GOGAccount.objects.get(user=self.user).problem, GOGAccount.Problem.MISSING)
        # Cuando se vuelve a poder leer, el aviso se va.
        with self.pages(gog_page([gog_item("The Witcher 3: Wild Hunt", 600)])):
            call_command("sync_gog", "--user", "ana", stdout=io.StringIO())
        self.assertEqual(GOGAccount.objects.get(user=self.user).problem, "")

    def test_the_username_can_be_the_address_of_the_profile(self):
        self.assertEqual(gog.clean_username("  AnaGOG "), "AnaGOG")
        self.assertEqual(gog.clean_username("https://www.gog.com/u/AnaGOG/games"), "AnaGOG")
        self.assertEqual(gog.clean_username("https://www.gog.com/es/u/Ana.GOG"), "Ana.GOG")
        self.assertIsNone(gog.clean_username("Ana GOG"))
        self.assertIsNone(gog.clean_username(""))

    def test_the_card_the_form_and_unlinking(self):
        self.client.force_login(self.user)
        PlatformAccount.objects.create(user=self.user, platform="gog", handle="AnaGOG")
        page = self.client.get(reverse("edit_profile"))
        self.assertContains(page, 'id="gog"')
        self.assertContains(page, 'value="AnaGOG"')  # se propone el de «Otras plataformas»
        self.assertContains(self.client.post(reverse("gog_sync"), {"username": "no vale"}, follow=True), "no parece un usuario de GOG")
        with self.pages(*self.library()), mock.patch.object(prices, "fetch_missing"):
            response = self.client.post(reverse("gog_sync"), {"username": "https://www.gog.com/u/AnaGOG"}, follow=True)
        self.assertContains(response, "GOG (AnaGOG): 1 juego añadido")
        self.assertContains(response, "Tu perfil de GOG tiene 3 juegos y solo se han traído los que tienen horas")
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "Sincronizar GOG")  # en el modal
        self.client.post(reverse("gog_unlink"))
        self.assertFalse(GOGAccount.objects.exists())
        self.assertTrue(LibraryEntry.objects.filter(user=self.user, game=self.witcher).exists())


def epic_record(namespace, item_id, app, sandbox="PUBLIC"):
    """Un artículo de la biblioteca de Epic tal como lo da su lanzador."""
    return {
        "namespace": namespace, "catalogItemId": item_id, "appName": app, "productId": "p", "sandboxName": "Live",
        "sandboxType": sandbox, "recordType": "APPLICATION", "acquisitionDate": "2024-01-01T00:00:00.000Z",
    }


@override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
class EpicImportTests(TestCase):
    """La biblioteca y las horas de Epic Games con el código que se pega cada vez (accounts.epic), con Epic simulado:
    nunca se habla con Epic de verdad."""

    CODE = "0123456789abcdef0123456789abcdef"

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ana", "ana@example.com", "x")
        pc = Platform.objects.create(name="PC (Microsoft Windows)", slug="win")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.control = Game.objects.create(name="Control", slug="control")
        cls.hades.platforms.set([pc])
        cls.control.platforms.set([pc])

    def fake_epic(self, account_id="epic-1", token_status=200):
        """Simula Epic: la sesión del código, la biblioteca en dos páginas (Hades, Control, un DLC de Control, algo de
        la tienda de Unreal y algo de pruebas), las horas (Hades y el DLC) y el catálogo. Devuelve los mocks de post,
        get y delete."""
        library = (
            {"records": [epic_record("hades-ns", "hades-id", "Hades"), epic_record("control-ns", "control-id", "Control")],
             "responseMetadata": {"nextCursor": "c2"}},
            {"records": [epic_record("control-ns", "dlc-id", "ControlDLC"), epic_record("ue", "asset-id", "Asset"),
                         epic_record("dev-ns", "dev-id", "Dev", sandbox="PRIVATE")],
             "responseMetadata": {}},
        )
        catalog = {
            "hades-id": {"title": "Hades", "categories": [{"path": "games"}, {"path": "applications"}]},
            "control-id": {"title": "Control", "categories": [{"path": "games"}]},
            "dlc-id": {"title": "Control: The Foundation", "categories": [{"path": "addons"}], "mainGameItem": {"id": "c"}},
        }
        hours = [
            {"accountId": account_id, "artifactId": "Hades", "totalTime": 36000},
            {"accountId": account_id, "artifactId": "ControlDLC", "totalTime": 600},
        ]

        def get(url, params=None, headers=None, timeout=None):
            """Lo que contesta Epic a cada GET: biblioteca, horas o ficha del catálogo."""
            if url == epic.LIBRARY_URL:
                return fake_response(200, library[1] if params.get("cursor") else library[0])
            if url == epic.PLAYTIME_URL.format(account_id):
                return fake_response(200, hours)
            item = params["id"]
            return fake_response(200, {item: catalog[item]} if item in catalog else {})

        session = {"access_token": "tok", "account_id": account_id, "displayName": "AnaEpic"}
        error = {"errorCode": "errors.com.epicgames.account.oauth.authorization_code_not_found"}
        token = fake_response(token_status, session if token_status == 200 else error)
        return (
            self.enterContext(mock.patch("accounts.epic.requests.post", return_value=token)),
            self.enterContext(mock.patch("accounts.epic.requests.get", side_effect=get)),
            self.enterContext(mock.patch("accounts.epic.requests.delete")),
        )

    def test_imports_the_played_games_with_their_hours_and_closes_the_session(self):
        post, get, delete = self.fake_epic()
        result = epic.import_library(self.user, self.CODE)
        # El código se cambia por una sesión del lanzador, con su cliente público.
        self.assertEqual(post.call_args.kwargs["data"]["code"], self.CODE)
        self.assertEqual(post.call_args.kwargs["auth"], (epic.CLIENT_ID, epic.CLIENT_SECRET))
        # Solo tienen horas Hades y el DLC, que no es un juego: lo de Unreal y lo de pruebas ni se miran.
        self.assertEqual((result["added"], result["unmatched"]), (1, 0))
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.hades).minutes_on("epic"), 600)
        self.assertFalse(LibraryEntry.objects.filter(user=self.user, game=self.control).exists())
        asked = {call.kwargs["params"]["id"] for call in get.call_args_list if (call.kwargs.get("params") or {}).get("id")}
        self.assertEqual(asked, {"hades-id", "dlc-id"})
        # Al acabar se cierra la sesión, y de ella solo queda la cuenta.
        delete.assert_called_once()
        self.assertIn("tok", delete.call_args.args[0])
        account = EpicAccount.objects.get(user=self.user)
        self.assertEqual((account.account_id, account.display_name, account.games), ("epic-1", "AnaEpic", 1))
        self.assertTrue(PlatformAccount.objects.filter(user=self.user, platform="epic", handle="AnaEpic").exists())

    def test_unplayed_games_come_as_backlog_if_asked(self):
        self.fake_epic()
        epic.import_library(self.user, self.CODE, include_unplayed=True)
        self.assertEqual(LibraryEntry.objects.get(user=self.user, game=self.control).status, LibraryEntry.Status.BACKLOG)
        self.assertEqual(EpicAccount.objects.get(user=self.user).games, 2)  # Hades y Control, sin el DLC

    def test_a_bad_code_and_an_account_of_someone_else(self):
        self.fake_epic(token_status=400)
        with self.assertRaises(epic.EpicAuthError):
            epic.import_library(self.user, self.CODE)
        other = User.objects.create_user("luis", "luis@example.com", "x")
        EpicAccount.objects.create(user=other, account_id="epic-1")
        _, _, delete = self.fake_epic()
        with self.assertRaises(ValueError):
            epic.import_library(self.user, self.CODE)
        delete.assert_called_once()  # aunque falle, la sesión se cierra
        self.assertFalse(LibraryEntry.objects.filter(user=self.user).exists())

    def test_the_code_can_be_pasted_alone_or_with_the_whole_page(self):
        code = self.CODE
        page = json.dumps({
            "warning": "No lo compartas", "redirectUrl": f"https://localhost/launcher/authorized?code={code}",
            "authorizationCode": code, "exchangeCode": None, "sid": None,
        })
        self.assertEqual(epic.clean_code(code), code)
        self.assertEqual(epic.clean_code(page), code)
        self.assertEqual(epic.clean_code(f"https://localhost/launcher/authorized?code={code}"), code)
        self.assertEqual(epic.clean_code(f' "{code}" '), code)
        self.assertIsNone(epic.clean_code('{"authorizationCode": null}'))
        self.assertIsNone(epic.clean_code("hola"))

    def test_the_card_and_the_form_never_keep_the_code(self):
        self.client.force_login(self.user)
        page = self.client.get(reverse("edit_profile"))
        self.assertContains(page, 'id="epic"')
        self.assertContains(page, epic.CODE_URL.replace("&", "&amp;"))
        self.assertContains(page, "da acceso completo a tu cuenta")
        self.assertContains(self.client.post(reverse("epic_sync"), {"code": "no"}, follow=True), "no parece el código de Epic")
        self.fake_epic()
        with mock.patch.object(prices, "fetch_missing"):
            response = self.client.post(reverse("epic_sync"), {"code": self.CODE}, follow=True)
        self.assertContains(response, "Epic Games (AnaEpic): 1 juego añadido")
        self.assertNotIn(self.CODE, str(dict(self.client.session.items())))
        self.assertContains(self.client.get(reverse("profile", args=["ana"])), "Sincronizar Epic")  # en el modal
        self.client.post(reverse("epic_unlink"))
        self.assertFalse(EpicAccount.objects.exists())
        self.assertTrue(LibraryEntry.objects.filter(user=self.user, game=self.hades).exists())
