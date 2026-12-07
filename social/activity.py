"""La actividad de cada jugador: lo que hace con los juegos de su biblioteca, lo que importa, lo que publica, sus listas,
sus retos y los logros que merecen salir (todos los de un juego, el platino o alguno rarísimo).

Se apunta desde lo que hace el jugador (cambiar el estado de un juego, valorarlo, publicar una reseña, quitarlo
de la biblioteca, crear una lista o añadirle juegos) y desde las importaciones de Steam, PlayStation y Xbox, nunca
con señales: la sincronización de cada noche también guarda juegos y les cambia el estado, y eso no lo ha hecho el
jugador.

Lo que hace con un mismo juego en poco rato se junta en una sola actividad («Terminó Hades ★★★★½» con su
reseña debajo), y cada importación es una sola aunque traiga cientos de juegos. La lista de deseos no sale:
es privada, y no se enseña en ningún otro sitio.
"""

from collections import defaultdict
from datetime import timedelta

from django.utils import timezone

from accounts.models import Achievement
from library.models import LibraryEntry

from .models import Activity

# Lo que se hace con un mismo juego, o dos importaciones seguidas, se junta si es lo último que hizo y no hace más de esto.
MERGE_WINDOW = timedelta(hours=1)
# Portadas que se enseñan de una importación: las de los juegos más jugados.
IMPORT_COVERS = 4
# Logros rarísimos: los que tiene menos de este porcentaje de los jugadores (como en accounts.models.RARITY_TIERS).
RARE_PERCENT = 5
# Solo salen los logros conseguidos en estos días: la primera lectura de una cuenta trae años de logros.
RECENT_UNLOCK_DAYS = 7
# Logros rarísimos que se nombran en cada actividad.
RARE_SHOWN = 3


def _recent(user):
    """Lo último que ha hecho user, si fue hace menos de MERGE_WINDOW (para juntar con ello lo siguiente); si no, None.

    Pantallas: Inicio (feed: junta lo que haces seguido en una sola actividad), Perfil (pestaña Actividad).
    """
    latest = Activity.objects.filter(user=user).order_by("-updated_at", "-id").first()
    if latest and latest.updated_at >= timezone.now() - MERGE_WINDOW:
        return latest
    return None


def _game_activity(user, game, merge_only=False, **changes):
    """Junta changes (status, rating o review) con lo último que hizo user si fue con game hace poco; si no, crea otra.

    Con merge_only no crea ninguna: sirve para deshacer algo recién hecho (quitar la nota que acaba de poner).
    Si se queda vacía, se borra. Devuelve la actividad, o None si no hay ninguna.

    Pantallas: Inicio (feed: lo que haces con un juego), Perfil (pestaña Actividad).
    """
    now = timezone.now()
    activity = _recent(user)
    if activity is None or activity.kind != Activity.Kind.GAME or activity.game_id != game.pk:
        if merge_only:
            return None
        activity = Activity(user=user, kind=Activity.Kind.GAME, game=game, created_at=now)
    for field, value in changes.items():
        setattr(activity, field, value)
    activity.updated_at = now
    if activity.is_empty:
        if activity.pk:
            activity.delete()
        return None
    activity.save()
    return activity


def status_changed(user, game, status):
    """Apunta que user ha pasado game a status (o que lo ha añadido a su biblioteca con ese estado).

    Pantallas: Ficha del juego (al cambiar el estado), Inicio (feed), Perfil (pestaña Actividad).
    """
    return _game_activity(user, game, status=status)


def rated(user, game, rating):
    """Apunta la nota que user le ha puesto a game. Si la ha quitado (None), solo se deshace la que acababa de poner.

    Pantallas: Ficha del juego (al poner o quitar la nota), Inicio (feed), Perfil (pestaña Actividad).
    """
    if rating:
        return _game_activity(user, game, rating=rating)
    return _game_activity(user, game, merge_only=True, rating=None)


def review_published(review):
    """Apunta que su autor ha publicado review, con su nota si la lleva.

    Solo la primera vez: si la volvió a dejar en borrador y la publica otra vez, ya tenía su actividad.

    Pantallas: Escribir reseña (al publicar), Inicio (feed), Perfil (pestaña Actividad).
    """
    if Activity.objects.filter(review=review).exists():
        return None
    changes = {"review": review}
    if review.rating:
        changes["rating"] = review.rating
    return _game_activity(review.user, review.game, **changes)


def game_removed(user, game):
    """user ha quitado game de su biblioteca: se olvida lo que hizo con él, salvo sus reseñas, que siguen publicadas.

    Pantallas: Ficha del juego (al quitar un juego de la biblioteca), Inicio (feed), Perfil (pestaña Actividad).
    """
    activities = Activity.objects.filter(user=user, kind=Activity.Kind.GAME, game=game)
    activities.filter(review__isnull=True).delete()
    activities.update(status="", rating=None)


def post_published(post):
    """Apunta la publicación post en la actividad de su autor. Cada una va sola: no se junta con nada.

    Pantallas: Inicio (caja para publicar y feed), Publicar, Perfil (pestaña Actividad).
    """
    return Activity.objects.create(
        user=post.user, kind=Activity.Kind.POST, post=post, game=post.game,
        created_at=post.created_at, updated_at=post.created_at,
    )


def games_imported(user, platform, entries):
    """Apunta como una sola actividad los juegos que acaban de entrar en la biblioteca de user con una importación.

    platform es la clave de la plataforma o la tienda (las de library.models.HOURS_SOURCES: "steam", "psn", "epic",
    "otras"…) y entries, las entradas nuevas de la biblioteca; se guardan cuántas son, cuántas de cada plataforma
    (platforms) y los ids de los IMPORT_COVERS juegos más jugados. Una importación justo después se suma a la
    anterior, sea de la plataforma que sea: al volver a sincronizar, al vincular otra cuenta o con las tiendas de un
    archivo o de Playnite, que llegan una tras otra. Así sale una sola tarjeta («importó 12 juegos de Epic Games, GOG
    y 3 más») y no una por tienda.

    Pantallas: Editar perfil (Cuentas vinculadas: al importar), Perfil (modal «Vincular cuentas» de su dueño; pestaña
    Actividad), Importar desde un archivo, Inicio (feed).
    """
    if not entries:
        return None
    top = [
        entry.game_id for entry in sorted(entries, key=lambda entry: -(entry.minutes_on(platform) or 0))[:IMPORT_COVERS]
    ]
    now = timezone.now()
    activity = _recent(user)
    if activity and activity.kind == Activity.Kind.IMPORT:
        previous = activity.data
        # Las de antes de juntar plataformas solo tienen «platform».
        platforms = previous.get("platforms") or {previous.get("platform", platform): previous.get("count", 0)}
        platforms[platform] = platforms.get(platform, 0) + len(entries)
        activity.data = {
            "platform": previous.get("platform", platform),
            "platforms": platforms,
            "count": previous.get("count", 0) + len(entries),
            "games": (previous.get("games", []) + top)[:IMPORT_COVERS],
        }
    else:
        activity = Activity(
            user=user, kind=Activity.Kind.IMPORT, created_at=now,
            data={"platform": platform, "platforms": {platform: len(entries)}, "count": len(entries), "games": top},
        )
    activity.updated_at = now
    activity.save()
    return activity


def _list_activity(game_list, user):
    """Lo último que ha hecho user si fue con game_list hace poco (MERGE_WINDOW); si no, None.

    Pantallas: Inicio (feed: lo que haces con una lista), Perfil (pestaña Actividad).
    """
    activity = _recent(user)
    if activity and activity.kind == Activity.Kind.LIST and activity.game_list_id == game_list.pk:
        return activity
    return None


def list_created(game_list):
    """Apunta que su dueño ha creado game_list. Los juegos que le añada enseguida se juntan con esto (list_games_added).

    Si la lista es privada (o lo es después), la actividad solo la ve su dueño; mientras no tenga juegos no se enseña.

    Pantallas: Nueva lista, Nueva tier list (al crearla), Inicio (feed), Perfil (pestaña Actividad).
    """
    now = timezone.now()
    return Activity.objects.create(
        user=game_list.user, kind=Activity.Kind.LIST, game_list=game_list, data={"created": True},
        created_at=now, updated_at=now,
    )


def list_games_added(game_list, user, count=1):
    """Apunta que user (su dueño o quien colabora en ella) ha añadido count juegos a game_list: se suman a lo último que
    hizo si fue con esta lista hace poco (crearla o añadirle otros); si no, es una actividad nueva («añadió 3 juegos a
    la lista…»).

    Pantallas: Editar lista (los juegos: al añadir juegos), Ficha del juego (desplegable «Añadir a una lista»),
    Página de la lista (tablero de las tier lists), Inicio (feed), Perfil (pestaña Actividad).
    """
    now = timezone.now()
    activity = _list_activity(game_list, user) or Activity(
        user=user, kind=Activity.Kind.LIST, game_list=game_list, data={}, created_at=now,
    )
    activity.data = {**activity.data, "added": activity.data.get("added", 0) + count}
    activity.updated_at = now
    activity.save()
    return activity


def list_game_removed(game_list, user):
    """user ha quitado un juego de game_list: si él le había añadido juegos hace poco, se descuenta de esa actividad (y
    si solo era eso, se borra), como quitar una nota recién puesta. Lo de antes no se toca.

    Pantallas: Editar lista (los juegos: al quitar un juego), Ficha del juego (desplegable «Añadir a una lista»),
    Página de la lista (tablero de las tier lists), Inicio (feed), Perfil (pestaña Actividad).
    """
    activity = _list_activity(game_list, user)
    if activity is None or not activity.list_added:
        return
    added = activity.list_added - 1
    if added or activity.list_created:
        activity.data = {**activity.data, "added": added}
        activity.save(update_fields=["data"])
    else:
        activity.delete()


def _challenge_activity(user, challenge, flags):
    """Junta flags (en data) con lo último que hizo user si fue con challenge hace poco (MERGE_WINDOW); si no, crea otra
    actividad del reto. La devuelve.

    Pantallas: Inicio (feed: lo que haces con un reto), Perfil (pestaña Actividad).
    """
    now = timezone.now()
    activity = _recent(user)
    if activity is None or activity.kind != Activity.Kind.CHALLENGE or activity.challenge_id != challenge.pk:
        activity = Activity(user=user, kind=Activity.Kind.CHALLENGE, challenge=challenge, data={}, created_at=now)
    activity.data = {**activity.data, **flags}
    activity.updated_at = now
    activity.save()
    return activity


def challenge_joined(user, challenge, created=False):
    """Apunta que user se ha unido a challenge o, con created, que lo ha creado (quien crea un reto queda dentro).

    Si el reto es privado, solo la ve quien lo creó (social.views._batch).

    Pantallas: Página del reto (botón para unirse), Nuevo reto (al crearlo), Inicio (feed), Perfil (pestaña Actividad).
    """
    return _challenge_activity(user, challenge, {"created": True} if created else {})


def challenge_won(user, challenge):
    """Apunta que user ha conseguido challenge; si se unió a él o lo creó hace poco, va en la misma actividad.

    Pantallas: Inicio (feed: «consiguió el reto»), Perfil (pestaña Actividad).
    """
    return _challenge_activity(user, challenge, {"won": True})


def library_tidied(user, game, status):
    """Apunta en una sola actividad lo que user va terminando o dejando al repasar su biblioteca (status es el estado al
    que ha pasado game: «Completado» o «Abandonado»): cuántos de cada y las portadas de los primeros terminados. Se
    junta con lo último que hizo si fue otro repaso hace poco (MERGE_WINDOW), para no llenar el feed con un juego tras
    otro.

    Pantallas: Repasar la biblioteca (al contestar), Inicio (feed: «ordenó su biblioteca»), Perfil (pestaña Actividad).
    """
    now = timezone.now()
    activity = _recent(user)
    if activity is None or activity.kind != Activity.Kind.TIDY:
        activity = Activity(user=user, kind=Activity.Kind.TIDY, data={}, created_at=now)
    key = "completed" if status == LibraryEntry.Status.COMPLETED else "dropped"
    data = {**activity.data, key: activity.data.get(key, 0) + 1}
    if key == "completed":
        data["games"] = (activity.data.get("games", []) + [game.pk])[:IMPORT_COVERS]
    activity.data = data
    activity.updated_at = now
    activity.save()
    return activity


def achievements_read(user, rows, new, before):
    """Apunta en la actividad de user lo que merece salir de unos logros recién leídos de Steam o PlayStation: rows son
    los títulos importados que se acaban de leer (ya con sus contadores nuevos), new los logros recién conseguidos (lo
    que devuelve accounts.achievements.save_unlocked) y before, {id del título importado: (conseguidos, totales,
    platino) de antes de leerlos}.

    Solo cuentan los conseguidos en los últimos RECENT_UNLOCK_DAYS días, y de ellos solo sale algo si con ellos los
    tiene ya todos o el platino (y antes no) o si alguno es rarísimo (menos del RARE_PERCENT % de los jugadores): lo
    normal no llena el feed. Una actividad por juego y lectura, a la hora del último logro. Devuelve las creadas.

    Pantallas: Editar perfil (Cuentas vinculadas: al sincronizar), Inicio (feed: logros), Perfil (pestaña Actividad).
    """
    since = timezone.now() - timedelta(days=RECENT_UNLOCK_DAYS)
    recent = defaultdict(list)
    for unlock in new:
        if unlock.unlocked_at and unlock.unlocked_at >= since:
            recent[unlock.imported_id].append(unlock)
    if not recent:
        return []
    found = Achievement.objects.in_bulk({unlock.achievement_id for unlocks in recent.values() for unlock in unlocks})
    created = []
    for row in rows:
        unlocks, game = recent.get(row.pk), row.title.game
        if not unlocks or game is None:
            continue
        old_unlocked, old_total, old_platinum = before.get(row.pk, (None, None, False))
        was_complete = bool(old_total) and (old_unlocked or 0) >= old_total
        complete = bool(row.achievements_total) and row.achievements_unlocked >= row.achievements_total and not was_complete
        platinum = bool(row.platinum and not old_platinum)
        rare = sorted(
            (found[unlock.achievement_id] for unlock in unlocks
             if found[unlock.achievement_id].percent is not None and found[unlock.achievement_id].percent < RARE_PERCENT),
            key=lambda achievement: achievement.percent,
        )
        if not (complete or platinum or rare):
            continue
        when = max(unlock.unlocked_at for unlock in unlocks)
        created.append(Activity.objects.create(
            user=user, kind=Activity.Kind.TROPHY, game=game, created_at=when, updated_at=when,
            data={
                "platform": row.title.platform, "complete": complete, "platinum": platinum, "count": len(unlocks),
                "rare": [
                    {"name": achievement.name, "percent": achievement.percent, "hidden": achievement.hidden}
                    for achievement in rare[:RARE_SHOWN]
                ],
                "rare_count": len(rare),
            },
        ))
    return created


def challenge_left(user, challenge):
    """user ha dejado challenge: se olvida lo que hizo con él (unirse, crearlo o conseguirlo).

    Pantallas: Página del reto (botón para dejarlo), Inicio (feed), Perfil (pestaña Actividad).
    """
    Activity.objects.filter(user=user, kind=Activity.Kind.CHALLENGE, challenge=challenge).delete()
