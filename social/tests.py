import io
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts import matching
from accounts.models import Achievement, ExternalTitle, ImportedTitle, Notification, Profile, UnlockedAchievement
from games.models import Game, Genre
from library.models import LibraryEntry, Report, Review, WishlistItem
from lists.models import GameList

from . import activity, affinity, community
from .models import Activity, Follow, Post, PostComment, PostImage, PostLike, SavedPost

User = get_user_model()
# Carpeta temporal para las imágenes que suben los tests de publicaciones (se borra al terminar la clase).
TEST_MEDIA = tempfile.mkdtemp(prefix="nextplay-publicaciones-")


def image_upload(name="captura.png", size=(2400, 1200)):
    """Imagen PNG de prueba lista para subir."""
    buffer = io.BytesIO()
    Image.new("RGB", size, (30, 90, 200)).save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class FollowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")

    def follow(self, username, seguir="1", htmx=False, **data):
        headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
        return self.client.post(reverse("social:follow", args=[username]), {"seguir": seguir, **data}, **headers)

    def test_follow_creates_follow_and_notifies(self):
        self.client.force_login(self.ana)
        response = self.follow("luis")
        self.assertRedirects(response, reverse("profile", args=["luis"]))
        self.assertTrue(Follow.objects.filter(follower=self.ana, followed=self.luis).exists())
        notification = Notification.objects.get(user=self.luis)
        self.assertEqual(notification.kind, Notification.Kind.FOLLOW)
        self.assertEqual(notification.actor, self.ana)
        self.assertEqual(notification.text, "ana ha empezado a seguirte.")
        self.assertEqual(notification.url, reverse("profile", args=["ana"]))

    def test_unfollow_and_follow_again_does_not_repeat_the_notification(self):
        self.client.force_login(self.ana)
        self.follow("luis")
        self.follow("luis", seguir="0")
        self.assertFalse(Follow.objects.exists())
        self.follow("luis")
        self.assertEqual(Follow.objects.count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.luis).count(), 1)

    def test_pressing_twice_does_not_undo(self):
        self.client.force_login(self.ana)
        self.follow("luis")
        self.follow("luis")
        self.assertEqual(Follow.objects.count(), 1)
        self.follow("luis", seguir="0")
        self.follow("luis", seguir="0")
        self.assertFalse(Follow.objects.exists())

    def test_cannot_follow_yourself(self):
        self.client.force_login(self.ana)
        self.assertEqual(self.follow("ana").status_code, 400)
        self.assertFalse(Follow.objects.exists())

    def test_database_forbids_self_follows_and_duplicates(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.ana, followed=self.ana)
        Follow.objects.create(follower=self.ana, followed=self.luis)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.ana, followed=self.luis)

    def test_private_profile_cannot_be_followed_but_can_be_unfollowed(self):
        Follow.objects.create(follower=self.ana, followed=self.luis)
        self.luis.profile.is_public = False
        self.luis.profile.save()
        third = User.objects.create_user("eva", "eva@example.com", "x")
        self.client.force_login(third)
        self.assertEqual(self.follow("luis").status_code, 404)
        self.assertFalse(Follow.objects.filter(follower=third).exists())
        # Quien ya seguía a Luis antes de que se hiciera privado puede dejar de seguirlo.
        self.client.force_login(self.ana)
        self.follow("luis", seguir="0")
        self.assertFalse(Follow.objects.exists())

    def test_private_follower_notification_links_to_the_followers_list(self):
        self.ana.profile.is_public = False
        self.ana.profile.save()
        self.client.force_login(self.ana)
        self.follow("luis")
        notification = Notification.objects.get(user=self.luis)
        self.assertEqual(notification.url, reverse("social:followers", args=["luis"]))

    def test_anonymous_is_sent_to_log_in(self):
        response = self.follow("luis")
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('social:follow', args=['luis'])}")
        self.assertFalse(Follow.objects.exists())

    def test_get_is_not_allowed(self):
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(reverse("social:follow", args=["luis"])).status_code, 405)

    def test_goes_back_to_next_only_on_this_site(self):
        self.client.force_login(self.ana)
        back = reverse("social:followers", args=["luis"])
        self.assertRedirects(self.follow("luis", next=back), back)
        response = self.follow("luis", seguir="0", next="https://example.com/")
        self.assertRedirects(response, reverse("profile", args=["luis"]))

    def test_htmx_from_the_profile_returns_button_and_follower_count(self):
        self.client.force_login(self.ana)
        response = self.follow("luis", htmx=True, desde="perfil")
        self.assertContains(response, "Siguiendo")
        self.assertContains(response, 'name="seguir" value="0"')
        self.assertContains(response, 'id="follower-count"')
        self.assertContains(response, 'hx-swap-oob="true"')
        self.assertContains(response, "<strong>1</strong> seguidor<")
        response = self.follow("luis", seguir="0", htmx=True, desde="perfil")
        self.assertContains(response, 'name="seguir" value="1"')
        self.assertContains(response, "<strong>0</strong> seguidores")

    def test_htmx_from_a_list_returns_a_small_button_without_counter(self):
        Follow.objects.create(follower=self.luis, followed=self.ana)
        self.client.force_login(self.ana)
        response = self.follow("luis", seguir="0", htmx=True, desde="lista", next="/u/ana/seguidores/")
        self.assertContains(response, "btn-small")
        self.assertContains(response, "Seguir también")
        self.assertContains(response, 'value="/u/ana/seguidores/"')
        self.assertNotContains(response, "follower-count")


class ProfileFollowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        Follow.objects.create(follower=cls.luis, followed=cls.ana)
        Follow.objects.create(follower=cls.eva, followed=cls.ana)
        Follow.objects.create(follower=cls.ana, followed=cls.eva)

    def test_profile_shows_counts_and_follow_back(self):
        self.client.force_login(self.luis)
        response = self.client.get(reverse("profile", args=["eva"]))
        self.assertContains(response, "<strong>1</strong> seguidor<")
        self.assertContains(response, "<strong>1</strong> siguiendo")
        self.assertContains(response, 'name="seguir" value="1"')
        self.assertNotContains(response, "Te sigue")
        # Ana sigue a Eva, así que en el perfil de Ana a Eva le sale «Te sigue» y el botón «Siguiendo».
        self.client.force_login(self.eva)
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "<strong>2</strong> seguidores")
        self.assertContains(response, "Te sigue")
        self.assertContains(response, "Siguiendo")

    def test_follows_you_without_following_back_offers_seguir_tambien(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("profile", args=["luis"]))
        self.assertContains(response, "Te sigue")
        self.assertContains(response, "Seguir también")

    def test_owner_sees_no_follow_button(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, "<strong>2</strong> seguidores")
        self.assertNotContains(response, reverse("social:follow", args=["ana"]))

    def test_anonymous_gets_a_link_to_log_in(self):
        response = self.client.get(reverse("profile", args=["ana"]))
        self.assertContains(response, f"{reverse('login')}?next=/u/ana/")
        self.assertNotContains(response, reverse("social:follow", args=["ana"]))

    def test_home_summary_shows_followers_and_following(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "<strong>2</strong> seguidores")
        self.assertContains(response, "<strong>1</strong> siguiendo")

    def test_notifications_page_shows_the_follower(self):
        self.client.force_login(self.luis)
        self.client.post(reverse("social:follow", args=["eva"]), {"seguir": "1"})
        self.client.force_login(self.eva)
        response = self.client.get(reverse("notifications"))
        self.assertContains(response, "luis ha empezado a seguirte.")
        self.assertContains(response, 'href="/u/luis/"')


class PeopleListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        cls.eva.profile.bio = "Solo juego de noche."
        cls.eva.profile.save()
        Follow.objects.create(follower=cls.luis, followed=cls.ana)
        Follow.objects.create(follower=cls.eva, followed=cls.ana)
        Follow.objects.create(follower=cls.ana, followed=cls.luis)

    def test_followers_and_following_lists(self):
        response = self.client.get(reverse("social:followers", args=["ana"]))
        self.assertContains(response, 'href="/u/luis/"')
        self.assertContains(response, 'href="/u/eva/"')
        self.assertContains(response, "Solo juego de noche.")
        self.assertContains(response, "Seguidores <span>2</span>")
        self.assertContains(response, "Siguiendo <span>1</span>")
        response = self.client.get(reverse("social:following", args=["ana"]))
        self.assertContains(response, 'href="/u/luis/"')
        self.assertNotContains(response, 'href="/u/eva/"')

    def test_marks_who_follows_you_and_whom_you_follow(self):
        self.client.force_login(self.luis)
        response = self.client.get(reverse("social:followers", args=["ana"]))
        # Eva no sigue a Luis ni Luis a Eva: botón «Seguir». Luis no tiene botón para sí mismo.
        self.assertContains(response, reverse("social:follow", args=["eva"]))
        self.assertNotContains(response, reverse("social:follow", args=["luis"]))
        # Ana sigue a Luis (botón para dejar de seguir) y no a Eva («Seguir también»); los dos siguen a Ana.
        self.client.force_login(self.ana)
        response = self.client.get(reverse("social:followers", args=["ana"]))
        self.assertContains(response, "Te sigue", count=2)
        self.assertContains(response, 'name="seguir" value="0"', count=1)
        self.assertContains(response, "Seguir también", count=1)

    def test_private_people_are_listed_without_link_or_bio(self):
        self.eva.profile.is_public = False
        self.eva.profile.save()
        self.client.force_login(self.luis)
        response = self.client.get(reverse("social:followers", args=["ana"]))
        self.assertContains(response, "eva")
        self.assertContains(response, "Perfil privado")
        self.assertNotContains(response, 'href="/u/eva/"')
        self.assertNotContains(response, "Solo juego de noche.")
        self.assertNotContains(response, reverse("social:follow", args=["eva"]))

    def test_private_profile_lists_are_only_for_their_owner(self):
        self.ana.profile.is_public = False
        self.ana.profile.save()
        url = reverse("social:followers", args=["ana"])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.luis)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_empty_lists(self):
        User.objects.create_user("leo", "leo@example.com", "x")
        response = self.client.get(reverse("social:following", args=["leo"]))
        self.assertContains(response, "leo aún no sigue a nadie.")
        # Nadie sigue a Eva.
        self.client.force_login(self.eva)
        response = self.client.get(reverse("social:followers", args=["eva"]))
        self.assertContains(response, "Aún no te sigue nadie.")


class ActivityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.celeste = Game.objects.create(name="Celeste", slug="celeste")

    def setUp(self):
        self.client.force_login(self.ana)

    def set_status(self, game, status):
        return self.client.post(reverse("library:set_status", args=[game.pk]), {"status": status})

    def rate(self, game, rating):
        return self.client.post(reverse("library:rate", args=[game.pk]), {"rating": str(rating)})

    def publish(self, game, **fields):
        return self.client.post(reverse("library:review_new", args=[game.pk]), {"text": "Genial.", "publicar": "", **fields})

    def age(self):
        """Hace que toda la actividad sea de hace dos horas, para que lo siguiente ya no se junte con ella."""
        Activity.objects.update(updated_at=timezone.now() - timedelta(hours=2))

    def test_status_changes_are_recorded_and_joined(self):
        self.set_status(self.hades, "playing")
        self.set_status(self.hades, "playing")  # el mismo estado otra vez no cuenta
        self.assertEqual(Activity.objects.count(), 1)
        self.set_status(self.hades, "completed")
        item = Activity.objects.get()
        self.assertEqual((item.kind, item.game, item.status), ("game", self.hades, "completed"))
        self.assertEqual(item.summary, "terminó Hades")
        self.age()
        self.set_status(self.hades, "dropped")
        self.assertEqual(Activity.objects.count(), 2)

    def test_another_game_in_between_starts_a_new_one(self):
        self.set_status(self.hades, "playing")
        self.set_status(self.celeste, "backlog")
        self.rate(self.hades, 8)
        self.assertEqual(
            [item.summary for item in Activity.objects.all()],
            ["valoró Hades", "añadió Celeste a Pendiente", "empezó a jugar a Hades"],
        )

    def test_rating_joins_and_removing_it_right_away_undoes_it(self):
        self.set_status(self.hades, "completed")
        self.rate(self.hades, 9)
        item = Activity.objects.get()
        self.assertEqual((item.status, item.rating), ("completed", 9))
        self.rate(self.hades, 0)
        self.assertIsNone(Activity.objects.get().rating)
        # Una nota sola que se quita enseguida no deja nada.
        LibraryEntry.objects.create(user=self.ana, game=self.celeste)
        self.rate(self.celeste, 7)
        self.assertEqual(Activity.objects.count(), 2)
        self.rate(self.celeste, 0)
        self.assertEqual(Activity.objects.count(), 1)
        # Quitarla más tarde no cambia lo que ya pasó.
        self.rate(self.celeste, 6)
        self.age()
        self.rate(self.celeste, 0)
        self.assertEqual(Activity.objects.get(game=self.celeste).rating, 6)

    def test_publishing_a_review_joins_the_activity_and_editing_it_does_not_repeat_it(self):
        self.set_status(self.hades, "completed")
        self.publish(self.hades, rating="9")
        review = Review.objects.get()
        item = Activity.objects.get()
        self.assertEqual((item.status, item.rating, item.review), ("completed", 9, review))
        # Con reseña dice «reseñó», y el estado va de etiqueta.
        self.assertEqual((item.summary, item.status_label), ("reseñó Hades", "Completado"))
        self.client.post(reverse("library:review_edit", args=[review.pk]), {"text": "Genial de verdad.", "publicar": ""})
        self.assertEqual(Activity.objects.count(), 1)

    def test_drafts_are_not_activity_until_published(self):
        LibraryEntry.objects.create(user=self.ana, game=self.hades)
        self.client.post(reverse("library:review_new", args=[self.hades.pk]), {"text": "A medias.", "borrador": ""})
        self.assertFalse(Activity.objects.exists())
        review = Review.objects.get()
        self.client.post(reverse("library:review_edit", args=[review.pk]), {"text": "Ya está.", "publicar": ""})
        self.assertEqual(Activity.objects.get().review, review)
        # Vuelta a borrador y publicada otra vez: sigue siendo la misma actividad.
        self.client.post(reverse("library:review_edit", args=[review.pk]), {"text": "Ya está.", "borrador": ""})
        self.client.post(reverse("library:review_edit", args=[review.pk]), {"text": "Ya está.", "publicar": ""})
        self.assertEqual(Activity.objects.count(), 1)

    def test_deleting_a_review_keeps_the_rest_of_its_activity(self):
        self.set_status(self.hades, "completed")
        self.publish(self.hades)
        self.age()
        self.publish(self.hades, text="Otra partida.")  # más tarde: su actividad es solo la reseña
        first, second = Review.objects.order_by("pk")
        self.assertEqual(Activity.objects.count(), 2)
        self.client.post(reverse("library:review_delete", args=[second.pk]))
        self.assertEqual(Activity.objects.count(), 1)
        self.client.post(reverse("library:review_delete", args=[first.pk]))
        item = Activity.objects.get()
        self.assertEqual((item.status, item.review), ("completed", None))

    def test_removing_a_game_forgets_its_activity_but_not_its_reviews(self):
        self.set_status(self.hades, "completed")
        self.publish(self.hades, rating="8")
        self.set_status(self.celeste, "playing")
        self.client.post(reverse("library:remove", args=[self.hades.pk]))
        self.client.post(reverse("library:remove", args=[self.celeste.pk]))
        item = Activity.objects.get()
        self.assertEqual((item.game, item.status, item.rating), (self.hades, "", None))
        self.assertEqual((item.summary, item.shown_rating), ("reseñó Hades", 8))

    def test_an_import_is_a_single_activity_with_the_most_played_games(self):
        for name, game, minutes in (("Celeste", self.celeste, 30), ("Hades", self.hades, 600)):
            title = ExternalTitle.objects.create(platform="steam", external_id=name, name=name, game=game)
            ImportedTitle.objects.create(user=self.ana, title=title, minutes=minutes)
        matching.update_library(self.ana, "steam", record_activity=True)
        item = Activity.objects.get()
        self.assertEqual(
            item.data,
            {"platform": "steam", "platforms": {"steam": 2}, "count": 2, "games": [self.hades.pk, self.celeste.pk]},
        )
        self.assertEqual(item.summary, "importó 2 juegos de Steam")
        # Las correcciones del emparejamiento no la piden.
        hollow = Game.objects.create(name="Hollow Knight", slug="hollow-knight")
        title = ExternalTitle.objects.create(platform="steam", external_id="hk", name="Hollow Knight", game=hollow)
        ImportedTitle.objects.create(user=self.ana, title=title, minutes=60)
        self.assertEqual(matching.update_library(self.ana, "steam"), (1, 0))
        self.assertEqual(Activity.objects.get().data["count"], 2)

    def test_imports_right_after_add_up_in_one_card(self):
        activity.games_imported(self.ana, "steam", [LibraryEntry(game=self.hades, steam_playtime_minutes=60)])
        activity.games_imported(self.ana, "steam", [LibraryEntry(game=self.celeste, steam_playtime_minutes=5)])
        self.assertEqual(Activity.objects.get().data["count"], 2)
        # Otra plataforma justo después (otra cuenta, o la siguiente tienda de un archivo) va a la misma tarjeta.
        activity.games_imported(self.ana, "psn", [LibraryEntry(game=self.celeste, psn_playtime_minutes=5)])
        activity.games_imported(self.ana, "psn", [])
        item = Activity.objects.get()
        self.assertEqual((item.data["count"], item.data["platforms"]), (3, {"steam": 2, "psn": 1}))
        self.assertEqual(item.summary, "importó 3 juegos de Steam y PlayStation")
        # Pasada la hora, otra.
        Activity.objects.update(updated_at=timezone.now() - activity.MERGE_WINDOW - timedelta(minutes=1))
        activity.games_imported(self.ana, "xbox", [LibraryEntry(game=self.hades, xbox_playtime_minutes=5)])
        self.assertEqual(Activity.objects.count(), 2)

    def test_a_file_import_is_one_card_for_all_its_stores(self):
        rows = [("epic", 5), ("otras", 4), ("battlenet", 1), ("ea", 1), ("gog", 2)]
        for platform, count in rows:
            activity.games_imported(self.ana, platform, [LibraryEntry(game=self.hades)] * count)
        item = Activity.objects.get()
        self.assertEqual(item.import_count, 13)
        self.assertEqual(item.summary, "importó 13 juegos de Epic Games, GOG y 3 más")
        # Con tres o menos, todas; «Otras tiendas», la última y en minúscula.
        item.data["platforms"] = {"otras": 4, "gog": 2, "epic": 5}
        self.assertEqual(item.import_sources, "Epic Games, GOG y otras tiendas")
        item.data["platforms"] = {"otras": 4}
        self.assertEqual(item.import_sources, "otras tiendas")
        # Las de antes, con una sola plataforma y sin «platforms».
        item.data = {"platform": "steam", "count": 129, "games": []}
        self.assertEqual(item.import_sources, "Steam")

    def test_status_changes_made_by_an_import_are_not_activity(self):
        entry = LibraryEntry.objects.create(user=self.ana, game=self.hades)
        entry.update_import("steam", 90, timezone.now())
        self.assertEqual(entry.status, "playing")
        self.assertFalse(Activity.objects.exists())


class ActivityTabTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")

    def url(self, **params):
        return f"{reverse('profile', args=['ana'])}?{urlencode({'vista': 'actividad', **params})}"

    def test_shows_what_was_done_with_the_review(self):
        review = Review.objects.create(user=self.ana, game=self.hades, rating=9, text="Una **joya**.", published_at=timezone.now())
        Activity.objects.create(user=self.ana, kind="game", game=self.hades, status="completed", rating=9, review=review)
        response = self.client.get(self.url())
        self.assertContains(response, "Reseñó")
        self.assertNotContains(response, "Terminó")
        self.assertContains(response, '<span class="pill pill-status st-completed">Completado</span>')
        self.assertContains(response, f'class="activity-game" href="{self.hades.get_absolute_url()}"')
        self.assertContains(response, "Una joya.")
        self.assertContains(response, review.get_absolute_url())

    def test_import_shows_how_many_and_their_covers(self):
        Activity.objects.create(user=self.ana, kind="import", data={"platform": "steam", "count": 129, "games": [self.hades.pk, 999]})
        response = self.client.get(self.url())
        self.assertContains(response, "<strong>129 juegos</strong> de Steam")
        self.assertContains(response, 'title="Hades"')

    def test_drafts_and_private_profiles_stay_hidden(self):
        review = Review.objects.create(user=self.ana, game=self.hades, text="Secreta.", published_at=timezone.now())
        Activity.objects.create(user=self.ana, kind="game", game=self.hades, review=review)
        Review.objects.filter(pk=review.pk).update(is_draft=True)
        response = self.client.get(self.url())
        self.assertNotContains(response, "Secreta.")
        self.assertContains(response, "ana aún no tiene actividad.")
        self.ana.profile.is_public = False
        self.ana.profile.save()
        self.assertEqual(self.client.get(self.url()).status_code, 404)
        more = self.client.get(reverse("social:activity", args=["ana"]), HTTP_HX_REQUEST="true")
        self.assertEqual(more.status_code, 404)

    def test_load_more_brings_the_rest_without_repeating(self):
        now = timezone.now()
        # Diez a la misma hora, para comprobar que el cursor también desempata por id.
        for minutes in [0] * 10 + list(range(1, 16)):
            Activity.objects.create(
                user=self.ana, kind="game", game=self.hades, status="playing", updated_at=now - timedelta(minutes=minutes)
            )
        response = self.client.get(self.url())
        first = [item.pk for item in response.context["activities"]]
        self.assertEqual(len(first), 20)
        cursor = response.context["next_cursor"]
        self.assertContains(response, "Cargar más")
        more = self.client.get(reverse("social:activity", args=["ana"]), {"antes": cursor}, HTTP_HX_REQUEST="true")
        rest = [item.pk for item in more.context["activities"]]
        self.assertEqual((len(rest), more.context["next_cursor"]), (5, ""))
        self.assertNotContains(more, "Cargar más")
        self.assertEqual(sorted(first + rest), sorted(Activity.objects.values_list("pk", flat=True)))
        # Sin HTMX lleva a la pestaña desde ese punto; un cursor roto empieza por el principio.
        self.assertRedirects(self.client.get(reverse("social:activity", args=["ana"]), {"antes": cursor}), self.url(antes=cursor))
        self.assertEqual(len(self.client.get(self.url(antes=cursor)).context["activities"]), 5)
        self.assertEqual(len(self.client.get(self.url(antes="nada")).context["activities"]), 20)


class FeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.leo = User.objects.create_user("leo", "leo@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        cls.eva.profile.is_public = False
        cls.eva.profile.save()
        cls.games = {name: Game.objects.create(name=name, slug=name.lower()) for name in ("Hades", "Celeste", "Tunic", "Inside")}
        # Cada uno ha empezado un juego distinto: así se sabe de quién es cada actividad del feed.
        for user, name in ((cls.ana, "Hades"), (cls.luis, "Celeste"), (cls.leo, "Tunic"), (cls.eva, "Inside")):
            Activity.objects.create(user=user, kind="game", game=cls.games[name], status="playing")
        Follow.objects.create(follower=cls.ana, followed=cls.luis)
        Follow.objects.create(follower=cls.ana, followed=cls.eva)

    def games_in(self, response):
        """Juegos de las actividades que enseña el feed de response."""
        return {item.game.name for item in response.context["activities"]}

    def test_following_shows_yours_and_the_people_you_follow(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["feed_tab"], "siguiendo")
        # Ana sigue a Eva, pero Eva tiene el perfil privado: lo suyo no sale.
        self.assertEqual(self.games_in(response), {"Hades", "Celeste"})
        self.assertContains(response, 'class="activity-author" href="/u/luis/"')
        self.assertNotContains(response, "Aún no sigues a nadie")
        self.assertEqual(self.client.get(reverse("home"), {"ver": "otra"}).context["feed_tab"], "siguiendo")

    def test_discover_shows_the_whole_community_except_private_profiles(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("home"), {"ver": "descubrir"})
        self.assertEqual(self.games_in(response), {"Hades", "Celeste", "Tunic"})
        # Sin sesión solo hay Descubrir, con los juegos populares encima.
        self.client.logout()
        response = self.client.get(reverse("home"), {"ver": "siguiendo"})
        self.assertEqual(response.context["feed_tab"], "descubrir")
        self.assertEqual(self.games_in(response), {"Hades", "Celeste", "Tunic"})
        self.assertContains(response, "Lo último de la comunidad")
        self.assertContains(response, "Populares")

    def test_people_to_follow_when_you_follow_nobody(self):
        for user in (self.leo, self.luis, self.eva):
            LibraryEntry.objects.create(user=user, game=self.games["Hades"])
        self.client.force_login(self.leo)
        response = self.client.get(reverse("home"))
        self.assertTrue(response.context["follows_nobody"])
        self.assertContains(response, "Aún no sigues a nadie")
        # Primero quien tiene juegos en común (Luis) y después quien se mueve (Ana); Eva es privada.
        suggestions = response.context["suggestions"]
        self.assertEqual([person.username for person in suggestions], ["luis", "ana"])
        self.assertEqual(suggestions[0].shared, 1)
        self.assertContains(response, "1 juego en común")
        self.assertContains(response, reverse("social:follow", args=["luis"]))
        # Hasta que siga a alguien solo ve lo suyo; después, ya sin sugerencias.
        self.assertEqual(self.games_in(response), {"Tunic"})
        Follow.objects.create(follower=self.leo, followed=self.ana)
        response = self.client.get(reverse("home"))
        self.assertNotIn("suggestions", response.context)
        self.assertEqual(self.games_in(response), {"Tunic", "Hades"})

    def test_load_more_in_the_feed(self):
        for minutes in range(25):
            Activity.objects.create(
                user=self.luis, kind="game", game=self.games["Celeste"], status="completed",
                updated_at=timezone.now() - timedelta(minutes=minutes + 1),
            )
        self.client.force_login(self.ana)
        response = self.client.get(reverse("home"))
        self.assertEqual(len(response.context["activities"]), 20)
        cursor = response.context["next_cursor"]
        query = urlencode({"ver": "siguiendo", "antes": cursor})
        self.assertEqual(response.context["more_url"], f"{reverse('social:feed')}?{query}")
        # Las 27 de Ana y Luis: quedan 7, también con quién hizo cada cosa.
        more = self.client.get(reverse("social:feed"), {"ver": "siguiendo", "antes": cursor}, HTTP_HX_REQUEST="true")
        self.assertEqual((len(more.context["activities"]), more.context["next_cursor"]), (7, ""))
        self.assertContains(more, 'class="activity-author"')
        # Sin HTMX lleva a la portada desde ese punto.
        response = self.client.get(reverse("social:feed"), {"ver": "siguiendo", "antes": cursor})
        self.assertRedirects(response, f"{reverse('home')}?{query}")


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class PostTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        LibraryEntry.objects.create(user=cls.ana, game=cls.hades, status=LibraryEntry.Status.PLAYING)

    @classmethod
    def tearDownClass(cls):
        """Borra las imágenes que han subido los tests."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.force_login(self.ana)

    def publish(self, **data):
        return self.client.post(reverse("social:post_new"), {"text": "", "game": "", **data})

    def test_the_home_box_replaces_still_playing_and_offers_your_games(self):
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Sigues jugando")
        self.assertContains(response, 'action="/publicar/"')
        self.assertContains(response, f'name="game" value="{self.hades.pk}"')
        # Desde la ficha de otro juego, ya va sobre ese juego.
        celeste = Game.objects.create(name="Celeste", slug="celeste")
        response = self.client.get(reverse("social:post_new"), {"juego": celeste.pk})
        self.assertEqual((response.context["composer_games"], response.context["composer_game"]), ([celeste, self.hades], celeste.pk))
        self.assertContains(self.client.get(celeste.get_absolute_url()), f"/publicar/?juego={celeste.pk}")

    def test_publishing_goes_to_the_feed(self):
        response = self.publish(text="  Por fin he pasado al **jefe**.  ", game=self.hades.pk)
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        post = Post.objects.get()
        self.assertEqual((post.user, post.text, post.game), (self.ana, "Por fin he pasado al **jefe**.", self.hades))
        item = Activity.objects.get()
        self.assertEqual((item.kind, item.post, item.game, item.summary), ("post", post, self.hades, "publicó sobre Hades"))
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Publicado.")
        self.assertContains(response, "<strong>jefe</strong>")
        self.assertContains(response, post.get_absolute_url())
        # Luis la ve en Descubrir y en el perfil de Ana.
        self.client.force_login(self.luis)
        self.assertContains(self.client.get(reverse("home"), {"ver": "descubrir"}), "<strong>jefe</strong>")
        self.assertContains(self.client.get(reverse("profile", args=["ana"]), {"vista": "actividad"}), "<strong>jefe</strong>")

    def test_needs_text_or_images(self):
        response = self.publish(text="   ")
        self.assertContains(response, "Escribe algo o añade alguna imagen.")
        self.assertFalse(Post.objects.exists())
        response = self.publish(text="x" * 2001)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Post.objects.exists())

    def test_images_are_converted_and_at_most_four(self):
        self.publish(imagenes=[image_upload("a.png"), image_upload("b.png")])
        post = Post.objects.get()
        first, second = post.images.all()
        self.assertTrue(first.image.name.startswith(f"publicaciones/{self.ana.pk}/post-"))
        self.assertTrue(first.thumb.name.startswith(f"publicaciones/{self.ana.pk}/post_thumb-"))
        with Image.open(first.image.path) as big, Image.open(first.thumb.path) as small:
            self.assertEqual((big.format, big.size, small.size), ("WEBP", (1920, 960), (720, 360)))
        self.assertContains(self.client.get(post.get_absolute_url()), first.thumb.url)
        response = self.publish(text="Muchas", imagenes=[image_upload(f"{n}.png") for n in range(5)])
        self.assertContains(response, "Caben 4 imágenes por publicación")
        self.assertEqual(Post.objects.count(), 1)
        # Al borrarla se van también sus archivos y su actividad.
        path = Path(first.image.path)
        self.client.post(reverse("social:post_delete", args=[post.pk]))
        self.assertFalse(path.exists())
        self.assertFalse(Activity.objects.exists())

    def test_only_its_author_can_delete_it(self):
        self.publish(text="Mía")
        post = Post.objects.get()
        self.client.force_login(self.luis)
        self.assertEqual(self.client.post(reverse("social:post_delete", args=[post.pk])).status_code, 404)
        self.assertNotContains(self.client.get(post.get_absolute_url()), reverse("social:post_delete", args=[post.pk]))
        self.client.force_login(self.ana)
        self.assertContains(self.client.get(post.get_absolute_url()), reverse("social:post_delete", args=[post.pk]))
        self.assertRedirects(self.client.post(reverse("social:post_delete", args=[post.pk])), reverse("home"))
        self.assertFalse(Post.objects.exists())

    def test_private_profiles_posts_stay_hidden(self):
        self.publish(text="Secreta")
        post = Post.objects.get()
        self.ana.profile.is_public = False
        self.ana.profile.save()
        self.assertEqual(self.client.get(post.get_absolute_url()).status_code, 200)
        self.client.force_login(self.luis)
        self.assertEqual(self.client.get(post.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get(reverse("home"), {"ver": "descubrir"}), "Secreta")
        self.assertEqual(self.client.post(reverse("social:post_like", args=[post.pk])).status_code, 404)

    def test_spoilers_are_covered(self):
        self.publish(text="El final", has_spoilers="on")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Es un spoiler · Verla")

    def test_likes_notify_the_author_once(self):
        self.publish(text="¿Os gusta?")
        post = Post.objects.get()
        url = reverse("social:post_like", args=[post.pk])
        self.assertEqual(self.client.post(url).status_code, 400)  # la propia, no
        self.client.force_login(self.luis)
        response = self.client.post(url, HTTP_HX_REQUEST="true")
        self.assertContains(response, "is-on")
        self.assertTrue(PostLike.objects.filter(user=self.luis, post=post).exists())
        notice = Notification.objects.get(user=self.ana)
        self.assertEqual((notice.kind, notice.actor, notice.url), ("post_like", self.luis, post.get_absolute_url()))
        self.assertEqual(notice.text, "A luis le ha gustado tu publicación.")
        self.client.post(url)
        self.client.post(url)
        self.assertEqual(Notification.objects.filter(user=self.ana).count(), 1)
        self.assertContains(self.client.get(post.get_absolute_url()), "1<span")

    def test_others_can_report_it(self):
        admin_user = User.objects.create_user("admin", "admin@example.com", "x", is_staff=True)
        self.publish(text="Spam")
        post = Post.objects.get()
        url = reverse("social:post_report", args=[post.pk])
        self.assertEqual(self.client.post(url, {"reason": "spam"}).status_code, 400)  # la propia, no
        self.client.force_login(self.luis)
        self.assertContains(self.client.get(post.get_absolute_url()), "Denunciar")
        self.assertRedirects(self.client.post(url, {"reason": "spam"}), post.get_absolute_url())
        report = Report.objects.get()
        self.assertEqual((report.target, report.reporter, report.target_kind), (post, self.luis, "publicación"))
        self.assertTrue(Notification.objects.filter(user=admin_user, kind="report").exists())
        self.assertContains(self.client.get(post.get_absolute_url()), "Ya lo has denunciado")


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class PostPagesTests(TestCase):
    """Las publicaciones fuera del feed: el spoiler de cada imagen, la pestaña Publicaciones del perfil, las de la ficha
    del juego y Guardados."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")

    @classmethod
    def tearDownClass(cls):
        """Borra las imágenes que han subido los tests."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def make_private(self, user):
        user.profile.is_public = False
        user.profile.save()

    def test_each_image_can_be_a_spoiler(self):
        self.client.force_login(self.ana)
        self.client.post(reverse("social:post_new"), {
            "text": "Mis capturas", "game": "", "spoiler_nueva": ["1"],
            "imagenes": [image_upload("a.png", (400, 300)), image_upload("b.png", (400, 300))],
        })
        post = Post.objects.get()
        first, second = post.images.all()
        self.assertEqual((first.is_spoiler, second.is_spoiler, post.has_spoilers), (False, True, False))
        response = self.client.get(post.get_absolute_url())
        self.assertContains(response, 'class="gallery-tile is-spoiler"', count=1)
        self.assertContains(response, "Imagen 2: es un spoiler, púlsala para verla")
        # Las casillas de cada miniatura las pinta el script de la caja de publicar.
        self.assertContains(self.client.get(reverse("social:post_new")), 'box.name = "spoiler_nueva"')

    def test_profile_tab_lists_posts_in_batches(self):
        for n in range(12):
            Post.objects.create(user=self.ana, text=f"Texto-{n:02d}", game=self.hades if n % 2 else None)
        self.client.force_login(self.luis)
        response = self.client.get(reverse("profile", args=["ana"]), {"vista": "publicaciones"})
        self.assertContains(response, "Publicaciones <span>12</span>")
        self.assertEqual([post.text for post in response.context["posts"]], [f"Texto-{n:02d}" for n in range(11, 1, -1)])
        self.assertContains(response, "Publicó sobre")
        more = response.context["more_url"]
        self.assertContains(response, f'hx-get="{more}"')
        # Sin HTMX, «Cargar más» lleva a la pestaña desde ese punto.
        self.assertIn("vista=publicaciones", self.client.get(more)["Location"])
        response = self.client.get(more, HTTP_HX_REQUEST="true")
        self.assertEqual([post.text for post in response.context["posts"]], ["Texto-01", "Texto-00"])
        self.assertNotContains(response, "Cargar más")
        # A su dueño le dice cómo empezar; a los demás, que aún no hay nada.
        response = self.client.get(reverse("profile", args=["luis"]), {"vista": "publicaciones"})
        self.assertContains(response, "Aún no has publicado nada.")
        self.assertContains(response, reverse("social:post_new"))
        # Un perfil privado no enseña las suyas ni por la dirección de «Cargar más».
        self.make_private(self.ana)
        self.assertEqual(self.client.get(more, HTTP_HX_REQUEST="true").status_code, 404)

    def test_game_page_shows_the_latest_of_its_community(self):
        Post.objects.create(user=self.ana, text="Sin imágenes", game=self.hades)
        pictured = Post.objects.create(user=self.luis, text="Con captura", game=self.hades)
        PostImage.objects.create(post=pictured, igdb_image_id="sc6abc", position=0)
        celeste = Game.objects.create(name="Celeste", slug="celeste")
        Post.objects.create(user=self.ana, text="De otro juego", game=celeste)
        hidden = User.objects.create_user("oculta", "oculta@example.com", "x")
        self.make_private(hidden)
        Post.objects.create(user=hidden, text="Secreta", game=self.hades)

        response = self.client.get(self.hades.get_absolute_url())
        self.assertContains(response, 'Comunidad <span class="muted">2</span>')
        self.assertContains(response, "Comunidad <span>2</span>")  # en la barra Ficha · Comunidad · Listas
        url = reverse("social:game_posts", args=["hades"])
        self.assertContains(response, f'hx-get="{url}" hx-trigger="intersect once"')
        self.assertNotContains(response, "Sin imágenes")  # llega después, con HTMX
        community_url = reverse("social:community", args=["hades"])
        self.assertRedirects(self.client.get(url), community_url, fetch_redirect_response=False)
        response = self.client.get(url, HTTP_HX_REQUEST="true")
        self.assertEqual([post.text for post in response.context["posts"]], ["Con captura", "Sin imágenes"])
        # En su propia ficha no se repite el juego, pero sí quién la ha publicado.
        self.assertNotContains(response, 'class="activity-game"')
        self.assertContains(response, 'class="activity-author"')
        self.assertNotContains(response, "Ver toda la comunidad")  # caben las dos
        # Las que llevan imágenes tienen su pestaña en la comunidad.
        response = self.client.get(community_url, {"ver": "imagenes"})
        self.assertEqual([post.text for post in response.context["posts"]], ["Con captura"])
        # La del perfil privado solo la ve su autora.
        self.client.force_login(hidden)
        self.assertContains(self.client.get(self.hades.get_absolute_url()), 'Comunidad <span class="muted">3</span>')

    def test_empty_game_page_says_so(self):
        celeste = Game.objects.create(name="Celeste", slug="celeste")
        response = self.client.get(celeste.get_absolute_url())
        self.assertContains(response, "Aún nadie ha escrito sobre Celeste.")
        self.assertNotContains(response, reverse("social:game_posts", args=["celeste"]))

    def test_saving_posts(self):
        post = Post.objects.create(user=self.ana, text="Guía de los jefes", game=self.hades)
        other = Post.objects.create(user=self.ana, text="Otra cosa")
        activity.post_published(post)
        url = reverse("social:save_post", args=[post.pk])
        self.assertEqual(self.client.post(url).status_code, 302)  # sin sesión, a iniciarla
        self.assertFalse(SavedPost.objects.exists())
        self.client.force_login(self.luis)
        response = self.client.post(url, HTTP_HX_REQUEST="true")
        self.assertContains(response, "save-btn is-on")
        self.assertTrue(SavedPost.objects.filter(user=self.luis, post=post).exists())
        self.assertFalse(Notification.objects.filter(user=self.ana).exists())  # su autora no se entera
        self.assertContains(self.client.get(reverse("home"), {"ver": "descubrir"}), "save-btn is-on")
        self.assertContains(self.client.get(post.get_absolute_url()), "save-btn is-on")
        self.client.post(reverse("social:save_post", args=[other.pk]))
        response = self.client.get(reverse("social:saved"))
        # La última que ha guardado, primero.
        self.assertEqual([saved.text for saved in response.context["posts"]], ["Otra cosa", "Guía de los jefes"])
        self.assertContains(response, "save-btn is-on", count=2)
        # Pulsar otra vez la quita, y sin HTMX vuelve a donde estaba.
        self.assertRedirects(self.client.post(url, {"next": reverse("social:saved")}), reverse("social:saved"))
        self.assertEqual([saved.text for saved in self.client.get(reverse("social:saved")).context["posts"]], ["Otra cosa"])
        # Si su autora hace privado su perfil, desaparece de Guardados y ya no se puede guardar.
        self.make_private(self.ana)
        self.assertEqual(self.client.get(reverse("social:saved")).context["posts"], [])
        self.assertEqual(self.client.post(url).status_code, 404)
        # También se pueden guardar las propias.
        self.client.force_login(self.ana)
        self.client.post(url)
        self.assertEqual([saved.text for saved in self.client.get(reverse("social:saved")).context["posts"]], ["Guía de los jefes"])
        self.assertContains(self.client.get(reverse("home")), reverse("social:saved"))  # en el menú

    def test_saved_page_goes_in_batches_by_when_you_saved_them(self):
        start = timezone.now() - timedelta(days=1)
        posts = [Post.objects.create(user=self.ana, text=f"Guardada-{n:02d}") for n in range(12)]
        # La primera publicada es la última guardada.
        for minutes, post in enumerate(reversed(posts)):
            saved = SavedPost.objects.create(user=self.luis, post=post)
            SavedPost.objects.filter(pk=saved.pk).update(created_at=start + timedelta(minutes=minutes))
        self.client.force_login(self.luis)
        response = self.client.get(reverse("social:saved"))
        self.assertEqual([post.text for post in response.context["posts"]], [f"Guardada-{n:02d}" for n in range(10)])
        response = self.client.get(response.context["more_url"], HTTP_HX_REQUEST="true")
        self.assertEqual([post.text for post in response.context["posts"]], ["Guardada-10", "Guardada-11"])
        self.assertIsNone(response.context.get("more_url"))
        self.assertEqual(self.client.get(reverse("social:saved")).status_code, 200)


class PostCommentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        cls.post = Post.objects.create(user=cls.ana, text="¿A qué jugáis este finde?")
        activity.post_published(cls.post)

    def comment(self, user, text, htmx=False):
        self.client.force_login(user)
        headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
        return self.client.post(reverse("social:post_comment", args=[self.post.pk]), {"text": text}, **headers)

    def test_comments_notify_the_author_and_show_their_count(self):
        response = self.comment(self.luis, "Al **Hades**, como siempre.")
        self.assertRedirects(response, f"{self.post.get_absolute_url()}#comentarios", fetch_redirect_response=False)
        self.comment(self.luis, "Y algo de Celeste.")
        self.comment(self.ana, "¡Buena elección!")  # los suyos no avisan
        self.assertEqual(PostComment.objects.count(), 3)
        notice = Notification.objects.get(user=self.ana)
        self.assertEqual((notice.kind, notice.actor, notice.text), ("post_comment", self.luis, "luis ha comentado tu publicación."))
        response = self.client.get(self.post.get_absolute_url())
        self.assertContains(response, "<strong>Hades</strong>")
        self.assertContains(response, 'class="own-tag">Autor')
        self.assertEqual(self.client.get(reverse("home")).context["activities"][0].post.comment_count, 3)

    def test_with_htmx_the_thread_and_the_counter_change_in_place(self):
        response = self.comment(self.luis, "Desde HTMX.", htmx=True)
        self.assertContains(response, "Desde HTMX.")
        self.assertContains(response, f'id="post-comment-count-{self.post.pk}" hx-swap-oob="true">1<')
        # Uno en blanco no se guarda: vuelve el formulario con el error.
        response = self.comment(self.luis, "   ", htmx=True)
        self.assertContains(response, 'class="errorlist')
        self.assertEqual(PostComment.objects.count(), 1)

    def test_only_the_writer_or_the_post_author_can_delete_a_comment(self):
        self.comment(self.luis, "Borrable.")
        comment = PostComment.objects.get()
        url = reverse("social:post_comment_delete", args=[comment.pk])
        self.client.force_login(self.eva)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.ana)
        self.assertRedirects(self.client.post(url), f"{self.post.get_absolute_url()}#comentarios", fetch_redirect_response=False)
        self.assertFalse(PostComment.objects.exists())

    def test_others_can_report_a_comment(self):
        self.comment(self.luis, "Spam.")
        comment = PostComment.objects.get()
        url = reverse("social:post_comment_report", args=[comment.pk])
        self.assertEqual(self.client.post(url, {"reason": "spam"}).status_code, 400)  # el propio, no
        self.client.force_login(self.eva)
        self.client.post(url, {"reason": "spam"})
        self.assertEqual(Report.objects.get().target, comment)

    def test_private_posts_cannot_be_commented_by_others(self):
        self.ana.profile.is_public = False
        self.ana.profile.save()
        self.assertEqual(self.comment(self.luis, "Hola").status_code, 404)
        self.assertEqual(self.comment(self.ana, "Solo yo").status_code, 302)


@override_settings(DEBUG=True)
class SeedTests(TestCase):
    def test_seed_builds_activity_and_follows_and_can_run_twice(self):
        for n in range(8):
            Game.objects.create(name=f"Juego {n}", slug=f"juego-{n}", cover_image_id=f"co{n}")
        for name in ("demo1", "demo2", "demo3"):
            User.objects.create_user(name, f"{name}@example.com", "x")
        for _ in range(2):
            call_command("seed_test_profile", stdout=io.StringIO())
        tester = User.objects.get(username="tester")
        self.assertEqual(tester.activities.filter(kind="import").count(), 1)
        self.assertEqual(tester.activities.filter(kind="game").count(), 8)
        self.assertEqual(tester.activities.exclude(review=None).count(), 4)
        self.assertEqual((tester.followers.count(), tester.following.count()), (3, 2))
        self.assertEqual(Notification.objects.filter(user=tester, kind="follow").count(), 3)
        # demo2 reseña un juego y hace su versión de la tier list abierta del usuario de prueba, una sola vez aunque la
        # semilla se pase dos veces.
        self.assertEqual(Activity.objects.filter(user__username="demo2").count(), 2)
        self.assertEqual(Activity.objects.filter(user__username="demo2", kind="list").count(), 1)
        tiers = GameList.objects.get(user=tester, title="Mis juegos, por niveles")
        self.assertTrue(tiers.is_open)
        self.assertEqual(sorted(tiers.versions.values_list("user__username", flat=True)), ["demo1", "demo2"])


class AchievementActivityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.title = ExternalTitle.objects.create(platform="steam", external_id="1145360", name="Hades", game=cls.hades)

    def test_only_what_deserves_the_feed(self):
        row = ImportedTitle.objects.create(user=self.ana, title=self.title, minutes=600)
        common = Achievement.objects.create(title=self.title, api_name="A", name="Empezar", percent=80)
        rare = Achievement.objects.create(title=self.title, api_name="B", name="Sin morir", percent=1.5)
        hidden = Achievement.objects.create(title=self.title, api_name="C", name="El final", percent=2.0, hidden=True)
        now = timezone.now()

        def unlock(achievement, days_ago=0):
            """El logro achievement conseguido por ana hace days_ago días, como lo devuelve save_unlocked."""
            return UnlockedAchievement(imported=row, achievement=achievement, unlocked_at=now - timedelta(days=days_ago))

        # Uno común no sale.
        row.set_achievements(1, 3)
        self.assertEqual(activity.achievements_read(self.ana, [row], [unlock(common)], {row.pk: (0, 3, False)}), [])
        # Con los dos que faltaban, rarísimos, los tiene todos: sale, con los rarísimos del más raro al menos.
        row.set_achievements(3, 3)
        made = activity.achievements_read(self.ana, [row], [unlock(rare), unlock(hidden, 1)], {row.pk: (1, 3, False)})
        self.assertEqual(len(made), 1)
        self.assertEqual(made[0].trophy_verb, "consiguió todos los logros de")
        self.assertEqual([item["name"] for item in made[0].data["rare"]], ["Sin morir", "El final"])
        # Los de hace semanas (los de una primera importación) no salen.
        self.assertEqual(activity.achievements_read(self.ana, [row], [unlock(rare, 30)], {row.pk: (2, 3, False)}), [])
        # En su pestaña Actividad, el oculto va sin nombre.
        self.client.force_login(self.ana)
        response = self.client.get(reverse("profile", args=["ana"]) + "?vista=actividad")
        self.assertContains(response, "onsiguió todos los logros de")
        self.assertContains(response, "Sin morir")
        self.assertContains(response, "Un logro oculto")
        self.assertNotContains(response, "El final")


class AffinityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        cls.zoe = User.objects.create_user("zoe", "zoe@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.games = [Game.objects.create(name=f"Juego {n}", slug=f"juego-{n}") for n in range(6)]
        Follow.objects.create(follower=cls.ana, followed=cls.luis)
        Follow.objects.create(follower=cls.ana, followed=cls.eva)

    def review(self, user, game, rating=None, days_ago=0):
        """Una reseña publicada de user sobre game hace days_ago días."""
        return Review.objects.create(
            user=user, game=game, text="Lo que me ha parecido.", rating=rating,
            published_at=timezone.now() - timedelta(days=days_ago),
        )

    def test_people_you_follow_on_the_game_page(self):
        LibraryEntry.objects.create(
            user=self.luis, game=self.hades, status="completed", rating=9, steam_playtime_minutes=62 * 60,
        )
        LibraryEntry.objects.create(user=self.eva, game=self.hades, status="playing", rating=6)
        self.review(self.eva, self.hades, rating=6)
        # zoe no es de la gente que sigue ana: no cuenta.
        LibraryEntry.objects.create(user=self.zoe, game=self.hades, status="completed", rating=2)
        friends = affinity.friends_on_game(self.ana, self.hades)
        # Primero quien tiene reseña; la media es de sus notas en estrellas: (4,5 + 3) / 2.
        self.assertEqual([entry.user for entry in friends["people"]], [self.eva, self.luis])
        self.assertEqual((friends["count"], friends["rated"], friends["average"]), (2, 2, 3.75))
        self.assertIsNotNone(friends["people"][0].review)
        self.client.force_login(self.ana)
        response = self.client.get(self.hades.get_absolute_url())
        self.assertContains(response, "Gente que sigues")
        self.assertContains(response, "Leer su reseña")
        self.assertContains(response, "62 h")
        # De un perfil privado no sale nada; quien no sigue a nadie no tiene recuadro.
        Profile.objects.filter(user=self.eva).update(is_public=False)
        self.assertEqual([entry.user for entry in affinity.friends_on_game(self.ana, self.hades)["people"]], [self.luis])
        self.assertIsNone(affinity.friends_on_game(self.luis, self.hades))
        self.client.force_login(self.luis)
        self.assertNotContains(self.client.get(self.hades.get_absolute_url()), "Gente que sigues")

    def test_reviews_of_people_you_follow_go_first(self):
        followed = self.review(self.luis, self.hades, days_ago=5)
        other = self.review(self.zoe, self.hades)
        self.client.force_login(self.ana)
        response = self.client.get(self.hades.get_absolute_url())
        self.assertEqual([review.pk for review in response.context["reviews"]], [followed.pk, other.pk])
        self.assertContains(response, '<span class="own-tag follow-tag">Siguiendo</span>', html=True)
        # Ordenadas por «me gusta», también delante.
        response = self.client.get(self.hades.get_absolute_url() + "?resenas=gustadas")
        self.assertEqual([review.pk for review in response.context["reviews"]], [followed.pk, other.pk])
        self.client.logout()
        response = self.client.get(self.hades.get_absolute_url())
        self.assertEqual([review.pk for review in response.context["reviews"]], [other.pk, followed.pk])

    def test_in_common_compares_ratings_when_there_are_enough(self):
        for game, (mine, theirs) in zip(self.games, [(10, 9), (8, 8), (6, 7), (4, 5), (2, 2), (10, 3)]):
            LibraryEntry.objects.create(user=self.ana, game=game, status="played", rating=mine)
            LibraryEntry.objects.create(user=self.luis, game=game, status="played", rating=theirs, steam_playtime_minutes=600)
        LibraryEntry.objects.create(user=self.luis, game=self.hades, status="playing")
        common = affinity.in_common(self.ana, self.luis)
        self.assertEqual((common["count"], common["rated"]), (6, 6))
        # Diferencias en estrellas: 0,5 + 0 + 0,5 + 0,5 + 0 + 3,5 = 5, entre 6.
        self.assertAlmostEqual(common["distance"], 5 / 6)
        self.assertEqual(common["discrepancy"]["game"], self.games[5])
        self.assertEqual(
            common["summary"],
            "Puntuáis parecido: de media os separan 0,8 estrellas en los 6 juegos que habéis valorado los dos.",
        )
        self.client.force_login(self.ana)
        response = self.client.get(reverse("profile", args=["luis"]) + "?vista=comun")
        self.assertContains(response, 'href="?vista=comun">En común <span>6</span></a>')
        self.assertContains(response, "Donde más discrepáis")
        self.assertContains(response, "Juego 5")
        # En tu propio perfil no hay pestaña En común, y sin sesión tampoco.
        self.assertNotContains(self.client.get(reverse("profile", args=["ana"])), "?vista=comun")
        self.client.logout()
        self.assertNotContains(self.client.get(reverse("profile", args=["luis"]) + "?vista=comun"), "En común")

    def test_in_common_without_enough_ratings_talks_about_games_and_genres(self):
        rpg = Genre.objects.create(name="Rol", slug="rol")
        for game in self.games[:3]:
            game.genres.add(rpg)
            LibraryEntry.objects.create(user=self.ana, game=game, status="played")
            LibraryEntry.objects.create(user=self.luis, game=game, status="played")
        common = affinity.in_common(self.ana, self.luis)
        self.assertIsNone(common["distance"])
        self.assertEqual(
            common["summary"],
            "Tenéis 3 juegos en común y os van los mismos géneros. Para comparar vuestras notas hacen falta 5 juegos "
            "valorados por los dos (lleváis 0).",
        )
        self.assertEqual([genre.name for genre in common["genres"]], ["Rol"])
        self.assertEqual(affinity.in_common(self.ana, self.zoe)["summary"], "Aún no tenéis ningún juego en común.")

    def test_a_review_from_someone_you_follow_of_a_game_you_want(self):
        WishlistItem.objects.create(user=self.ana, game=self.hades)
        Follow.objects.create(follower=self.zoe, followed=self.luis)
        LibraryEntry.objects.create(user=self.zoe, game=self.hades, status="backlog")
        # eva no sigue a luis: aunque lo quiera, no se le avisa.
        WishlistItem.objects.create(user=self.eva, game=self.hades)
        review = self.review(self.luis, self.hades, rating=9)
        affinity.notify_followers(review)
        affinity.notify_followers(review)
        notes = Notification.objects.filter(kind=Notification.Kind.FOLLOWED_REVIEW).select_related("user")
        self.assertEqual(sorted((note.user.username, note.text) for note in notes), [
            ("ana", "luis ha reseñado Hades, que tienes en «Lo quiero»."),
            ("zoe", "luis ha reseñado Hades, que tienes en tu pendiente."),
        ])
        # De un perfil privado no avisa a nadie: nadie más puede leer la reseña.
        Notification.objects.all().delete()
        Profile.objects.filter(user=self.luis).update(is_public=False)
        affinity.notify_followers(Review.objects.select_related("user__profile").get(pk=review.pk))
        self.assertFalse(Notification.objects.exists())

    def test_who_to_follow_on_home(self):
        LibraryEntry.objects.create(user=self.ana, game=self.hades, status="played")
        LibraryEntry.objects.create(user=self.zoe, game=self.hades, status="played")
        self.client.force_login(self.ana)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "A quién seguir")
        self.assertEqual([person.username for person in response.context["who_to_follow"]], ["zoe"])
        # Quien no sigue a nadie ya tiene las sugerencias en el feed: la columna no las repite.
        self.client.force_login(self.zoe)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["who_to_follow"], [])
        self.assertNotContains(response, "A quién seguir")


class CommunityTests(TestCase):
    """La comunidad de cada juego: sus pestañas, los hilos y las preguntas con sus respuestas, lo que se pliega según lo
    que lleva jugado quien lee, «Me ha servido», «¿Cómo se consigue?» y sus avisos."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana", "ana@example.com", "x")
        cls.luis = User.objects.create_user("luis", "luis@example.com", "x")
        cls.eva = User.objects.create_user("eva", "eva@example.com", "x")
        cls.hades = Game.objects.create(name="Hades", slug="hades")
        cls.title = ExternalTitle.objects.create(platform="steam", external_id="1145360", name="Hades", game=cls.hades)
        cls.chapter = Achievement.objects.create(title=cls.title, api_name="CH5", name="Capítulo 5", percent=40, position=5)
        cls.ending = Achievement.objects.create(
            title=cls.title, api_name="END", name="El final", percent=3, position=9, hidden=True,
        )

    def play(self, user, hours, status=LibraryEntry.Status.PLAYING):
        """user tiene Hades en su biblioteca con hours horas importadas de Steam."""
        LibraryEntry.objects.update_or_create(
            user=user, game=self.hades, defaults={"status": status, "steam_playtime_minutes": hours * 60},
        )

    def unlock(self, user, achievement):
        """user tiene achievement, leído de Steam uno a uno."""
        imported, _ = ImportedTitle.objects.get_or_create(user=user, title=self.title, defaults={"minutes": 600})
        UnlockedAchievement.objects.create(imported=imported, achievement=achievement, unlocked_at=timezone.now())

    def thread(self, user, title="¿Merece la pena el modo difícil?", kind=Post.Kind.THREAD, **fields):
        """Un hilo (o una pregunta) de user en Hades, con cómo iba al escribirlo."""
        post = Post(user=user, game=self.hades, kind=kind, title=title, **fields)
        post.take_snapshot(user, self.hades)
        post.save()
        return post

    def reply(self, user, post, text="Sí, merece la pena.", htmx=False, **data):
        self.client.force_login(user)
        headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
        return self.client.post(reverse("social:thread_reply", args=[post.pk]), {"text": text, **data}, **headers)

    def test_threads_and_questions_live_in_the_game_community(self):
        self.play(self.ana, 10)
        self.client.force_login(self.ana)
        new = reverse("social:thread_new", args=["hades"])
        self.assertContains(self.client.get(new, {"tipo": "pregunta"}), "Preguntar")
        response = self.client.post(new, {"kind": "thread", "title": "  ", "text": "Sin título no vale"})
        self.assertContains(response, "Ponle un título")
        response = self.client.post(new, {"kind": "thread", "title": "Builds para el jefe final", "text": ""})
        thread = Post.objects.get(title="Builds para el jefe final")
        self.assertRedirects(response, thread.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual(thread.get_absolute_url(), f"/juegos/hades/comunidad/{thread.pk}/")
        self.assertEqual((thread.kind, thread.game, thread.hours, thread.status), ("thread", self.hades, 10, "playing"))
        self.assertTrue(Activity.objects.filter(post=thread).exists())  # sale en el feed de quien la sigue
        self.client.post(new, {"kind": "question", "title": "¿Cuánto dura?"})
        Post.objects.create(user=self.luis, game=self.hades, text="Mi primera escapada")
        hidden = User.objects.create_user("oculta", "oculta@example.com", "x")
        Profile.objects.filter(user=hidden).update(is_public=False)
        Post.objects.create(user=hidden, game=self.hades, kind=Post.Kind.THREAD, title="Secreto")

        url = reverse("social:community", args=["hades"])
        response = self.client.get(url)
        self.assertEqual(
            [post.title or post.text for post in response.context["posts"]],
            ["Mi primera escapada", "¿Cuánto dura?", "Builds para el jefe final"],
        )
        self.assertEqual([(label, count) for label, _, _, count in response.context["tabs"]], [
            ("Todo", 3), ("Hilos", 1), ("Preguntas", 1), ("Con imágenes", 0),
        ])
        self.assertContains(response, 'class="thread-kind is-question">Pregunta')
        self.assertContains(response, "Sin resolver")
        self.assertContains(response, "Comunidad <span>3</span>")
        self.assertEqual([post.title for post in self.client.get(url, {"ver": "hilos"}).context["posts"]], [
            "Builds para el jefe final",
        ])
        self.assertEqual([post.title for post in self.client.get(url, {"ver": "preguntas"}).context["posts"]], [
            "¿Cuánto dura?",
        ])
        # Lo de un perfil privado solo lo ve su dueña.
        self.client.force_login(hidden)
        self.assertEqual(len(self.client.get(url).context["posts"]), 4)
        # Su vieja dirección de publicación lleva al hilo, y en el feed sale con su título y sin su texto.
        self.client.force_login(self.luis)
        Follow.objects.follow(self.luis, self.ana)
        old = reverse("social:post", args=["ana", thread.pk])
        self.assertRedirects(self.client.get(old), thread.get_absolute_url(), fetch_redirect_response=False)
        feed = self.client.get(reverse("home"))
        self.assertContains(feed, "abrió un hilo")
        self.assertContains(feed, 'class="thread-card-title"')
        # La comunidad de una edición es la de su juego.
        Game.objects.create(name="Hades GOTY", slug="hades-goty", parent=self.hades)
        self.assertRedirects(self.client.get(reverse("social:community", args=["hades-goty"])), url)

    def test_replies_quote_bump_the_thread_and_notify(self):
        thread = self.thread(self.ana)
        before = Post.objects.get(pk=thread.pk).last_activity_at
        self.play(self.luis, 20)
        response = self.reply(self.luis, thread)
        first = PostComment.objects.get()
        self.assertRedirects(response, f"{thread.get_absolute_url()}#respuesta-{first.pk}", fetch_redirect_response=False)
        self.assertEqual(first.hours, 20)
        self.assertGreater(Post.objects.get(pk=thread.pk).last_activity_at, before)
        notice = Notification.objects.get(user=self.ana)
        self.assertEqual((notice.kind, notice.actor), (Notification.Kind.THREAD_REPLY, self.luis))
        self.assertEqual(notice.text, "luis ha respondido en tu hilo «¿Merece la pena el modo difícil?».")
        # Eva contesta a luis: avisa a ana, por su hilo, y a luis, por su respuesta.
        self.reply(self.eva, thread, "No estoy de acuerdo.", reply_to=first.pk)
        self.assertEqual(Notification.objects.get(user=self.luis).kind, Notification.Kind.REPLY)
        self.assertEqual(Notification.objects.filter(user=self.ana, actor=self.eva).count(), 1)
        # Ana contesta a eva en su propio hilo: solo le llega a eva.
        second = PostComment.objects.get(user=self.eva)
        self.reply(self.ana, thread, "Gracias a los dos.", reply_to=second.pk)
        self.assertEqual(Notification.objects.get(user=self.eva).text, "ana te ha respondido en «¿Merece la pena el modo difícil?».")
        self.assertEqual(Notification.objects.filter(user=self.ana).count(), 2)
        response = self.client.get(thread.get_absolute_url())
        self.assertContains(response, "En respuesta a luis")
        self.assertContains(response, 'class="own-tag">Abrió el hilo')
        self.assertContains(response, "20 h")
        # Con HTMX, las respuestas y el contador cambian en su sitio; no se contesta a respuestas de otro hilo.
        other = self.thread(self.eva, "Otro hilo")
        response = self.reply(self.luis, other, "Hola", htmx=True)
        self.assertContains(response, f'id="thread-reply-count-{other.pk}" hx-swap-oob="true">1<')
        self.reply(self.luis, other, "Cruzada", reply_to=first.pk)
        self.assertFalse(PostComment.objects.filter(text="Cruzada").exists())
        # Con «Hilos y preguntas» apagado, ya no llegan.
        Notification.objects.all().delete()
        self.ana.profile.notification_prefs = {"comunidad": {"campana": False}}
        self.ana.profile.save()
        self.reply(self.luis, thread, "Una más")
        self.assertFalse(Notification.objects.filter(user=self.ana).exists())

    def test_closed_threads_and_plain_posts(self):
        thread = self.thread(self.ana, closed=True)
        self.assertEqual(self.reply(self.luis, thread).status_code, 403)
        self.assertContains(self.client.get(thread.get_absolute_url()), "Este hilo está cerrado")
        post = Post.objects.create(user=self.ana, game=self.hades, text="Una publicación")
        self.assertEqual(self.reply(self.luis, post).status_code, 400)
        # Y en los hilos no se comenta como en las publicaciones.
        response = self.client.post(reverse("social:post_comment", args=[thread.pk]), {"text": "Hola"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(PostComment.objects.exists())

    def test_what_goes_ahead_of_you_is_folded(self):
        self.play(self.ana, 50)
        thread = self.thread(self.ana, text="El jefe final se derrota así.")
        url = thread.get_absolute_url()
        ahead = "Se escribió a las 50 h y tú llevas 10 h"
        self.play(self.luis, 10)
        self.client.force_login(self.luis)
        response = self.client.get(url)
        self.assertContains(response, ahead)
        self.assertContains(response, "a partir de las <strong>20 h</strong>")
        self.assertContains(self.client.get(reverse("social:community", args=["hades"])), "Va por delante de ti")
        # Con 45 h ya no va tan por delante; quien lo ha terminado y quien lo escribió lo ven todo.
        self.play(self.luis, 45)
        self.assertNotContains(self.client.get(url), "Se escribió a las")
        self.play(self.eva, 5, LibraryEntry.Status.COMPLETED)
        self.client.force_login(self.eva)
        self.assertNotContains(self.client.get(url), "Se escribió a las")
        self.client.force_login(self.ana)
        self.assertNotContains(self.client.get(url), "Se escribió a las")
        # Las respuestas, igual: la de eva, escrita a las 80 h, se le pliega a luis.
        self.play(self.eva, 80)
        self.reply(self.eva, thread, "Y luego viene el epílogo.")
        self.play(self.luis, 10)
        self.client.force_login(self.luis)
        self.assertContains(self.client.get(url), "Se escribió a las 80 h y tú llevas 10 h")

    def test_spoilers_up_to_an_achievement(self):
        self.unlock(self.ana, self.chapter)
        self.client.force_login(self.ana)
        new = reverse("social:thread_new", args=["hades"])
        response = self.client.get(new)
        self.assertContains(response, "¿Hasta dónde destripa?")
        self.assertContains(response, '<option value="{}">Capítulo 5</option>'.format(self.chapter.pk))
        self.assertNotContains(response, "El final")  # solo los que tiene ella
        self.client.post(new, {
            "kind": "thread", "title": "Lo que pasa en el capítulo 5", "text": "Muere alguien.",
            "spoiler_achievement": self.chapter.pk,
        })
        thread = Post.objects.get()
        self.assertEqual(thread.spoiler_achievement, self.chapter)
        self.client.force_login(self.luis)
        response = self.client.get(thread.get_absolute_url())
        self.assertContains(response, "Destripa hasta «Capítulo 5», y aún no tienes ese logro")
        self.unlock(self.luis, self.chapter)
        response = self.client.get(thread.get_absolute_url())
        self.assertNotContains(response, "y aún no tienes ese logro")
        self.assertContains(response, "Destripa hasta «Capítulo 5»: lo ve plegado quien aún no tiene ese logro.")
        # Quien no tiene un logro no puede marcarlo.
        self.client.force_login(self.eva)
        response = self.client.post(new, {"kind": "thread", "title": "Trampa", "spoiler_achievement": self.chapter.pk})
        self.assertContains(response, "Elige uno de los logros que tienes de este juego.")

    def test_the_asker_chooses_the_answer_that_helped(self):
        question = self.thread(self.ana, "¿Cómo se abre la puerta del fondo?", kind=Post.Kind.QUESTION)
        self.reply(self.luis, question, "Con la llave del jefe.")
        self.reply(self.eva, question, "Con tres llaves de Ctonia.")
        luis_answer, eva_answer = PostComment.objects.order_by("pk")
        choose = reverse("social:choose_answer", args=[eva_answer.pk])
        self.client.force_login(self.luis)
        self.assertEqual(self.client.post(choose).status_code, 403)
        self.client.force_login(self.ana)
        self.assertRedirects(self.client.post(choose), eva_answer.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual(Post.objects.get(pk=question.pk).answer, eva_answer)
        notice = Notification.objects.get(user=self.eva, kind=Notification.Kind.ANSWER_CHOSEN)
        self.assertEqual(notice.text, "A ana le ha servido tu respuesta en «¿Cómo se abre la puerta del fondo?».")
        response = self.client.get(question.get_absolute_url())
        self.assertEqual([reply.text for reply in response.context["replies"]], [
            "Con tres llaves de Ctonia.", "Con la llave del jefe.",
        ])
        self.assertContains(response, "Le ha servido a ana")
        self.assertContains(response, f'<span class="thread-flag is-solved" id="question-state-{question.pk}">')
        self.assertContains(self.client.get(reverse("social:community", args=["hades"])), "Resuelta")
        # Pulsarlo otra vez la desmarca, y volver a elegirla no repite el aviso. Con HTMX, la cabecera de la pregunta
        # cambia a la vez que las respuestas, sin recargar.
        oob = f'id="question-state-{question.pk}" hx-swap-oob="true"'
        response = self.client.post(choose, HTTP_HX_REQUEST="true")
        self.assertIsNone(Post.objects.get(pk=question.pk).answer)
        self.assertContains(response, f'<span class="thread-flag" {oob}>Sin resolver</span>')
        response = self.client.post(choose, HTTP_HX_REQUEST="true")
        self.assertContains(response, f'<span class="thread-flag is-solved" {oob}>')
        self.assertEqual(Notification.objects.filter(kind=Notification.Kind.ANSWER_CHOSEN).count(), 1)
        # Si se borra, la pregunta vuelve a estar sin resolver, también en la cabecera.
        self.client.force_login(self.eva)
        response = self.client.post(reverse("social:reply_delete", args=[eva_answer.pk]), HTTP_HX_REQUEST="true")
        self.assertIsNone(Post.objects.get(pk=question.pk).answer)
        self.assertContains(response, f'<span class="thread-flag" {oob}>Sin resolver</span>')
        # Solo borran quien la escribió y quien preguntó.
        self.assertEqual(self.client.post(reverse("social:reply_delete", args=[luis_answer.pk])).status_code, 403)

    def test_how_do_you_get_an_achievement(self):
        ExternalTitle.objects.filter(pk=self.title.pk).update(achievements_read_at=timezone.now())
        self.play(self.luis, 12)
        imported = ImportedTitle.objects.create(
            user=self.luis, title=self.title, minutes=720, achievements_unlocked=1, achievements_total=2,
            achievements_at=timezone.now(),
        )
        UnlockedAchievement.objects.create(imported=imported, achievement=self.chapter, unlocked_at=timezone.now())
        self.client.force_login(self.luis)
        panel = self.client.get(reverse("game_achievements", args=[self.hades.pk]), {"plataforma": "steam"})
        ask = reverse("social:achievement_question", args=["hades", self.ending.pk])
        self.assertContains(panel, ask)  # el que le falta
        self.assertNotContains(panel, reverse("social:achievement_question", args=["hades", self.chapter.pk]))
        # Sin pregunta aún, lleva a hacerla, ya con su logro y un título que no destapa el oculto.
        response = self.client.get(ask)
        self.assertRedirects(response, f"/juegos/hades/comunidad/nuevo/?tipo=pregunta&logro={self.ending.pk}", fetch_redirect_response=False)
        form = self.client.get(response["Location"])
        self.assertContains(form, "¿Cómo se consigue este logro oculto?")
        self.assertContains(form, "Preguntas por el logro")
        self.client.post(reverse("social:thread_new", args=["hades"]), {
            "kind": "question", "title": "¿Cómo se consigue este logro oculto?", "achievement": self.ending.pk,
        })
        question = Post.objects.get()
        self.assertEqual((question.kind, question.achievement), ("question", self.ending))
        self.assertRedirects(self.client.get(ask), question.get_absolute_url(), fetch_redirect_response=False)
        # Las respuestas de quien lo tiene lo dicen.
        self.unlock(self.ana, self.ending)
        self.reply(self.ana, question, "Hay que ganar sin morir.")
        self.client.force_login(self.luis)
        response = self.client.get(question.get_absolute_url())
        self.assertContains(response, "Lo tiene</span>")
        self.assertContains(response, "Aún no lo tienes")
        # Un logro de otro juego no vale.
        Game.objects.create(name="Celeste", slug="celeste")
        self.assertEqual(self.client.get(reverse("social:achievement_question", args=["celeste", self.ending.pk])).status_code, 404)

    def test_pinned_go_first_and_the_rest_in_batches(self):
        start = timezone.now() - timedelta(days=30)
        threads = [self.thread(self.ana, f"Hilo {n:02d}") for n in range(community.PAGE + 2)]
        for days, thread in enumerate(threads):
            Post.objects.filter(pk=thread.pk).update(last_activity_at=start + timedelta(days=days))
        Post.objects.filter(pk=threads[0].pk).update(pinned=True)
        url = reverse("social:community", args=["hades"])
        response = self.client.get(url)
        self.assertEqual([post.title for post in response.context["pinned"]], ["Hilo 00"])
        shown = [post.title for post in response.context["posts"]]
        self.assertEqual(shown, [f"Hilo {n:02d}" for n in range(community.PAGE + 1, 1, -1)])
        self.assertContains(response, "Fijado")
        more = self.client.get(response.context["more_url"], HTTP_HX_REQUEST="true")
        self.assertEqual([post.title for post in more.context["posts"]], ["Hilo 01"])
        self.assertNotContains(more, "Hilo 00")

    def test_deleting_a_thread_goes_back_to_its_community(self):
        thread = self.thread(self.ana)
        self.client.force_login(self.ana)
        response = self.client.post(reverse("social:post_delete", args=[thread.pk]))
        self.assertRedirects(response, reverse("social:community", args=["hades"]), fetch_redirect_response=False)
        self.assertFalse(Post.objects.exists())
