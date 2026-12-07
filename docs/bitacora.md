# Bitácora de trabajo

Aquí apunto qué estoy haciendo en NextPlay mientras trabajo por mi cuenta. Lo último va arriba.

Cada entrada dice:
- qué cambia para ti;
- qué he tocado;
- cómo lo he comprobado;
- en qué rama y commit está;
- qué falta, sobre todo lo que depende de ti.

El detalle de cada función está en `NextPlay-funciones.pdf`, y el de cada propuesta, en `NextPlay-propuestas.pdf`.

## Estado de las ramas

Todo está en `main` menos las dos ramas de Riot Games, locales y sin subir, que hizo otra sesión (las entradas segunda y tercera de abajo): `riot-por-playnite`, encima de `main`, trae Riot Games como tienda de Playnite, con dos migraciones, y `riot-cuenta-lol`, encima de ella, League of Legends con tu cuenta de Riot, con otra. `fallos-de-la-revision`, con los ocho fallos pequeños de la revisión y las repeticiones de Tier lists arreglados, y `revision-pendientes`, la rama de debajo, con la revisión de NextPlay entero como usuario, lo revisado de las diez ramas pendientes y el arreglo de «Me ha servido», entraron el 07/12 con el PR #50, sin que las hubieras probado: me dijiste «sí, fusiónalo». Las cinco ramas del 14 al 17/11 (`publicaciones`, `primer-uso`, `avisos-que-llegan`, `comunidad-del-juego` y `configurar-nextplay`) entraron el 21/11 con los PR #45 a #49, sin probar: me pediste «fusiónalo todo, ya lo probaré». Qué falta probar de esas cinco, y en qué servidor, está en su entrada, «Las cinco ramas del 14 al 17/11, en main y pendientes de revisión». Las cinco ramas del 12 y el 13/11 (`playnite-y-csv`, `formularios-que-avisan`, `cabecera-automatica`, `playnite-sync` y `gog-y-epic`) entraron el 13/11 con los PR #40 a #44, también sin probar: su resumen es la entrada «Las cinco ramas, en main y pendientes de revisión» del 13/11. Las siete ramas de `sesiones-segunda-cuenta` a `que-jugar-despues` entraron en `main` el 11/11 por la noche, sin PR, junto con un commit («Cambios de Claude para NextPlay», `5e4bd89`) que traía a medias la importación desde un archivo. A tu base de datos de verdad le faltaban sus seis migraciones: se las apliqué el 12/11, con una copia de seguridad antes. Las de las ramas anteriores ya estaban (comprobado el 08/11 y el 09/11). Si un servidor de `main` da error de columnas que no existen, es que a esa base de datos le faltan migraciones: `manage.py migrate`.

| Rama | Qué lleva | Estado |
|---|---|---|
| `fallos-de-la-revision` | Los ocho fallos pequeños de la revisión como usuario, un commit por fallo: cambiar la contraseña con páginas propias y la sección Cuenta de Editar perfil, el registro y las contraseñas de tú, la frase de la reseña sin horas, por qué un deseo no tiene precio, cada reto una sola vez, una importación en una sola tarjeta, «reseñó» con el estado de etiqueta, y el título de Inicio y la etiqueta del emoji. Además, cada tier list una sola vez en Tier lists | Fusionada con `main` el 07/12: [PR #50](https://github.com/mjovenburgui/NextPlay/pull/50), con `revision-pendientes`. **Pendiente de revisión.** Sin migraciones. |
| `riot-cuenta-lol` | League of Legends con tu cuenta de Riot (fase 1): la tarjeta Riot Games en Cuentas vinculadas, con tu Riot ID y tu servidor; tu rango, tus partidas y las horas exactas de cada una, en la biblioteca y en el Diario; cada noche, las nuevas y poco a poco las de antes; la página «Partidas de League of Legends» y su sección en el perfil. Hecha en otra sesión | **Local, sin subir**, encima de `riot-por-playnite`, en un commit (`eb36d29`), en el mismo worktree. Trae la migración `accounts.0038`. Sin probar con la API de Riot de verdad: hace falta tu clave en `RIOT_API_KEY`. |
| `riot-por-playnite` | Riot Games como tienda propia de lo que llega de Playnite (el archivo y NextPlay Sync): sus horas, su Diario, su logo y su píldora, y la explicación del complemento RiotGamesLibrary. Hecha en otra sesión | **Local, sin subir**, encima de `main` (`5f0b599`), en un commit (`d3b7855`), con `riot-cuenta-lol` encima, en el worktree `optimistic-boyd-8794ef`. Trae las migraciones `accounts.0037` y `library.0019`, que solo cambian opciones. |
| `revision-pendientes` | Lo revisado de las diez ramas pendientes (PR #40 a #49), el arreglo de «Me ha servido» (la cabecera de la pregunta cambia sin recargar), el guion de Publicaciones al día, la propuesta de Riot Games y la revisión de NextPlay entero como usuario, con 7 propuestas nuevas | Fusionada con `main` el 07/12: [PR #50](https://github.com/mjovenburgui/NextPlay/pull/50), con `fallos-de-la-revision`, que va encima. **Pendiente de revisión.** Sin migraciones. |
| `configurar-nextplay` | El primer uso pasa a ser Configurar NextPlay: una pantalla en cuatro pasos (dónde juegas, tus juegos, dónde compras y tu perfil, con los avisos en el móvil) en vez de la tarjeta de Inicio, y un final que propone gente que juega a lo mismo | Fusionada con `main` el 21/11: [PR #49](https://github.com/mjovenburgui/NextPlay/pull/49). **Pendiente de revisión.** Trae la migración `accounts.0036`. |
| `comunidad-del-juego` | La Comunidad de cada juego: hilos y preguntas con respuestas, las horas de quien escribe, lo que destripa plegado según lo que llevas jugado y «¿Cómo se consigue?» desde tus logros | Fusionada con `main` el 21/11: [PR #48](https://github.com/mjovenburgui/NextPlay/pull/48). **Pendiente de revisión.** Trae las migraciones `social.0012` y `accounts.0035`. |
| `avisos-que-llegan` | NextPlay instalable y avisos que llegan: como notificación en el móvil o el ordenador y, los de los retos, por correo | Fusionada con `main` el 21/11: [PR #47](https://github.com/mjovenburgui/NextPlay/pull/47). **Pendiente de revisión**, sobre todo el push en tu Chrome. Trae la migración `accounts.0034`; las claves VAPID ya están en el `.env` de `main`. |
| `primer-uso` | Primer uso: al registrarte, Inicio empieza por «Trae tus juegos» con «¿Dónde juegas?», y «Vincular cuentas» enseña solo la forma recomendada de cada plataforma | Fusionada con `main` el 21/11: [PR #46](https://github.com/mjovenburgui/NextPlay/pull/46). **Pendiente de revisión.** Trae la migración `accounts.0033`. |
| `publicaciones` | El repaso de las propuestas (11 nuevas) y Publicaciones: spoiler por imagen, pestaña del perfil, sección en la ficha y Guardados | Fusionada con `main` el 21/11: [PR #45](https://github.com/mjovenburgui/NextPlay/pull/45). **Pendiente de revisión.** Trae la migración `social.0011`. |
| `gog-y-epic` | Importar GOG (desde el perfil público, cada noche) y Epic Games (pegando un código cada vez) sin instalar nada | Fusionada con `main` el 13/11: [PR #44](https://github.com/mjovenburgui/NextPlay/pull/44). **Pendiente de revisión**, sobre todo Epic con tu cuenta. Trae la migración `accounts.0032`. |
| `playnite-sync` | La extensión de Playnite NextPlay Sync: tus juegos y horas de Epic, GOG, EA… se actualizan solos cada día y con cada partida | Fusionada con `main` el 13/11: [PR #43](https://github.com/mjovenburgui/NextPlay/pull/43). **Pendiente de revisión**, sobre todo dentro de Playnite. Trae la migración `accounts.0031`. |
| `cabecera-automatica` | Cabecera «Lo que estoy jugando», que sigue sola al juego al que juegas, y el color del perfil sacado de la cabecera | Fusionada con `main` el 13/11: [PR #42](https://github.com/mjovenburgui/NextPlay/pull/42), con las columnas que hay que marcar en Library Exporter. **Pendiente de revisión.** Trae las migraciones `accounts.0030` y `library.0018`. |
| `formularios-que-avisan` | Los formularios que recargan la página avisan mientras trabajan: el botón gira, dice qué hace («Importando tus juegos…») y no se puede pulsar dos veces | Fusionada con `main` el 13/11: [PR #41](https://github.com/mjovenburgui/NextPlay/pull/41). **Pendiente de revisión.** Sin migraciones. |
| `playnite-y-csv` | Importar desde un archivo: tus juegos y horas de Epic, GOG, EA, Ubisoft, Battle.net y Amazon con Playnite, y el CSV de otros trackers | Fusionada con `main` el 13/11: [PR #40](https://github.com/mjovenburgui/NextPlay/pull/40). **Pendiente de revisión.** Trae `accounts.0029` y `library.0017`, que solo cambian las opciones de plataforma y no tocan las tablas. |
| `que-jugar-despues` | Qué jugar después: de tu pendiente y del catálogo, según cómo juegas, con su porqué | En `main` desde el 11/11, sin PR. Su migración `accounts.0028` está aplicada en tu base de datos. |
| `estadisticas-y-resumen` | Pestaña Estadísticas del perfil y Resumen del año con su imagen para compartir | En `main` desde el 11/11, sin PR. Sin migraciones. |
| `horas-por-plataforma` | Horas totales y última partida en la base de datos, y cualquier plataforma nueva sin migraciones | En `main` desde el 11/11, sin PR. Su migración `library.0016`, que rellena los totales, está aplicada. |
| `logros-fase-2` | Logros: trofeos de PlayStation uno a uno, logros en el feed y «Jugados en» el año pasado | En `main` desde el 11/11, sin PR. Su migración `social.0010` está aplicada. |
| `gente-que-sigues` | La gente que sigues en la ficha y en los perfiles: su recuadro y sus reseñas delante, «En común», «A quién seguir» y un aviso nuevo | En `main` desde el 11/11, sin PR. Su migración `accounts.0027` está aplicada. |
| `diario-de-partidas` | Diario de partidas: pestaña Diario del perfil con el calendario de cada año, línea en la ficha y juegos en «Jugando» sin jugar en el repaso | En `main` desde el 11/11, sin PR. Sus migraciones `library.0015` y `accounts.0026` están aplicadas. |
| `sesiones-segunda-cuenta` | Las cuentas de Steam recién vinculadas ya no cuentan como sesiones de juego | En `main` desde el 11/11, sin PR. Sin migraciones. |
| `ficha-ligera-y-dlc` | Ficha del juego más ligera: tres columnas, lo secundario plegado y cada DLC con su ficha y su precio | Fusionada con `main`: [PR #39](https://github.com/mjovenburgui/NextPlay/pull/39). Sin migraciones; los DLC llegan a tu base de datos con `import_addons`. |
| `pasada-a-igdb` | Una pasada a IGDB: ficha técnica, duración, ediciones agrupadas, sin DLC en las búsquedas y catálogo con filtros | Fusionada con `main`: [PR #38](https://github.com/mjovenburgui/NextPlay/pull/38). Trae la migración `games.0010`. |
| `avisos-en-un-solo-sitio` | Avisos en un solo sitio, con preferencias por tipo | Fusionada con `main`: [PR #34](https://github.com/mjovenburgui/NextPlay/pull/34). |
| `retos-fase-2` | Retos: insignias, sección en el perfil, feed, avisos y cierre cada noche | Fusionada con `main`: [PR #35](https://github.com/mjovenburgui/NextPlay/pull/35). |
| `repaso-de-la-biblioteca` | Repaso de la biblioteca y valor del pendiente | Fusionada con `main`: [PR #36](https://github.com/mjovenburgui/NextPlay/pull/36). |
| `remates-rapidos` | Siete remates rápidos, un commit por cada uno, y los PDF al día | Fusionada con `main`: [PR #37](https://github.com/mjovenburgui/NextPlay/pull/37). |

**Migraciones de las cinco ramas del 14 al 17/11** (aplicadas en tu base de datos el 21/11, justo después de fusionar, con una copia de seguridad antes):
- `social.0011` y `social.0012`;
- `accounts.0033` a `accounts.0036`.

**Migraciones de las cinco ramas del 12 y el 13/11** (aplicadas en tu base de datos el 13/11, justo después de fusionar, con una copia de seguridad antes):
- `accounts.0029` a `accounts.0032`;
- `library.0017` y `library.0018`.

**Migraciones de las cuatro ramas del 08/11** (aplicadas en tu base de datos ese día):
- `accounts.0022` a `accounts.0025`;
- `challenges.0002`;
- `social.0008` y `social.0009`;
- `library.0014`.

---

## 07/12/2026 · Los ocho fallos pequeños de la revisión, arreglados (fusionado con main, pendiente de revisión)

**Rama:** `fallos-de-la-revision`, encima de `revision-pendientes`, en 14 commits: uno por fallo con su test, dos remates (el menú de Editar perfil y un test más de importar un archivo), el de la documentación, el de Tier lists, el que apunta el PR y el que lo da por fusionado. Fusionada con `main` el 07/12/2026, con `revision-pendientes`, en el PR #50 (https://github.com/mjovenburgui/NextPlay/pull/50), sin que la hubieras probado: me dijiste «sí, fusiónalo». Sin migraciones.

**Por qué:** me dijiste «sí, arréglalos» a los ocho fallos pequeños de la revisión como usuario (la entrada «NextPlay entero, revisado como usuario», más abajo), y después «sí, arréglalas» a las repeticiones de Tier lists.

**Qué cambia para ti:**
1. **Cambiar la contraseña** tiene sus páginas, de tú, y se llega desde una sección nueva al final de Editar perfil, **Cuenta**, con tu usuario y tu correo. Al cambiarla sigues dentro y se cierran tus demás sesiones (otro navegador, el móvil): eso ya lo hacía Django, y ahora lo comprueba un test.
2. **El registro y las contraseñas hablan de tú**, sin faltas: la ayuda del usuario y del correo, «Repite la contraseña», las reglas («Al menos 8 caracteres», «No puede ser solo números»…) y sus avisos. También el aviso de entrar con la contraseña mal y la página de elegir la nueva al recuperarla, que no estaban en la lista.
3. **Escribir una reseña sin horas importadas** dice «se guarda tu estado en la biblioteca (…), para que quien la lea sepa en qué punto la escribiste».
4. **Lista de deseos:** un juego sin precio dice por qué: «Aún no ha salido», «Sin fecha de salida», «Cancelado» o «Sin precio todavía». «No está en tus tiendas» sale solo si otra tienda lo vende.
5. **Retos:** cada reto sale una sola vez, en la primera sección que le toca, y «Recién creados» no sale si se queda vacía con retos arriba.
6. **Actividad:** las importaciones seguidas son una sola tarjeta: las tiendas de un archivo o de Playnite, o varias cuentas vinculadas una tras otra. Dice, por ejemplo, «importó 13 juegos de Epic Games, GOG y 3 más».
7. **Actividad con reseña:** «reseñó Grand Theft Auto V», con las estrellas y el estado como etiqueta de su color.
8. **Accesibilidad:** Inicio tiene un título `h1` oculto para los lectores de pantalla, y el emoji del estado tiene su etiqueta.
9. **Tier lists:** cada tier list sale una sola vez, como los retos. Las tuyas, también aquellas en las que colaboras, solo salen arriba. Una de alguien a quien sigues no vuelve a salir en «Las que más gente ha hecho» ni en «Abiertas a la comunidad», y esta última no sale si se queda vacía con abiertas arriba. No estaba en la lista: lo arreglé después.

**Qué he tocado:**
- `accounts/passwords.py` (nuevo: las reglas de Django con los textos de NextPlay), `config/settings.py`, `accounts/forms.py` (`LoginForm`, `PasswordForm`, `NewPasswordForm` y los textos de `SignupForm`) y `accounts/urls.py` (entrar, cambiar la contraseña y elegir la nueva al recuperarla, con esos formularios en las mismas direcciones de Django);
- las plantillas `registration/password_change_form.html` y `password_change_done.html` (nuevas) y Editar perfil (la sección Cuenta y el menú);
- `library/wishlist.py` (`no_price_reason`), `challenges/views.py`, `social/activity.py` y `social/models.py` (`import_sources` y `status_label`), con sus plantillas;
- `lists/views/tier_lists.py` y la plantilla de Tier lists;
- `docs/pantallas.json` (la pantalla nueva «Cambiar contraseña»), `docs/generar_pdf.py`, las propuestas «Fallos pequeños…» y «Tu cuenta…», que pasan a «en curso», y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, en los dos modos y ya con Tier lists: 698 sin claves y 698 con claves falsas, todos bien; 13 son nuevos. El de Tier lists falla con la vista de antes.
- En la copia de revisión (puerto 8004):
  - Editar perfil y Cambiar la contraseña, con `cliente_nuevo`;
  - Deseos, Retos e Inicio, con `tester_steam`;
  - el registro, sin sesión;
  - Tier lists, sin sesión y con `cliente_nuevo`.
- Los 8 deseos sin precio de `tester_steam` dicen:
  - «Aún no ha salido» dos: Resident Evil Veronica e Ill;
  - «Sin fecha de salida» tres: Atomic Heart II y dos DLC de Euro Truck Simulator 2;
  - «Sin precio todavía» los otros tres.
- En Tier lists, sin sesión, «Mis juegos, por niveles» sale solo en «Las que más gente ha hecho». Antes salía también en «Abiertas a la comunidad», que ya no sale.

**Qué falta:**
- **Que lo pruebes** con el guion de abajo. Ya está en `main`, con `revision-pendientes`, la rama de debajo: si algo falla, lo arreglo en una rama nueva.
- Las cinco tarjetas de importación de `tester_steam` que ya había se quedan como estaban: el arreglo vale para las importaciones nuevas.
- La copia de revisión (8004) ya sirve esta rama, así que los pasos 1, 2, 3, 6 y 7 del guion de «NextPlay entero, revisado como usuario», más abajo, salen ya arreglados.

**Cómo comprobarlo tú (guion):** en la copia de revisión, http://localhost:8004/.
1. **La contraseña.** Entra con `tester`, abre Editar perfil y baja del todo: la sección **Cuenta** dice con qué usuario entras y a qué correo te escribe NextPlay, y el menú de la izquierda marca «Cuenta». Pulsa «Cambiar la contraseña»: es una página de NextPlay, de tú. Si escribes mal la actual, dice «Esa no es tu contraseña actual. Vuelve a escribirla.».
2. **El registro.** Sin sesión (en una ventana privada), abre http://localhost:8004/cuenta/registro/: la ayuda del usuario y del correo, «Repite la contraseña» y las cuatro reglas, de tú. Con un espacio en el usuario dice «Solo puede llevar letras, números y los signos @ . + - _ (sin espacios).».
3. **Entrar.** En http://localhost:8004/cuenta/login/, con la contraseña mal: «El usuario o la contraseña no son correctos. Ojo con las mayúsculas, que cuentan.».
4. **La reseña.** Con `tester`, añade a tu biblioteca un juego que no tengas y pulsa «Escribir una reseña». Arriba pone «se guarda tu estado en la biblioteca (…), para que quien la lea sepa en qué punto la escribiste».
5. **Deseos.** Con `tester_steam`, abre http://localhost:8004/biblioteca/lista-de-deseos/:
   - Atomic Heart II dice «Sin fecha de salida»;
   - Resident Evil Veronica, «Aún no ha salido»;
   - Euro Truck Simulator 2: Iceland, «Sin precio todavía».
6. **Retos.** Con `tester_steam`, en http://localhost:8004/retos/, «Tres de rol antes de Navidad» sale solo en «De la gente que sigues».
7. **Tier lists.** Sin sesión (en la ventana privada), en http://localhost:8004/tier-lists/, «Mis juegos, por niveles» sale una sola vez, en «Las que más gente ha hecho». No hay sección «Abiertas a la comunidad»: no queda ninguna más que enseñar.
8. **La actividad.**
   - En http://localhost:8004/ sale «demo1 reseñó Grand Theft Auto V», con la etiqueta «Jugando».
   - Para ver una importación en una sola tarjeta, entra con una cuenta nueva e importa el CSV de ejemplo de Importar desde un archivo, que trae varias tiendas. En la pestaña Actividad de su perfil sale «Importó N juegos de…» una sola vez.
9. **Accesibilidad.** A la vista no cambia nada. Con un lector de pantalla, Inicio se anuncia con su título, y en Editar perfil el campo del emoji se llama «Emoji del estado».
10. Si el servidor no responde, levántalo con el comando de la entrada «Revisión de lo pendiente y arreglo de «Me ha servido»», más abajo.

---

## 07/12/2026 · League of Legends con tu cuenta de Riot, fase 1 (rama local, sin subir, hecha en otra sesión)

**Rama:** `riot-cuenta-lol`, encima de `riot-por-playnite` (la entrada de abajo), en un commit (`eb36d29`), en el worktree `.claude/worktrees/optimistic-boyd-8794ef`. Local: no está subida ni fusionada. La hizo la misma sesión, «Riot Games por Playnite (sin claves)». Trae la migración `accounts.0038`, con la cuenta de Riot y sus partidas.

**Por qué:** son los pasos 3 y 4 de la propuesta «Importar Riot Games: League of Legends, TFT y Valorant», solo con League of Legends, y una primera parte del «estilo op.gg» que le preguntaste a esa sesión.

**Qué cambia para ti:**
- **Tarjeta Riot Games** en Editar perfil › Cuentas vinculadas, y también en «Vincular cuentas» y en Configurar NextPlay, en el paso de PC. Escribes tu Riot ID («Nombre#EUW») y tu servidor, y trae tu nivel, tu icono, tu rango en solo/dúo y flexible, y tus partidas: campeón, modo, posición, resultado, K/D/A, súbditos, oro, visión y objetos.
- **Horas exactas** de League of Legends en tu biblioteca, lo que duran tus partidas, y cada día con partidas en tu Diario. Con la cuenta vinculada, lo que mande Playnite de League of Legends se salta, para no contarlo dos veces.
- **Al vincular** llegan las 20 últimas partidas, y **cada noche**, las nuevas y, poco a poco, las de antes, hasta tener todo el historial que guarda Riot.
- **Página «Partidas de League of Legends»** (`/u/<usuario>/lol/`): las 30 últimas, con filtro por modo, tus cifras, tu rango, tus campeones y tus posiciones.
- **Sección «League of Legends» en tu perfil:** rango, racha de las últimas partidas y los tres campeones más jugados.
- El aviso legal que pide Riot, en la tarjeta y en la página. Sin clave, la tarjeta dice que llegará pronto.

**Cómo está comprobado:**
- Esa sesión escribió 9 tests nuevos con la API de Riot simulada y pasó la suite entera en los dos modos: 696 tests, todos bien.
- Vio la página, la sección del perfil y la tarjeta en capturas, con datos simulados.
- **Sin probar con la API de Riot de verdad:** hace falta tu clave.

**Qué falta (depende de ti):**
- **La clave:** pídela en developer.riotgames.com con tu cuenta de Riot (la de desarrollo caduca cada 24 horas) y ponla en `.env` como `RIOT_API_KEY=…`. Cuando la tengas, díselo a la sesión de Riot, que levanta un servidor con la rama para que la pruebes con tu cuenta.
- **Fusionarla**, con `riot-por-playnite` debajo, y hacer `migrate` en tu base de datos de verdad, con una copia de seguridad antes. Al juntarla con `main`, que ya tiene el PR #50, chocan dos textos que describen pantallas (el de `accounts/urls.py` y el de Editar perfil en `docs/pantallas.json`), porque cada rama añade lo suyo, y el PDF de funciones, que se regenera.
- **Límites:**
  - no se comprueba que la cuenta sea tuya: el Riot ID es público, como el usuario de GOG;
  - las horas son las de las partidas que guarda Riot, unos dos años, así que si ya tenías League of Legends por Playnite pueden bajar;
  - TFT no está, y Valorant no se puede: Riot solo da sus partidas a aplicaciones que aprueba;
  - para abrir la web a más gente hará falta una clave de producción.

**Cómo comprobarlo tú (guion):** cuando tengas la clave, en el servidor que levante la sesión de Riot.
1. En Editar perfil › Cuentas vinculadas › Riot Games, escribe tu Riot ID y tu servidor y vincula la cuenta. Te lleva a «Partidas de League of Legends», con tus 20 últimas.
2. En esa página, prueba el filtro (Clasificatorias, Normales, ARAM…) y mira tu rango, tus campeones y tus posiciones.
3. En tu perfil, la sección «League of Legends»: rango, racha y tus tres campeones más jugados.
4. En tu biblioteca, League of Legends con las horas de tus partidas, y en tu Diario, los días que jugaste.

---

## 07/12/2026 · Riot Games, tienda propia en lo que llega de Playnite (rama local, sin subir, hecha en otra sesión)

**Rama:** `riot-por-playnite`, encima de `main` (`5f0b599`), en un commit (`d3b7855`), en el worktree `.claude/worktrees/optimistic-boyd-8794ef`. Local: no está subida ni fusionada, y lleva encima `riot-cuenta-lol` (la entrada de arriba). La hizo la sesión «Riot Games por Playnite (sin claves)», que empezaste desde la de la revisión.

**Por qué:** es el paso 1 de la propuesta «Importar Riot Games: League of Legends, TFT y Valorant», el que no necesita claves.

**Qué cambia para ti:**
- Los juegos de Riot que llegan de Playnite (con el archivo o con NextPlay Sync) ya no caen en «Otras tiendas». Entran como **Riot Games**, con sus horas, sus sesiones en el Diario, un logo propio (una «R» blanca sobre rojo) y su píldora.
- La vista previa de Importar desde un archivo los cuenta aparte: «Riot Games · N».
- La tarjeta de Playnite explica que hace falta el complemento RiotGamesLibrary y abrir los juegos desde Playnite, que solo cuenta el tiempo de lo que lanza él.

**Cómo está comprobado:**
- Esa sesión pasó la suite entera en los dos modos (687 tests) y vio el logo y la píldora en una captura.
- Yo he leído el cambio y he pasado en su rama los tests de Importar desde un archivo, de Playnite y del proyecto: 20, bien.
- **Sin probar** en un servidor ni dentro de Playnite. Se supone que el complemento pone «Riot Games» como fuente; vale cualquiera que diga «riot».

**Qué falta:**
- **Probarla y fusionarla.** Sus dos migraciones solo cambian opciones (`accounts.0037` y `library.0019`), pero al fusionar hay que hacer `migrate` en tu base de datos de verdad, con una copia de seguridad antes.
- **Ojo:** si sincronizas un juego de Riot con Playnite antes de fusionarla, entra en «Otras tiendas». Al volver a sincronizar con la rama, sale también en Riot Games, con las horas dos veces, porque las importaciones no borran lo que deja de llegar. Hoy tu base de datos no tiene nada en «Otras tiendas» ni ninguna cuenta de Playnite.
- Al juntarla con `main`, que ya tiene `fallos-de-la-revision`, solo choca el PDF de funciones, que se regenera.

**Cómo comprobarlo tú (guion):** hace falta un servidor con esta rama, y ahora no la sirve ninguno. Dímelo y la junto con la copia de revisión (8004), con su `migrate` en la copia.
1. En Importar desde un archivo, sube un CSV con una fila de League of Legends con «Riot Games» en la tienda y tiempo jugado. La vista previa dice «Riot Games · 1».
2. Importa y abre tu perfil: League of Legends lleva la «R» roja, y en Juegos importados, la píldora de Riot Games.
3. Con Playnite: instala el complemento RiotGamesLibrary, abre League of Legends desde Playnite y sincroniza con NextPlay Sync. Llega como Riot Games, con sus horas.

---

## 07/12/2026 · NextPlay entero, revisado como usuario (fusionado con main)

**Rama:** `revision-pendientes`, en su segundo commit. Fusionada con `main` el 07/12/2026 en el PR #50, con `fallos-de-la-revision`.

**Por qué:** me pediste «revisa el proyecto entero como usuario, sácale fallos, pegas, cosas que dan más pereza, mejoras de uso y de todo».

**Cómo lo he revisado**, en la copia de revisión (puerto 8004):
- **Un rastreo que pincha los enlaces como lo haría alguien**, con cuatro cuentas (sin sesión, `tester_steam`, `cliente_nuevo` y `demo1`): 320 páginas, todas bien, sin ningún enlace roto ni ningún error. Lo más lento en local es «Qué jugar después» de `tester_steam` (0,8 s), y lo más pesado, su perfil (371 KB).
- **A mano, en el navegador, en el ordenador y en el móvil:** llegar sin cuenta, registrarse y entrar, buscar un juego y añadirlo, valorarlo y escribir la reseña, el perfil y la biblioteca de alguien con 394 juegos, Editar perfil, crear una lista, Retos, Avisos, Deseos, el repaso de la biblioteca y Qué jugar después.
- **La accesibilidad básica de doce pantallas:** imágenes sin texto alternativo y botones o campos sin nombre.

**Lo que va bien:**
- Crear una lista: busca mientras escribes, añade con un clic y deja ordenar y comentar cada juego.
- Sin sesión, la ficha manda a entrar y te devuelve a ella; quien visita un perfil no ve los botones del dueño.
- Las carátulas se cargan al llegar a ellas, y la accesibilidad está casi entera.

**Fallos (ocho, pequeños):**
- Cambiar la contraseña sale con la página del admin de Django, de usted, y nada enlaza a ella.
- La reseña sin horas importadas dice «se guardan tu estado… así quien la lea sabe con cuánto la escribiste».
- En Deseos, «No está en tus tiendas» en juegos de Steam que aún no han salido (Atomic Heart II, DLC de Euro Truck Simulator 2).
- En Retos, el mismo reto en «De la gente que sigues» y en «Los más populares».
- Una importación de un archivo sale en la actividad como cinco tarjetas, una por tienda.
- Con reseña, la actividad dice «empezó a jugar a Grand Theft Auto V ★★★★★» y debajo va una reseña de 50 horas.
- El registro usa los textos de Django: de usted y con una falta («150 carácteres»).
- Inicio no tiene título `h1`, y el emoji del estado de Editar perfil no tiene etiqueta.

**Pegas y lo que más pereza da:**
- **Añadir juegos:** hay que buscar, abrir la ficha y bajar. El buscador no sugiere nada, las carátulas no tienen botón, y a quien juega en Switch se le dice «Apúntalos a mano en el catálogo», de uno en uno. «hades» también trae «Heroes VI - Shades of Darkness».
- **Lo que no se importa no se puede apuntar:** ni la plataforma, ni las horas, ni las fechas, ni una partida, salvo dentro de una reseña.
- **La ficha:** en el móvil, «Añadir a tu biblioteca» queda debajo de la primera pantalla, y «Escribir una reseña» está casi al final de la página.
- **Tu cuenta:** no se puede cambiar el correo, la contraseña solo en esa página del admin, y para entrar hace falta el nombre de usuario, no vale el correo.
- **El perfil con muchos juegos:** 22.844 px de alto, la biblioteca empieza a 3.276 px, «Mi biblioteca» lleva arriba del todo y no hay buscador ni filtro por plataforma.
- **El repaso:** de uno en uno (a `tester_steam` le quedan 269) y sin pedir la nota.
- **Las listas** no tienen página para descubrirlas, al contrario que las tier lists y los retos.

**Dónde queda apuntado:** en `docs/propuestas.json` y su PDF, 7 propuestas nuevas:
- «Fallos pequeños de la revisión como usuario (07/12/2026)», alta, con los ocho fallos;
- «Añadir juegos sin entrar en cada ficha», alta;
- «Apuntar a mano la plataforma, las horas, las fechas y cada partida», alta;
- «La ficha: lo que vas a hacer, arriba», alta;
- «Tu cuenta: cambiar la contraseña y el correo, y entrar con el correo», alta;
- «Repaso de la biblioteca más rápido: la nota al terminar y de varios en varios», media;
- «Una página de Listas para descubrirlas», media.

Además, notas nuevas en «Biblioteca del perfil por tandas en vez de entera» (el buscador, el filtro por plataforma y «Mi biblioteca») y en «Borrar la cuenta, descargar mis datos y privacidad (RGPD)».

**Qué falta (depende de ti):** decidir por dónde sigo. Los ocho fallos ya están arreglados y en `main` (la entrada «Los ocho fallos pequeños de la revisión, arreglados»). Lo siguiente que recomiendo: «Añadir juegos sin entrar en cada ficha» y «La ficha: lo que vas a hacer, arriba», que son lo que más se nota al usarla.

**Cómo comprobarlo tú (guion):** en la copia de revisión, http://localhost:8004/.
1. **La contraseña.** Entra con `tester` y abre http://localhost:8004/cuenta/password_change/: es la página del admin de Django. En Editar perfil no hay enlace a ella ni campo de correo.
2. **La actividad.** Sin sesión, en http://localhost:8004/, mira «Lo último de la comunidad»: cinco «Tester Steam importó 1 juego de…» seguidos, y «Tester NextPlay empezó a jugar a Grand Theft Auto V» con una reseña de 50 horas debajo.
3. **El registro.** Sin sesión, http://localhost:8004/cuenta/registro/: «150 carácteres» y «Su contraseña no puede…».
4. **Añadir un juego.** Con `tester`, escribe «hades» arriba: no sale nada hasta pulsar Enter, y entre los resultados está «Heroes VI - Shades of Darkness». Para añadir uno hay que abrir su ficha.
5. **La ficha en el móvil.** Abre http://localhost:8004/juegos/hollow-knight/ en el móvil, o con la ventana estrecha: para ver «Añadir a tu biblioteca» hay que bajar.
6. **La reseña.** Con `tester`, añade a tu biblioteca un juego que no tengas y pulsa «Escribir una reseña», casi al final de su ficha: arriba pone «se guardan tu estado…».
7. **Deseos y Retos.** Con `tester_steam`: en http://localhost:8004/biblioteca/lista-de-deseos/, Atomic Heart II dice «No está en tus tiendas»; en http://localhost:8004/retos/, «Tres de rol antes de Navidad» sale dos veces.
8. **El perfil.** Con `tester_steam`, pulsa «Mi biblioteca» en Inicio: llegas arriba del perfil, y la biblioteca empieza unas cuatro pantallas más abajo, sin buscador.
9. Si el servidor no responde, levántalo con el comando de la entrada de abajo.

---

## 07/12/2026 · Revisión de lo pendiente y arreglo de «Me ha servido» (fusionado con main, pendiente de revisión)

**Rama:** `revision-pendientes`, encima de `main` (`5f0b599`). Fusionada con `main` el 07/12/2026 en el PR #50, con `fallos-de-la-revision`.

**Por qué:** me pediste «revísame las tareas pendientes». Las diez ramas de los PR #40 a #49 estaban en `main` sin que las hubieras probado, así que el 21/11 las probé yo en una copia, siguiendo sus guiones. Salió un fallo; con tu «Sí, arréglalo», lo he arreglado hoy.

**Qué revisé (el 21/11, en una copia de tu base de datos):**
- **Los tests:** 685 sin claves y 685 con claves falsas, todos bien.
- **Todas las pantallas:** 1.719 páginas con cinco cuentas (sin sesión, `tester_steam`, `tester`, `cliente_nuevo` y `demo1`), sin ningún error 500. Los 404 que salen son los esperables: una lista privada, los retos de otros, los logros de un juego que no tiene.
- **En el navegador, el guion de cada rama:**
  - **Comunidad de Clair Obscur:** la barra, las pestañas, lo fijado, lo plegado por horas y por logro, responder a una respuesta, «¿Cómo se consigue?», el aviso de respuesta y «Me ha servido».
  - **Publicaciones:** la imagen tapada como spoiler, «Con imágenes», Guardar y Guardados, la pestaña del perfil y publicar con dos imágenes.
  - **Configurar NextPlay** con `cliente_nuevo`: los cuatro pasos, la foto reducida de 1600 × 1200 a 800 × 600, los favoritos, «¡Listo!» con la gente que juega a lo mismo y que el aviso de Inicio se va. Una cuenta nueva creada por el formulario de registro también llega a Configurar NextPlay.
  - **«Vincular cuentas»** con `tester_steam`: no pregunta nada y salen Steam y PlayStation con su ✓.
  - **Cabecera automática:** pasa sola de Brawlhalla a The Witcher 3, y el color sale de ella.
  - **Formularios que avisan:** «Guardando…», «Guardar borrador» (que no publica) y volver atrás.
  - **Importar el CSV de ejemplo:** 4 juegos añadidos y 8 con horas actualizadas, como dice su guion.
  - **NextPlay Sync** con el programa de prueba: la biblioteca, la partida de hoy en el Diario y el código falso.
  - **GOG y Epic:** GOG con un usuario que no existe, contra GOG de verdad, y Epic con un código mal pegado.
  - **Avisos al móvil:** el manifiesto, el service worker y «Sin conexión».
  - **A 375 px de ancho:** nada se sale por los lados.

**Lo que encontré:**
- **Un fallo:** al pulsar «Me ha servido» en una pregunta, su cabecera seguía en «Sin resolver» hasta recargar. Arreglado hoy (abajo).
- **El guion de Publicaciones estaba desfasado:** desde la Comunidad de cada juego, la sección de la ficha se llama «Comunidad» y el filtro «Con imágenes» está en su pestaña. Corregidos sus pasos 1 a 3.
- **Dos «Overwatch»** en la biblioteca de `tester_steam` tras el CSV de ejemplo. No es un fallo: son el de 2016 (de PlayStation) y el de 2023, que IGDB llama ahora solo «Overwatch».

**Qué cambia para ti:** en una pregunta, al pulsar «Me ha servido», «Ya no me sirve» o al borrar la respuesta que servía, la etiqueta de arriba («Resuelta» o «Sin resolver») cambia a la vez que las respuestas, sin recargar.

**Qué he tocado:**
- `templates/social/_question_state.html`, nueva: la etiqueta. La usa la página de la pregunta, y `_replies.html` la manda aparte (`hx-swap-oob`) con las respuestas, como ya hacía con su contador.
- `social/community.py`, solo los docstrings, y `social/tests.py`: el test de «Me ha servido» comprueba la etiqueta al elegir, al quitar y al borrar.
- `docs/propuestas.json` y su PDF: lo revisado, en las nueve propuestas pendientes de revisión y en «Comunidad de cada juego». Todas siguen pendientes de revisión hasta que las pruebes tú. Y una propuesta nueva, «Importar Riot Games: League of Legends, TFT y Valorant».
- El PDF de funciones y esta bitácora: la entrada de Publicaciones y esta.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 685 en cada modo, todos bien.
- En el navegador, en la copia de revisión de esta sesión (puerto 8004), con `tester`: «Ya no me sirve» pone «Sin resolver» y «Me ha servido», «Resuelta», sin recargar la página.

**Qué falta (depende de ti):**
- **Probar lo que solo puedes probar tú:** los avisos push en tu Chrome, Epic con tu cuenta, la extensión dentro de Playnite y GOG con tu perfil. Sus guiones están en sus entradas.
- **Decirme qué propuestas pasan a «hecha».**

**Cómo comprobarlo tú (guion):** en la copia de revisión de esta sesión, http://localhost:8004/, que ya tiene el arreglo, con `tester`.
1. Abre http://localhost:8004/juegos/clair-obscur-expedition-33/comunidad/20/, la pregunta «Prueba de revisión: ¿qué equipo lleváis al final?». Arriba, junto a «Pregunta», pone «Resuelta».
2. En la respuesta de Tester Steam, pulsa «Ya no me sirve». Sin recargar, arriba pasa a «Sin resolver».
3. Pulsa «Me ha servido»: vuelve a «Resuelta», y la respuesta, a «Le ha servido a Tester NextPlay».
4. Si el servidor no responde, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-418f01/manage.py runserver 8004
   ```

---

## 21/11/2026 · Las cinco ramas del 14 al 17/11, en main y pendientes de revisión

**Ramas:** `publicaciones`, `primer-uso`, `avisos-que-llegan`, `comunidad-del-juego` y `configurar-nextplay`. Fusionadas con `main` en ese orden el 21/11/2026: [PR #45](https://github.com/mjovenburgui/NextPlay/pull/45), [#46](https://github.com/mjovenburgui/NextPlay/pull/46), [#47](https://github.com/mjovenburgui/NextPlay/pull/47), [#48](https://github.com/mjovenburgui/NextPlay/pull/48) y [#49](https://github.com/mjovenburgui/NextPlay/pull/49).

**Por qué:** te enseñé cómo estaba todo y contestaste «fusiónalo todo, ya lo probaré». Como las ramas van una encima de otra, entraron las cinco, cada una con su PR.

**Qué cambia para ti:**
- **Todo está en `main`**, y el servidor de `main` (http://localhost:8000/) lo enseña junto, con tu base de datos de verdad.
- **Tu base de datos tiene sus seis migraciones:** `social.0011` y `social.0012`, y `accounts.0033` a `accounts.0036`. Antes de aplicarlas hice una copia de seguridad. La última da por configuradas las cuentas que ya existían: el aviso de Configurar NextPlay solo les saldrá a las cuentas nuevas.
- **Las claves VAPID, en el `.env` de `main`**, las mismas de la copia de revisión: los avisos en el móvil o el ordenador ya se pueden activar en el 8000.
- **Pasan a «pendiente de revisión»** cinco propuestas:
  - «Publicaciones con imágenes asociadas a un juego»;
  - «Vincular cuentas empezando por «¿Dónde juegas?»»;
  - «NextPlay en el móvil como aplicación, con avisos que llegan»;
  - «Primer uso: traer tus juegos nada más crear la cuenta», hecha como Configurar NextPlay;
  - «Preguntas sobre un juego que no destripan nada», que se cerró con la comunidad.
- **«Comunidad de cada juego…» sigue «en curso»:** lo hecho ya está en `main`, pero falta «Tu partida como hilo».
- **Cuando las pruebes**, dime cómo ha ido: lo que vaya bien pasa a «hecha», y lo que falle lo arreglo.

**Qué he tocado:**
- `docs/propuestas.json` y su PDF: el estado, la nota y la revisión de esas seis propuestas.
- Esta bitácora: la tabla de arriba, cada entrada con su PR y la primera línea de cada guion, que dice en qué servidor seguirlo.
- Fuera del repositorio: el `.env` de `main` (las dos claves VAPID) y la copia de seguridad de tu base de datos.

**Cómo lo he comprobado:**
- Antes de fusionar, los tests sin claves y con claves falsas: 685 en cada modo, todos bien.
- Después, en tu base de datos, `migrate --check`, sin nada pendiente.
- El servidor de `main` en el navegador: Inicio, Configurar NextPlay y la comunidad de un juego cargan sin errores.

**Qué falta (depende de ti):** probarlo. Hay dos servidores, y no da igual cuál uses:
- **El de revisión**, http://localhost:8001/, con una copia de tu base de datos y el mismo código que `main`. Tiene los datos de prueba de estos guiones: las publicaciones de `demo1` y `demo2` en Grand Theft Auto V, los hilos de la comunidad de Clair Obscur: Expedition 33 y la cuenta `cliente_nuevo`, recién creada. Casi todos los guiones van aquí.
- **El de `main`**, http://localhost:8000/, con tu base de datos de verdad: lo que hagas ahí se queda. Es el sitio para activar los avisos con tu cuenta y quedártelos.
- Si el de revisión ya no está (vive en la carpeta de esta sesión de Claude y se va con ella), sus datos de prueba tampoco: en el 8000 no están. Configurar NextPlay se puede probar igual allí, con una cuenta nueva que se quedará en tu base de datos.

**Cómo comprobarlo tú (guion):** por orden de lo que más importa.
1. **Los avisos en tu Chrome**, lo primero: es lo único que no he podido probar. Sigue el guion de «NextPlay instalable y avisos que llegan»; sus pasos 2, 3, 6 y 7 también en el 8000, con tu cuenta.
2. **Configurar NextPlay con una cuenta nueva**, en el 8001: el guion de «Configurar NextPlay, cuarto paso» y el del final con gente a la que seguir.
3. **La comunidad de Clair Obscur**, en el 8001 con `tester_steam`: el guion de «Comunidad de cada juego».
4. **Publicaciones**, en el 8001 con `tester_steam`: su guion.
5. **«Vincular cuentas»**, en el 8001 con `tester_steam`: el paso 6 de «Primer uso y «¿Dónde juegas?»».
6. **Si un servidor no responde** (la app los para cuando la sesión se queda quieta), levántalo. El de `main`:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/manage.py runserver 8000
   ```

   El de revisión:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 17/11/2026 · Configurar NextPlay: gente a la que seguir en el final (fusionado con main, pendiente de revisión)

**Rama:** `configurar-nextplay`, tercer commit. Fusionada con `main` el 21/11/2026: [PR #49](https://github.com/mjovenburgui/NextPlay/pull/49). Pendiente de tu revisión.

**Por qué:** te pregunté «¿Añado al final gente a la que seguir que juegue a lo mismo que tú?» y contestaste «Sí, añádelo». Así tu Inicio, en «Siguiendo», no empieza vacío.

**Qué cambia para ti:**
- **«¡Listo!» propone hasta seis personas a las que seguir**, debajo del resumen y antes de «Ir a Inicio»:
  - son las de «A quién seguir» de Inicio: perfiles públicos a los que aún no sigues, primero los que tienen más juegos en común contigo;
  - cada una dice qué juegos tenéis en común, primero tus favoritos y después lo que más has jugado: «En común: Hades, Celeste y 10 más»;
  - su botón «Seguir» no recarga la página.
- **Si aún no tienes juegos**, el título pasa a «Gente activa en NextPlay» y propone a quien más ha hecho estos días.
- Si no hay nadie a quien proponer, la sección no sale.

**Qué he tocado:**
- `social/views.py`: `name_shared_games`, nueva, que nombra los juegos en común de cada persona propuesta.
- `accounts/views/configurar.py`: el final pide la gente a `suggested_people`, la misma de Inicio.
- Las plantillas:
  - el final;
  - la línea de cada persona (`social/_person.html`), que dice qué juegos tenéis en común cuando los trae.
- `app.css`, `README.md`, `docs/pantallas.json`, dos propuestas (la del primer uso y la de la gente que sigues) y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 685 en cada modo, todos bien. Después volví a pasar los de la documentación y los de Configurar NextPlay con la documentación ya al día: todos bien.
  - 2 nuevos:
    - a quién propone y en qué orden, sin quien ya sigues ni los perfiles privados, con los juegos nombrados (los favoritos primero);
    - el título de cuando aún no tienes juegos, y que sin nadie a quien proponer no sale nada.
- En el navegador de Claude, con `cliente_nuevo` y ocho juegos de prueba en la copia:
  - salen `tester`, `tester_steam`, `demo1`, `demo2`, `demo3` y `probador`, cada uno con lo que tiene en común;
  - «Seguir» a `demo1` cambia el botón a «Siguiendo» sin salir de la página, y su actividad sale en Inicio, en «Siguiendo»;
  - en dos columnas en el ordenador y en una a 375 px, sin que se salga nada.
- Después he dejado `cliente_nuevo` otra vez como recién creada: sin los juegos de prueba, sin seguir a `demo1` y sin el aviso que le llegó a `demo1`.

**Qué falta (depende de ti):**
- Revisarlo.
- Sin migraciones nuevas.

**Cómo comprobarlo tú (guion):** en http://localhost:8001/, la copia de revisión. Para los cuatro pasos, sigue el guion de la entrada de abajo; esto es solo el final. Ya está en `main`, pero el guion sigue en la copia, como el de los cuatro pasos.
1. **Sin juegos.** Con una cuenta nueva (o `cliente_nuevo`, que el panel de Claude ya tiene abierta como recién creada), abre http://localhost:8001/cuenta/configurar/listo/. Debajo del resumen sale «Gente activa en NextPlay», con `tester_steam`, `tester` y las cuentas demo.
   - Ojo: abrir «¡Listo!» da la configuración por terminada y quita el aviso de Inicio. Si quieres probar antes los cuatro pasos y el aviso, hazlo primero.
2. **Con juegos.**
   - Añade a tu biblioteca, desde su ficha, un par de juegos que tengan otros (por ejemplo The Witcher 3 y Grand Theft Auto V).
   - Vuelve a http://localhost:8001/cuenta/configurar/listo/: ahora el título es «Gente que juega a lo mismo que tú», y cada persona dice qué juegos tenéis en común.
   - Si uno de esos juegos es tu favorito (en Tu perfil), sale el primero en «En común».
3. **Sigue a alguien.**
   - Pulsa «Seguir»: el botón pasa a «Siguiendo» sin recargar.
   - En Inicio, en «Siguiendo», sale lo que hace.
   - Si recargas «¡Listo!», ya no se te propone.

---

## 15/11/2026 · Configurar NextPlay, cuarto paso: tu perfil y los avisos en este dispositivo (fusionado con main, pendiente de revisión)

**Rama:** `configurar-nextplay`, segundo commit, encima del de la pantalla. Fusionada con `main` el 21/11/2026: [PR #49](https://github.com/mjovenburgui/NextPlay/pull/49). Pendiente de tu revisión.

**Por qué:** te pregunté «¿Añado un cuarto paso para tu perfil y los avisos en el móvil?» y contestaste «Sí, añádelo».

**Qué cambia para ti:**
- **Configurar NextPlay tiene ahora cuatro pasos.** Dónde compras ya no termina: su botón pasa a «Seguir» y lleva al cuarto, **Tu perfil** (`/cuenta/configurar/perfil/`), con:
  - **Tu foto**: la de Steam, PlayStation o Xbox (las que tengas vinculadas, con su imagen), una tuya o tu inicial.
    - Al elegir «Una tuya» sale el botón para subirla. Si es muy grande, se reduce antes de subirla, como en Editar perfil.
    - Si eliges la que ya pondría la automática, se queda en automática: si un día subes una foto, se cambia sola.
  - **Tu nombre**, con los de tus cuentas (tu nombre de Steam, tu PSN ID, tu gamertag) a un clic.
  - **Sobre ti**: unas líneas, si quieres.
  - **Tus favoritos**, hasta cinco: los que ya tienes y, detrás, los juegos que más has jugado, con sus portadas y sus horas. Con cinco marcados, los demás se bloquean hasta que desmarques uno.
  - **Avisos en este dispositivo**: el mismo botón «Activar en este dispositivo» de Editar perfil, en pequeño. Al activarlos no recarga la página, así no pierdes lo que hayas escrito.
- **El final, «¡Listo!»**, resume también cómo te ven (tu foto y tu nombre), tus favoritos y en cuántos dispositivos tienes los avisos, con «Activarlos» si aún no.
- **El aviso de Inicio** te lleva a Tu perfil cuando ya has pasado por las tiendas, aunque hayas elegido todas.

**Qué he tocado:**
- `accounts`:
  - `forms.py`: el formulario nuevo `SetupProfileForm`;
  - `views/configurar.py`: el paso nuevo, el resumen del final y el paso que toca después;
  - `urls.py` y el mensaje del registro, que ahora dice «son cuatro pasos».
- Las plantillas:
  - `accounts/setup/perfil.html`, nueva;
  - `accounts/_devices.html`, la tarjeta de los avisos, que ahora también sabe ir en pequeño;
  - `accounts/_shrink_image.html`, nueva: la función que reduce las fotos antes de subirlas, sacada de Editar perfil para usarla en los dos sitios;
  - Dónde compras, el final y el aviso de Inicio.
- `app.css`, `README.md`, `docs/pantallas.json`, dos propuestas (la del primer uso y la de NextPlay como aplicación) y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 683 en cada modo, todos bien. Después volví a pasar los 200 de la documentación, `games` y los pasos con los últimos retoques: todos bien.
  - 4 nuevos: lo que propone el paso (fotos, nombres y juegos), guardar el nombre y los favoritos (con el tope de cinco), subir una foto (que se reduce, queda centrada y borra la anterior) y los avisos en este dispositivo, con y sin claves;
  - 3 cambiados: el aviso de Inicio, que haga falta sesión y las tiendas, que ahora siguen a Tu perfil.
- En el navegador de Claude, con `cliente_nuevo` y ocho juegos de prueba en la copia:
  - los cuatro pasos seguidos;
  - una foto de 1600 × 1200 que se redujo a 800 × 600 antes de subirse;
  - el nombre, con la inicial cambiando a la vez;
  - el tope de cinco favoritos;
  - el final, y que el aviso de Inicio se va.
- El paso 4 de `tester_steam`, solo mirándolo, sin guardar nada: salen su foto de Steam, la de PlayStation, la suya y sus juegos con más horas.
- A 375 px no se sale nada, y Editar perfil sigue reduciendo las fotos.
- Lo que no he podido probar: activar de verdad los avisos desde el paso, porque el navegador de Claude no tiene servicio push.
- Después he dejado `cliente_nuevo` otra vez como recién creada, sin los juegos ni la foto de prueba.

**Qué falta (depende de ti):**
- Revisarlo, y activar los avisos desde el paso en tu Chrome.
- Sin migraciones nuevas: al fusionar basta con las de antes (`accounts.0036` de esta rama, más las de las otras).

**Cómo comprobarlo tú (guion):** en http://localhost:8001/, la copia de revisión. Este guion sustituye al de la entrada de abajo. Ya está en `main`, pero el guion sigue en la copia: así las cuentas de prueba no se quedan en tu base de datos de verdad.
1. **Crea una cuenta nueva** en http://localhost:8001/cuenta/registro/, con un correo inventado. Si no quieres crearla, el panel de Claude ya tiene abierta `cliente_nuevo` como recién creada, en Inicio, con el aviso «Termina de configurar NextPlay».
2. **Dónde juegas.** Marca, por ejemplo, Steam y Nintendo Switch, y pulsa «Seguir».
3. **Tus juegos.** Vincula Steam si quieres ver tus juegos en los favoritos del paso 4, o pulsa «Saltar por ahora».
4. **Dónde compras.** Vienen marcadas Steam y la eShop. Pulsa «Seguir»: ahora lleva a Tu perfil.
5. **Tu perfil.**
   - En «Tu foto», elige «Una tuya» y sube una foto del móvil o del ordenador: se ve en su casilla al momento.
   - Escribe tu nombre (o pulsa uno de los de tus cuentas, si vinculaste Steam) y unas líneas sobre ti.
   - Si tienes juegos, marca hasta cinco favoritos: el sexto no deja.
   - En «Avisos en este dispositivo», pulsa «Activar en este dispositivo» y acepta el permiso del navegador. Debe decir «Activados en este dispositivo» sin recargar la página ni borrar lo que has escrito.
   - Pulsa «Guardar y terminar».
6. **¡Listo!** Comprueba «Te ven como» (tu foto y tu nombre), «Tus favoritos» y «En el móvil». Tu foto también sale ya arriba a la derecha.
7. **Vuelve a Tu perfil** desde la barra de pasos: sale lo que guardaste. Con «Ver tu perfil» del final, los favoritos están en «Juegos favoritos».
8. **El aviso de Inicio.** Con otra cuenta nueva, pulsa «Lo termino más tarde» en Tu perfil. El «Seguir» de Inicio te lleva al primer paso que te falte: a Tus juegos si aún no tienes ninguno y, si ya tienes, a Tu perfil.
9. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 15/11/2026 · Configurar NextPlay: el primer uso, en una pantalla con sus pasos (fusionado con main, pendiente de revisión)

**Rama:** `configurar-nextplay`, encima de `comunidad-del-juego`. Fusionada con `main` el 21/11/2026: [PR #49](https://github.com/mjovenburgui/NextPlay/pull/49). Pendiente de tu revisión.

**Por qué:** me dijiste que el primer uso no debería verse así, como una tarjeta en Inicio, sino como «una pantalla de configuración que ya no solo sirva para enlazar cuentas sino para elegir qué tiendas utiliza y tal para el tema de los precios».

**Qué cambia para ti:**
- **Al crear la cuenta se va a Configurar NextPlay** (`/cuenta/configurar/`), una pantalla propia con una barra de tres pasos arriba:
  1. **Dónde juegas**: las mismas casillas de siempre (Steam, otras tiendas de PC, PlayStation, Xbox y Switch).
  2. **Tus juegos**: la forma recomendada de traerlos de cada sitio que has marcado, y cuántos tienes ya. Al vincular Steam o Xbox, que se hace en su web, vuelves a este paso y no al perfil.
  3. **Dónde compras**: las tiendas de las que quieres precios, historial y avisos.
     - Las principales salen con su logo; las demás (las de las editoras y las de claves), plegadas.
     - Ya vienen marcadas según dónde juegas: Steam si juegas en Steam; Epic, GOG, EA, Ubisoft y Blizzard si usas otras tiendas de PC; Xbox y Microsoft Store si juegas en Xbox, y la eShop si juegas en Switch.
     - Aquí también eliges si las bajadas de tu lista de deseos te llegan por correo.
     - A quien juega en PlayStation se le dice que de PlayStation Store aún no hay precios.
- **Un final, «¡Listo!»**: un resumen de lo que ha quedado (dónde juegas, tus juegos, de qué tiendas verás precios y cómo te llegan las bajadas), cada cosa con su enlace para cambiarla, y «Ir a Inicio».
- **Cada paso se puede saltar**, y «Lo termino más tarde» vuelve a Inicio.
- **Inicio ya no lleva la tarjeta grande.** Mientras no termines, arriba sale un aviso pequeño, «Termina de configurar NextPlay», con:
  - «Seguir», que te lleva al paso que te falta;
  - «No me hace falta», que lo quita.
- **Editar perfil** enlaza a la pantalla para repasarla, y sus tiendas usan el mismo selector, con logos.
- **Las cuentas que ya existían** se dan por configuradas: ni tú ni `tester_steam` veréis el aviso.

**Qué he tocado:**
- `accounts`:
  - `views/configurar.py`, nuevo: los tres pasos, el final y «No me hace falta»;
  - el campo `Profile.setup_done_at`, con su migración `accounts.0036`;
  - el registro, que ahora lleva aquí;
  - la vuelta de Steam y de Xbox, que regresa a la página desde la que empezaste;
  - Editar perfil, con el selector de tiendas compartido (`views/comun.py`).
- Inicio: el aviso en lugar de la tarjeta.
- Las plantillas:
  - `accounts/setup/`, nuevas;
  - `accounts/_shop_picker.html`, nueva;
  - «¿Dónde juegas?» partido en tres piezas que comparten la ventana «Vincular cuentas» y la pantalla nueva.
- `app.css`, `README.md`, `docs/pantallas.json` (la pantalla Configurar NextPlay), las dos propuestas del primer uso y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 679 en cada modo, todos bien.
  - 7 nuevos: los tres pasos, el final, el aviso de Inicio, que haga falta sesión y que Steam vuelva al paso;
  - 4 de antes, cambiados: los dos del registro y el de Switch, que ahora va en Tus juegos (en `accounts`), y el de las tiendas de Editar perfil (en `games`);
  - 1 quitado: el de la tarjeta de Inicio, que ya no existe.
  - La última pasada entera dio un fallo, el test del registro que aún esperaba Inicio. Lo cambié y volví a pasar los 255 de `accounts` en los dos modos: todos bien.
- En el navegador de Claude, con la cuenta de prueba `cliente_nuevo` como recién creada:
  - el aviso de Inicio;
  - los tres pasos y el final, con las tiendas marcadas según dónde juega;
  - que el aviso se va al terminar;
  - Editar perfil con el selector nuevo;
  - que los precios de la ficha siguen igual;
  - que a 375 px no se sale nada.

**Qué falta (depende de ti):**
- Revisarlo.
- Al fusionarlo con `main`, tu base de datos necesitará `accounts.0036`, además de las migraciones de las otras ramas.

**Cómo comprobarlo tú (guion):** en http://localhost:8001/, la copia de revisión. Ya no vale tal cual: desde el cuarto paso, Dónde compras lleva a Tu perfil, y el guion completo es el de la entrada de arriba.
1. **Crea una cuenta nueva** en http://localhost:8001/cuenta/registro/, con un correo inventado. Si no quieres crearla, el panel de Claude ya tiene abierta la cuenta de prueba `cliente_nuevo` como recién creada.
2. **Dónde juegas.** Al crearla llegas a Configurar NextPlay. Marca, por ejemplo, Steam, Otras tiendas de PC y Nintendo Switch, y pulsa «Seguir».
3. **Tus juegos.** Salen los pasos de Steam (desplegado), Otras tiendas de PC y Switch.
   - El de Switch pide tu código de amigo: pon uno y vuelves al mismo paso.
   - Pulsa «Saltar por ahora».
4. **Dónde compras.**
   - Ya están marcadas Steam, Epic, GOG y la eShop, y en «Otras tiendas», Blizzard, EA y Ubisoft.
   - Quita alguna, quita el correo si quieres y pulsa «Guardar y terminar».
5. **¡Listo!** Comprueba el resumen y pulsa «Ir a Inicio»: ya no sale el aviso.
6. **El aviso de Inicio.**
   - Con otra cuenta nueva, en vez de terminar pulsa «Lo termino más tarde».
   - En Inicio sale «Termina de configurar NextPlay»: «Seguir» te lleva al paso que te falta, y «No me hace falta» lo quita.
7. **Editar perfil.**
   - Arriba está el enlace «Configurar NextPlay».
   - En «Tiendas en las que compras» están las mismas baldosas con logo.
8. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 15/11/2026 · Comunidad de cada juego: hilos, preguntas y spoilers según lo que llevas jugado (fusionado con main, pendiente de revisión)

**Rama:** `comunidad-del-juego`, encima de `avisos-que-llegan`. Fusionada con `main` el 21/11/2026: [PR #48](https://github.com/mjovenburgui/NextPlay/pull/48). Pendiente de tu revisión.

**Por qué:** te pregunté «¿Sigo con la comunidad de cada juego (hilos y preguntas)?» y contestaste «Sí, sigue». Era tu petición del 14/11: que dentro de cada juego haya una pestaña de comunidad con todo lo que se publica de él, y poder hacer hilos.

**Qué cambia para ti:**
- **Una barra en cada juego**, debajo de la cabecera de la ficha: «Ficha · Comunidad · Listas», con cuántas cosas hay en las dos últimas. Las Listas del juego llevan la misma barra.
- **La pestaña Comunidad** (`/juegos/<juego>/comunidad/`):
  - todo lo que se publica sobre el juego, sus hilos y sus preguntas, de lo que tiene actividad más reciente a lo que menos;
  - las pestañas Todo, Hilos, Preguntas y Con imágenes, con «Cargar más»;
  - lo fijado por un administrador, arriba;
  - «Abrir un hilo», «Preguntar» y «Publicar»;
  - a la derecha, «Lo que llevas»: tus horas y qué se te pliega por ir por detrás.
- **Cada mensaje dice cómo iba quien lo escribió**, con lo que tenía al escribirlo: sus horas verificadas con el logo de donde salen, si lo había terminado y su «Platino» o «100 %».
- **Lo que destripa se pliega solo**, diciendo por qué, y se abre con un clic:
  - lo que se escribió con 10 h o más de las que llevas tú, si no lo has terminado (la misma regla que las reseñas);
  - lo que su autor marca como que destripa hasta un logro que aún no tienes. Al abrir un hilo, lo eliges entre los logros que tienes tú, en el orden del juego.
- **Las respuestas** pueden contestar a otra respuesta: salen con su cita, sin anidarse. Cada respuesta sube el hilo en la comunidad.
- **En las preguntas**, quien pregunta pulsa «Me ha servido» en una respuesta: sale la primera y la pregunta queda «Resuelta».
- **«¿Cómo se consigue?»**: en «Tus logros» de la ficha, cada logro que te falta lo lleva.
  - Si ya hay una pregunta sobre ese logro, te lleva a ella. Si no, a hacerla, con el título puesto.
  - En los logros ocultos, el título no destapa el nombre.
  - Las respuestas de quien tiene ese logro llevan «Lo tiene».
- **En la ficha**, la sección Publicaciones pasa a ser «Comunidad»: lo último (tres cosas) y «Ver toda la comunidad».
- **En el feed, el perfil y Guardados**, los hilos y las preguntas salen con su título y sin su texto, para no destripar nada fuera de su comunidad.
- **Avisos nuevos**, en el grupo «Hilos y preguntas» de Editar perfil › Avisos:
  - cuando responden en tu hilo o a tu pregunta;
  - cuando contestan a una respuesta tuya;
  - cuando tu respuesta le ha servido a quien preguntó.

  Llegan a la campana y como notificación.

**Lo que he decidido yo (cámbialo si no te convence):**
- **Los hilos y las preguntas son publicaciones** con título, no un modelo aparte. Así tienen ya imágenes, «me gusta», guardar, denuncias y feed.
- **Las respuestas de las preguntas también se pliegan** si van por delante de ti, aunque las hayas pedido tú. En «¿Cómo se consigue?» quizá prefieras verlas abiertas: es un cambio pequeño.
- **El plegado por logro solo vale dentro de una plataforma.** Si el autor marca un logro de Steam, quien juega en PlayStation lo verá plegado aunque haya llegado más lejos. Emparejar los logros por su nombre está apuntado en la propuesta.
- **Sin correo para las respuestas**, de momento: llegan a la campana y como notificación. Por correo podrían ser demasiados.
- **No he hecho «Tu partida como hilo»**, el quinto paso de la propuesta (un hilo tuyo por juego con tus horas de cada momento). Es una pieza aparte y lo dejo para otra rama.

**Qué he tocado:**
- `social`:
  - `community.py`, nuevo: la comunidad, el hilo, abrir uno, responder, «Me ha servido», «¿Cómo se consigue?» y el plegado;
  - los modelos: `Post` gana tipo, título, última actividad, fijado, cerrado, el logro por el que pregunta y la respuesta elegida, y `PostComment` gana a qué respuesta contesta. Los dos guardan cómo iba su autor (`PlaySnapshot`). Migración `social.0012`;
  - los formularios `ThreadForm` y `ReplyForm`, el admin (con «Fijar» y «Cerrar») y las direcciones.
- `accounts`: los cuatro tipos de aviso nuevos y su grupo (migración `accounts.0035`).
- `library/models.py`: lo que guarda las horas de las reseñas, ahora compartido con la comunidad.
- La ficha (barra y sección Comunidad), Listas del juego, «Tus logros» y las tarjetas del feed.
- Plantillas nuevas: `social/community.html`, `thread.html`, `thread_form.html` y sus trozos, y `games/_tabs.html`.
- `app.css`, `README.md`, `docs/pantallas.json` (tres pantallas nuevas: Comunidad del juego, Hilo o pregunta y Nuevo hilo o pregunta), las propuestas y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 673 en cada modo, todos bien. Hay 9 nuevos:
  - las pestañas;
  - responder con cita y los avisos;
  - los hilos cerrados;
  - el plegado por horas y por logro;
  - «Me ha servido»;
  - «¿Cómo se consigue?»;
  - lo fijado con «Cargar más»;
  - borrar.
- En el navegador de Claude, en la copia de revisión, con `tester_steam` y la comunidad de prueba de Clair Obscur: Expedition 33:
  - la comunidad, el hilo plegado por horas y el plegado por un logro oculto;
  - responder a una respuesta: sale al momento, con su cita y tus horas;
  - la pregunta resuelta con «Lo tiene»;
  - «¿Cómo se consigue?» desde «Tus logros», tanto a una pregunta que ya existe como a una nueva;
  - el formulario para abrir un hilo y lo último de la comunidad en la ficha;
  - a 375 px no se sale nada;
  - la consola no da errores.

**Qué falta (depende de ti):**
- Revisarlo.
- Al fusionarlo con `main`, tu base de datos necesitará `social.0012` y `accounts.0035`, además de las de las otras tres ramas.

**Cómo comprobarlo tú (guion):** en http://localhost:8001/, la copia de revisión, con `tester_steam`. La comunidad de Clair Obscur: Expedition 33 ya tiene hilos y preguntas de prueba de `demo1`, `demo2`, `demo3` y `tester`. Ya está en `main`, pero esos hilos de prueba solo están en la copia: sigue el guion en el 8001.
1. **La barra.** Abre http://localhost:8001/juegos/clair-obscur-expedition-33/.
   - Debajo de la cabecera está «Ficha · Comunidad 6 · Listas 0».
   - Baja hasta «Comunidad»: salen las tres cosas más recientes y «Ver toda la comunidad (6)».
2. **La comunidad.** Pulsa la pestaña Comunidad.
   - Prueba las pestañas Todo, Hilos, Preguntas y Con imágenes.
   - La guía de `demo1` va arriba, «Fijado», y dice «Va por delante de ti»: la escribió con 95 h y tú llevas 53,2.
   - El hilo de `demo3` dice «Destripa un logro que no tienes».
   - A la derecha, «Lo que llevas».
3. **Lo plegado.** Abre la guía.
   - Va plegada: «Se escribió a las 95 h y tú llevas 53,2 h…». Ábrela.
   - En las respuestas, la de `demo3` (120 h) también va plegada.
4. **Responder a una respuesta.** En la de `demo2`, pulsa «Responder».
   - Encima del cuadro sale «Respondiendo a demo2».
   - Escribe algo y pulsa «Responder»: sale al momento, con la cita y tus 53,2 h.
5. **Una pregunta resuelta.** Abre «¿Cómo se consigue «Seguir el rastro»?».
   - Arriba, el logro, con «Aún no lo tienes».
   - La respuesta de `demo1` va la primera, con «Le ha servido a demo2» y «Lo tiene».
6. **«¿Cómo se consigue?».** En la ficha, despliega «Tus logros» › «Ver tus logros de Steam». Cada logro que te falta lleva «¿Cómo se consigue?».
   - En «Seguir el rastro», te lleva a la pregunta del paso 5.
   - En uno oculto, a «Preguntar», con el título «¿Cómo se consigue este logro oculto?» y el nombre tapado.
7. **Abre un hilo.** Pulsa «Abrir un hilo».
   - Ponle título y texto, y en «¿Hasta dónde destripa?» elige uno de tus logros, por ejemplo «El final».
   - En una ventana de incógnito, entra con `tester` y ábrelo: le sale plegado, porque no tiene ese logro.
   - Si `tester` responde, a `tester_steam` le llega el aviso.
8. **Haz una pregunta** y respóndela con `tester`.
   - Vuelve a `tester_steam` y pulsa «Me ha servido» en esa respuesta.
   - Sale la primera, y en la comunidad la pregunta pasa a «Resuelta».
9. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 14/11/2026 · NextPlay instalable y avisos que llegan al móvil y por correo (fusionado con main, pendiente de revisión)

**Rama:** `avisos-que-llegan`, encima de `primer-uso`. Fusionada con `main` el 21/11/2026: [PR #47](https://github.com/mjovenburgui/NextPlay/pull/47). Pendiente de tu revisión.

**Por qué:** te pregunté «¿Sigo con los avisos que llegan al móvil y por correo?» y contestaste «Sí, sigue». Era lo segundo del repaso como cliente: hasta ahora, todo iba a la campana y solo las bajadas de precio podían ir por correo.

**Qué cambia para ti:**
- **NextPlay se puede instalar** en el móvil y en el ordenador. Tiene:
  - su icono, la N del favicon;
  - pantalla completa;
  - accesos directos a Qué jugar, Deseos, Publicar y Avisos.

  Cuando el navegador lo ofrece, sale «Instalar NextPlay» en el menú de tu cuenta.
- **Sin conexión:** si no hay red, en vez del error del navegador sale una página de NextPlay con «Volver a intentarlo». Lo demás va siempre a la red, así que nunca verás una página vieja.
- **Avisos en el móvil y el ordenador:** una tarjeta nueva en Editar perfil (en el menú de la izquierda, «En el móvil»). En ella:
  - «Activar en este dispositivo», «Mandar una prueba» y «Desactivar aquí»;
  - «Tus dispositivos», cada uno con «Quitar»;
  - cómo instalar NextPlay.

  Los avisos llegan como los de cualquier aplicación, aunque no tengas NextPlay abierta.
- **La sección Avisos de Editar perfil es más compacta.** Cada tipo de aviso es una fila con tres casillas de icono:
  - campana;
  - notificación;
  - correo, en los que lo admiten.

  Una leyenda arriba dice cuál es cuál. Todo empieza encendido, como antes.
- **Por correo, también los retos:** cuando a uno le quedan pocos días y cuando termina, cómo has quedado.
- **En Avisos**, si aún no los tienes en ningún dispositivo, un recuadro te dice dónde activarlos.

**Lo que no pude hacer como quería:** la librería habitual para esto, `pywebpush`, no se pudo instalar. El modo automático no me deja instalar paquetes, y lo intenté dos veces. Lo he hecho con la biblioteca estándar de Python:
- **La firma VAPID** (`accounts/vapid.py`) da exactamente los resultados de prueba oficiales de RFC 6979.
- **Los avisos viajan sin contenido:** el servicio push del navegador solo despierta a NextPlay en tu dispositivo, y este le pregunta qué enseñar. Así el texto de tus avisos no pasa por Google ni por Apple.
- **Si prefieres la librería**, instálala tú:

  ```bash
  C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe -m pip install pywebpush
  ```

  Dímelo y la uso para que el texto vaya cifrado dentro del aviso.

**Qué he tocado:**
- `accounts`:
  - `vapid.py` y `push.py`, nuevos;
  - el modelo `PushSubscription`, con su migración `accounts.0034`;
  - el canal «notificación» en `notices.py`, y el correo de los retos;
  - las vistas de `views/aplicacion.py`: manifiesto, service worker, Sin conexión y las direcciones de los avisos push;
  - el comando `vapid_keys`;
  - el formulario de Avisos.
- `config/settings.py`: las claves VAPID.
- Las plantillas:
  - `sw.js`, `offline.html` y `accounts/_devices.html`, nuevas;
  - `base.html`, Editar perfil y Avisos.
- `static/icons/`: los cinco iconos, dibujados desde el favicon.
- `app.css`.
- `README.md`, `docs/pantallas.json` (la pantalla «Sin conexión»), la propuesta y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 664 en cada modo, todos bien. Hay 21 nuevos, entre ellos:
  - la firma, contra los vectores de RFC 6979;
  - activar y quitar dispositivos;
  - lo que se manda;
  - lo que enseña cada dispositivo;
  - la prueba y el correo de los retos.
- En el navegador de Claude, en la copia de revisión:
  - el service worker cubre toda la web y guarda «Sin conexión»;
  - el manifiesto carga, con sus iconos y accesos directos;
  - Editar perfil y Avisos se ven bien. Como el panel estaba oculto, las capturas las hice con Chrome sin ventana;
  - a 375 px no se sale nada;
  - la consola no da errores.
- **Lo que no he podido comprobar:** que la notificación llegue de verdad. El navegador de Claude bloquea las notificaciones y no tiene servicio push. Eso lo tienes que probar tú (guion de abajo).

**Qué falta (depende de ti):**
- Probar el push en tu Chrome.
- Al fusionarlo con `main`:
  - tu base de datos necesitará `accounts.0034` (más `accounts.0033` y `social.0011`, de las otras dos ramas);
  - el `.env` de `main` necesitará sus dos claves VAPID. Las genera `manage.py vapid_keys`.

**Cómo comprobarlo tú (guion):** en **tu Chrome** (no en el de Claude), en http://localhost:8001/, la copia de revisión. Ya tiene sus claves VAPID. Desde el 21/11 también va en `main` (http://localhost:8000/, tu base de datos de verdad), que tiene las mismas claves: ahí puedes activarlos con tu cuenta y quedártelos (pasos 2, 3, 6 y 7). Los pasos 4 y 5, que usan `tester` y una publicación de prueba de `tester_steam`, solo en la copia.
1. **Entra** con `tester_steam`.
2. **Activa los avisos.** Ve a Editar perfil y, en el menú de la izquierda, a «En el móvil».
   - Pulsa «Activar en este dispositivo» y acepta el permiso de Chrome.
   - La página se recarga con «Activados en este dispositivo».
   - En «Tus dispositivos» sale «Chrome en Windows».
3. **Manda una prueba.** Pulsa «Mandar una prueba».
   - En unos segundos sale una notificación de Windows: «NextPlay · Así te llegarán los avisos a este dispositivo».
   - Púlsala: se abre Avisos.
4. **Un aviso de verdad.** En una ventana de incógnito, entra con `tester` y sigue a `tester_steam` (en http://localhost:8001/u/tester_steam/, «Seguir»; en la copia aún no lo sigue). A `tester_steam` le llega «Nuevo seguidor» como notificación, aunque tenga cerrada la pestaña de NextPlay.
5. **Las casillas.**
   - Como `tester_steam`, en Editar perfil › Avisos, quita «Notificación» (el icono del móvil) en «Me gusta» y guarda.
   - Con `tester`, dale «me gusta» a la publicación de `tester_steam` en la ficha de Grand Theft Auto V («Me ha costado, pero ya está…»).

   Llega a la campana, pero no como notificación.
6. **Instalar.** En la barra de direcciones de Chrome, pulsa el icono de instalar (o abre el menú de tu cuenta › «Instalar NextPlay»). Se abre en su propia ventana, con la N.
7. **Sin conexión.** Con NextPlay abierta, pulsa F12 › Red › «Sin conexión» y recarga: sale la página de NextPlay «Sin conexión».
8. **En el móvil Android** (opcional). Levanta la copia para la red de casa:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 0.0.0.0:8003
   ```

   En Chrome del móvil:
   - abre `chrome://flags/#unsafely-treat-insecure-origin-as-secure`;
   - añade `http://192.168.1.88:8003` y reinicia Chrome;
   - entra en esa dirección y repite los pasos 2 y 3.

   Si no carga, puede ser el cortafuegos de Windows.
9. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 14/11/2026 · Primer uso y «¿Dónde juegas?» (fusionado con main, pendiente de revisión)

**Rama:** `primer-uso`, encima de `publicaciones`. Fusionada con `main` el 21/11/2026: [PR #46](https://github.com/mjovenburgui/NextPlay/pull/46). Pendiente de tu revisión.

**Por qué:** en el repaso como cliente, lo más flojo eran los primeros cinco minutos y la ventana de vincular, y me dijiste «empieza por el primer uso y lo de ¿dónde juegas?».

**Qué cambia para ti:**
- **Al crear la cuenta vas a Inicio, no al catálogo.** Mientras tu biblioteca esté vacía, arriba del todo está la tarjeta **«Trae tus juegos»**. Se va en cuanto tienes un juego.
- **«¿Dónde juegas?»:** cinco casillas grandes (Steam, Otras tiendas de PC, PlayStation, Xbox y Nintendo Switch). Se guarda en tu perfil y no se vuelve a preguntar. A quien ya tiene cuentas vinculadas no se le pregunta: se deduce de ellas.
- **Con la respuesta, un paso por plataforma**, con lo que trae («Horas · Logros · Lista de deseos · Cada noche») y la forma recomendada:
  - Steam, con su inicio de sesión;
  - Otras tiendas de PC, con Playnite (Epic, EA, Ubisoft, Battle.net, Amazon y GOG) o, solo para GOG, el perfil público;
  - PlayStation, con su código;
  - Xbox, como «Pronto» mientras no tengas la aplicación de Microsoft, con el campo del gamertag;
  - Switch, que explica que no se puede y pide el código de amigo.

  Solo va desplegado el siguiente que falta, y lo hecho sale en verde. El resto (un archivo, Epic con un código y tus cuentas de otras plataformas) va plegado en «Otras formas».
- **La ventana «Vincular cuentas» del perfil es lo mismo.** Ya no son las ocho tarjetas una debajo de otra. Si tu biblioteca está vacía, también la abre el botón «Traer mis juegos».
- **Sin nombres técnicos para los clientes.** «Faltan XBOX_CLIENT_ID…» o «falta STEAM_API_KEY» solo los ve el personal de NextPlay (`is_staff`), también en Editar perfil y en los avisos. «Experimental» ya no sale en la ventana.
- **Playnite explica qué es:** si no lo tienes, su primer paso dice que es un lanzador gratuito y dónde bajarlo.

**Qué he tocado:**
- `accounts`:
  - el campo `Profile.play_platforms`, con su migración `accounts.0033`;
  - `where_you_play` y `where_steps`, que dicen dónde juegas y qué paso va desplegado;
  - la vista `play_platforms` (`cuenta/donde-juegas/`);
  - el registro, que lleva a Inicio;
  - los avisos de lo que no está configurado.
- `games/views.py`: la tarjeta de Inicio.
- Las plantillas:
  - nuevas: `accounts/linking/_where.html`, `_where_form.html` y `_handle_form.html`;
  - la ventana, los paneles de Steam, Xbox y Playnite, Inicio y el vacío de la biblioteca del perfil.
- `app.css`.
- `docs/pantallas.json`, las dos propuestas y los dos PDF.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 643 en cada modo, todos bien. Hay 13 nuevos.
- En el navegador, en la copia de revisión, con una cuenta recién creada:
  - el registro lleva a Inicio con la tarjeta;
  - la pregunta;
  - el paso de cada plataforma;
  - el código de amigo de Switch;
  - «Cambiar»;
  - la ventana del perfil y su botón en la biblioteca vacía.
- Con `tester_steam`: la ventana no pregunta y enseña Steam y PlayStation hechos.
- En el móvil, a 375 px: nada se sale por los lados, ni con todo desplegado.

**Qué falta (depende de ti):** revisarlo. Al fusionarlo con `main`, tu base de datos necesitará `accounts.0033` (y `social.0011`, de `publicaciones`). Las aplicaré yo, con una copia de seguridad antes.

**Cómo comprobarlo tú (guion):** en el servidor de revisión, http://localhost:8001/. Es una copia de tu base de datos: lo que hagas no toca la de verdad. Ya está en `main`, pero los pasos 1 a 5 no valen tal cual: desde Configurar NextPlay, al registrarte vas a esa pantalla y no a la tarjeta de Inicio (su guion es el de la entrada «Configurar NextPlay, cuarto paso»). El paso 6, «Vincular cuentas» con `tester_steam`, sí.
1. **Una cuenta nueva.** En http://localhost:8001/cuenta/registro/ crea una cuenta cualquiera. Vas a Inicio, y arriba del todo está «Trae tus juegos» con «¿Dónde juegas?».
2. **La pregunta.** Marca Steam, PlayStation y Nintendo Switch y pulsa «Seguir». Sin recargar, quedan esas tres:
   - Steam, desplegado, con lo que trae y «Vincular con Steam»;
   - PlayStation y Switch, plegados.
3. **Switch.** Despliégalo: explica que Nintendo no deja leer tus juegos y pide el código de amigo.
   - Escribe `1234 5678 9012` y pulsa «Añadir».
   - Vuelves a Inicio con el código como `SW-1234-5678-9012`, y el paso queda en verde, «En tu perfil».
4. **Cambiar.** Pulsa «Cambiar», marca también Xbox y guarda. Sale como «Pronto», con el campo del gamertag y sin nombres técnicos.
5. **Tu perfil.** La biblioteca vacía tiene «Traer mis juegos», que abre la misma ventana con tus plataformas.
6. **Con `tester_steam`.** Entra con esa cuenta en el 8001 y abre «Vincular cuentas» en tu perfil.
   - No pregunta nada: ya sabe que juegas en Steam (2 cuentas) y en PlayStation, y las dos salen con su ✓ y plegadas.
   - «Otras formas» guarda el archivo, Epic con un código y tus cuentas de otras plataformas.
7. **Estrecha la ventana del navegador.** Las plataformas pasan a ir de dos en dos, con Switch a lo ancho.
8. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 14/11/2026 · Publicaciones: spoiler por imagen, pestaña del perfil, sección en la ficha y Guardados (fusionado con main, pendiente de revisión)

**Rama:** `publicaciones`, encima de `main` (`b0402ce`), después del commit del repaso de las propuestas. Fusionada con `main` el 21/11/2026: [PR #45](https://github.com/mjovenburgui/NextPlay/pull/45). Pendiente de tu revisión.

**Por qué:** en el repaso de las gordas, a «Publicaciones con imágenes asociadas a un juego» le faltaban cuatro piezas, y me dijiste «Publicaciones».

**Qué cambia para ti:**
- **Spoiler imagen a imagen.** En la caja de publicar, cada imagen elegida lleva su casilla «Spoiler». La que la marca sale borrosa, con su etiqueta, hasta que se pulsa. «Es un spoiler» sigue plegando la publicación entera.
- **Pestaña Publicaciones en el perfil,** con su número: las de esa persona, de 10 en 10, con «Cargar más».
- **Sección Publicaciones en la ficha del juego.** Se carga al llegar a ella, de 5 en 5, con los filtros «Todas» y «Con imágenes». Si no hay ninguna, lo dice.
- **Guardar publicaciones** con el botón del marcador, junto a «Me gusta» y los comentarios.
- **Una página Guardados,** en el menú de Inicio y en el de tu cuenta, por orden de guardado. Solo la ves tú.

**Qué he tocado:**
- `social`:
  - el modelo `SavedPost`, con su migración `social.0011`;
  - las vistas y direcciones nuevas: la pestaña del perfil, la sección de la ficha, guardar y Guardados;
  - el formulario de publicar, con la casilla de cada imagen.
- `accounts/views/perfil.py` y `games/views.py`: la pestaña y la sección.
- Las plantillas:
  - de `social/`: la tarjeta de una publicación, sus botones y las listas;
  - el perfil, la ficha, Inicio y el menú.
- `app.css` y el icono del marcador.
- `docs/pantallas.json`, con la pantalla Guardados, y el PDF de funciones.

**Cómo lo he comprobado:**
- Los tests, sin claves y con claves falsas: 630 en cada modo, todos bien.
- En el navegador, en la copia de revisión:
  - publicar con una imagen marcada como spoiler;
  - la pestaña del perfil;
  - la sección de la ficha, con sus filtros y «Cargar más»;
  - guardar, quitar y Guardados.
- También en el móvil: nada se sale por los lados.

**Qué falta (depende de ti):** revisarlo. Cuando se fusione con `main`, tu base de datos necesitará la migración `social.0011`. La aplicaré yo, con una copia de seguridad antes.

**Cómo comprobarlo tú (guion):** en el servidor de revisión, http://localhost:8001/, con `tester_steam`. Su base de datos es una copia de la tuya, con unas publicaciones de ejemplo de `demo1` y `demo2` sobre Grand Theft Auto V. Ya está en `main`, pero esas publicaciones de ejemplo solo están en la copia: sigue el guion en el 8001.
1. **La ficha.** Abre http://localhost:8001/juegos/grand-theft-auto-v/ y baja hasta «Comunidad», con su número. Desde la Comunidad de cada juego (PR #48), esta sección ya no se llama «Publicaciones»: salen las 3 últimas y «Ver toda la comunidad». La de `demo1` («Por fin he llegado al jefe final…») tiene dos capturas: la segunda está borrosa, con «Spoiler». Púlsala y se ve.
2. **El filtro.** Pulsa «Ver toda la comunidad»: es la pestaña Comunidad del juego, con «Todo», «Hilos», «Preguntas» y «Con imágenes», cada una con su número. Pulsa «Con imágenes»: solo quedan las que llevan capturas.
3. **Guardar.** En las de `demo1` y `demo2` de la ficha, el marcador ya está encendido («Guardada»), porque `tester_steam` las tiene guardadas. En «Todo», guarda una que no lo esté, por ejemplo «Primera hora y ya me tiene enganchado» o la del consejo («Un consejo: no vendáis el equipo…»).
4. **Guardados.** En Inicio, en el menú de la izquierda, pulsa «Guardados». La que acabas de guardar sale la primera.
5. **El perfil.** En http://localhost:8001/u/demo1/?vista=publicaciones está la pestaña «Publicaciones», con su número.
6. **Publicar con un spoiler.** En la caja de publicar de Inicio:
   - elige dos imágenes tuyas;
   - marca «Spoiler» en la segunda;
   - publica.

   En tu perfil, en la pestaña Publicaciones, la segunda sale borrosa.
7. **Si el servidor no responde**, levántalo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/revision-tareas-pendientes-d85f54/manage.py runserver 8001
   ```

---

## 14/11/2026 · Repaso de las propuestas: lo gordo, lo que vería un cliente y 11 nuevas (fusionado con main)

**Rama:** `publicaciones`, encima de `main` (`b0402ce`). Fusionada con `main` el 21/11/2026: [PR #45](https://github.com/mjovenburgui/NextPlay/pull/45). Solo cambia la documentación.

**Por qué:** me pediste revisar las propuestas gordas pendientes y, después, analizar NextPlay desde el punto de vista del cliente.

**Qué cambia para ti:**
- **El PDF de propuestas dice el estado real:** siete propuestas seguían diciendo «sin fusionar» cuando ya estaban en `main`.
- **11 propuestas nuevas**, y el PDF ya tiene 103:
  - «Cuando Steam no da la última partida: que el juego entre en «Jugando» y sus logros se relean»;
  - «Comunidad de cada juego: hilos, preguntas y spoilers según lo que llevas jugado», la que me contaste;
  - las nueve del repaso como cliente: probar con tu perfil de Steam sin crear la cuenta, vincular empezando por «¿Dónde juegas?», precios y horas del país de cada uno, NextPlay instalable en el móvil, el botón «Jugar», la lista de regalos, «¿Algo está mal?» en cada ficha, que la comunidad no parezca vacía, y confirmar el correo y frenar el spam.
- **El orden de revisión** (`propuestas_revision.json`) las tiene cada una en su fase.

**Qué he tocado:** `docs/propuestas.json`, `docs/propuestas_revision.json` y el PDF de propuestas.

**Cómo lo he comprobado:**
- Registré una cuenta nueva en la copia de revisión y recorrí sus pantallas.
- Abrí la portada sin sesión.
- El PDF se genera sin errores.

**Qué falta (depende de ti):** leer las nuevas en el PDF y decirme cuáles no te convencen.

---

## 13/11/2026 · Las cinco ramas, en main y pendientes de revisión

**Ramas:** `playnite-y-csv`, `formularios-que-avisan`, `cabecera-automatica`, `playnite-sync` y `gog-y-epic`. Fusionadas con `main` en ese orden el 13/11/2026: [PR #40](https://github.com/mjovenburgui/NextPlay/pull/40), [#41](https://github.com/mjovenburgui/NextPlay/pull/41), [#42](https://github.com/mjovenburgui/NextPlay/pull/42), [#43](https://github.com/mjovenburgui/NextPlay/pull/43) y [#44](https://github.com/mjovenburgui/NextPlay/pull/44).

**Por qué:** te pregunté qué te salía al probar Epic con tu cuenta y contestaste «ya lo probaré luego, déjalo como pendiente de revisión y fusiónalo con main y déjalo bien». Como las ramas van una encima de otra, `gog-y-epic` no podía entrar sola: entraron las cinco, cada una con su PR.

**Qué cambia para ti:**
- **Todo está en `main`**, y el servidor de `main` (http://localhost:8000/) lo enseña junto, con tu base de datos de verdad.
- **Tu base de datos tiene sus migraciones:** `accounts.0029` a `accounts.0032`, `library.0017` y `library.0018`. Antes de aplicarlas hice una copia de seguridad.
- **La extensión de Playnite, compilada en la carpeta de `main`** (`playnite-extension/dist/NextPlaySync.pext`, que no va en el repositorio), para que «Descarga la extensión» funcione en el 8000.
- **Un estado nuevo en el PDF de propuestas, «pendiente de revisión»** (en morado): lo que ya está hecho y en `main`, pero aún no has probado tú. Va entre las abiertas y las hechas, con su grupo en el panel de marcadores. Lo llevan las cuatro propuestas de estas ramas:
  - «Importar GOG y Epic sin instalar nada»;
  - «Importar Epic, GOG, EA y Battle.net con Playnite, y CSV de otros trackers»;
  - «Cabecera y color automáticos según lo que juegas»;
  - «Formularios que avisan mientras trabajan».
- **Cuando las pruebes**, dime cómo ha ido: las que vayan bien pasan a «hecha», y lo que falle lo arreglo.

**Qué he tocado:**
- `docs/generar_propuestas.py`: el estado nuevo, con su color, su sitio en el orden y su plural en el resumen de la portada. En el índice, el estado se parte en dos líneas si no cabe.
- `docs/propuestas.json`: el estado, la nota y la revisión de esas cuatro propuestas.
- El PDF de propuestas.
- Esta bitácora: la tabla de arriba, cada entrada con su PR y los guiones con el servidor que toca.

**Cómo lo he comprobado:**
- Antes de fusionar, los tests sin claves y con claves falsas: 624 en cada modo, todos bien.
- Después, en tu base de datos, `migrate --check`, sin nada pendiente.
- El servidor de `main` en el navegador: Cuentas vinculadas con las tarjetas de GOG, Epic y Playnite, e Importar desde un archivo.

**Qué falta (depende de ti):** probarlo. Hay dos servidores, y no da igual cuál uses:
- **El de `main`**, http://localhost:8000/, usa tu base de datos de verdad: lo que importes ahí se queda. Es el sitio para tus cuentas de verdad.
- **El de revisión**, http://localhost:8001/, usa una copia de tu base de datos y ya tiene el mismo código que `main`. Es el sitio para los guiones que meten juegos inventados: el CSV de ejemplo y el programa de prueba de Playnite, que trae un Hades inventado.
- Si el de revisión ya no está (vive en la carpeta de esta sesión de Claude y se va con ella), haz esas dos pruebas en el de `main`, pero con `tester`, nunca con `tester_steam`.

**Cómo comprobarlo tú (guion):**
1. **Epic con tu cuenta**, lo primero: es lo único que no he podido probar contra el servicio de verdad. En http://localhost:8000/ con `tester_steam`, el paso 4 del guion de «GOG y Epic Games, sin instalar nada».
2. **GOG con tu perfil**, si es público: los pasos 2 y 3 del mismo guion, también en el 8000.
3. **La extensión dentro de Playnite**, si lo tienes instalado: el paso 3 del guion de «NextPlay Sync». Ya no hay que cambiarle la dirección: trae `http://localhost:8000`, la de `main`.
4. **La cabecera automática y los formularios que avisan:** sus guiones, en el 8000 con `tester_steam`. Lo que cambian se deshace: vuelve a tu cabecera de antes en Editar perfil y borra el borrador de reseña.
5. **Importar desde un archivo:**
   - con tu propio archivo de Playnite, en el 8000 con `tester_steam`;
   - con el CSV de ejemplo, solo en el 8001, porque sus juegos son inventados.
6. **Si un servidor no responde** (la app los para cuando la sesión se queda quieta), levántalo. El de `main`:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/manage.py runserver 8000
   ```

   El de revisión:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/pending-tasks-19995d/manage.py runserver 8001
   ```

---

## 13/11/2026 · GOG y Epic Games, sin instalar nada (fusionado con main, pendiente de revisión)

**Rama:** `gog-y-epic`, encima de `playnite-sync`. Fusionada con `main` el 13/11/2026: [PR #44](https://github.com/mjovenburgui/NextPlay/pull/44). Pendiente de tu revisión.

**Por qué:** me preguntaste si había forma de hacerlo sin instalar nada, o instalando algo solo en el servidor. Lo miré: GOG se puede leer desde el perfil público, y Epic, con un código de inicio de sesión, aunque la propia Epic avisa de que ese código da acceso completo a la cuenta. Te lo expliqué y elegiste «GOG y también Epic».

**Qué cambia para ti:**
- **Dos tarjetas nuevas en Editar perfil › Cuentas vinculadas**, también en el modal «Vincular cuentas» de tu perfil:
  - **GOG**, con la franja morada y la etiqueta «Automático»:
    - escribes tu usuario de GOG o pegas la dirección de tu perfil. Si ya lo tenías en «Otras plataformas», sale escrito;
    - trae tus juegos con los minutos y la última partida que cuenta GOG Galaxy, sin contraseña;
    - desde entonces se vuelve a leer sola cada noche;
    - si una noche tu perfil ya no es público o tu usuario ya no existe, la tarjeta te lo avisa.
  - **Epic Games**, con la franja gris claro y la etiqueta «Experimental»:
    - como PlayStation: inicias sesión en epicgames.com, abres la página que enseña tu código y lo pegas;
    - trae tus juegos con las horas que cuenta su lanzador, sin DLC ni extras;
    - no guarda el código, y la sesión de Epic que abre se cierra al acabar. Por eso no se actualiza sola: cada vez hay que pegar un código nuevo;
    - un aviso en amarillo explica lo que dice Epic de ese código y ofrece Playnite como alternativa.
- **En las dos**, sin marcar «Importar también los juegos que no he abierto nunca», solo entran los que tienen horas, como en Steam. Con Epic es importante, porque regala muchos juegos. Si GOG no tiene horas tuyas (no usas Galaxy), te dice cuántos juegos se han quedado fuera y que marques la casilla.
- **Se importan como lo de Playnite**: por nombre, y en la misma plataforma. Así un juego que llega por las dos vías no suma sus horas dos veces.
- **La primera vez**, si no tenías tu cuenta de GOG o de Epic en «Otras plataformas», se pone sola, para que se vea en tu perfil. Si la quitas, no vuelve.

**Cómo comprobarlo tú (guion):**
1. **En el servidor de `main`** (http://localhost:8000/, con tu base de datos de verdad: lo que importes se queda), entra con `tester_steam` y ve a Editar perfil › Cuentas vinculadas. Detrás de PlayStation están las tarjetas «GOG» y «Epic Games».
2. **GOG:**
   1. escribe tu usuario de GOG (tu perfil tiene que ser público) y pulsa «Vincular e importar». El botón dice «Importando tus juegos…». Con un perfil de 100 juegos jugados tarda unos 45 segundos;
   2. llegas a tu perfil con «GOG (tu usuario): N juegos añadidos…». Si no usas Galaxy, sale además cuántos se han quedado fuera; marca la casilla y vuelve a sincronizar;
   3. prueba con un usuario que no existe: sale «No hay ningún usuario de GOG que se llame…».
3. **La sincronización de una noche de GOG**, a mano. Contesta «tester_steam: 0 añadidos, N actualizados…»:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/manage.py sync_gog --user tester_steam
   ```

4. **Epic:**
   1. en su tarjeta, inicia sesión en epicgames.com con el primer enlace;
   2. abre «esta página de Epic» y copia el código que va detrás de `authorizationCode`. Vale el texto entero;
   3. pégalo enseguida y pulsa «Vincular e importar». Debería salir «Epic Games (tu nombre): N juegos añadidos…», y en tu biblioteca, tus juegos de Epic con horas;
   4. si vuelves a pegar ese mismo código, sale «Epic no ha aceptado el código…», porque solo vale una vez;
   5. **esto yo no lo he podido probar contra Epic** (abajo te cuento por qué). Si sale otra cosa, pásame el mensaje.
5. **Desvincular:** cada tarjeta tiene su «Desvincular». Tus juegos se quedan en la biblioteca.

Si el servidor de `main` no responde, levántalo con:

```bash
C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/manage.py runserver 8000
```

**Qué he tocado:**
- `accounts/gog.py`, nuevo: leer el perfil público página a página e importarlo.
- `accounts/epic.py`, nuevo: el código, la sesión del lanzador, la biblioteca, las horas, el catálogo y el cierre de la sesión.
- `accounts/models.py`: `GOGAccount` y `EpicAccount`, con la migración `accounts.0032`, y `Profile.gog`, `Profile.epic` y `Profile.gog_username`.
- `accounts/views/cuentas_vinculadas.py`: vincular, sincronizar y desvincular cada una; el formulario de Epic no deja el código en los informes de error.
- `accounts/management/commands/sync_gog.py`, nuevo, dentro de `nightly`.
- Las plantillas `_gog.html` y `_epic.html`, en Editar perfil y en el modal, y los textos de «Otras plataformas» y «Desde un archivo». También el panel de administración y `static/css/app.css`.
- `README.md`, `docs/pantallas.json`, la propuesta («Importar GOG y Epic sin instalar nada») y los dos PDF.

**Cómo lo he comprobado:**
- 10 tests nuevos, con GOG y Epic simulados:
  - GOG: todas las páginas sin iniciar sesión; los no jugados; la sesión de juego de una noche; perfil privado o que no existe, con el aviso de la tarjeta; el usuario escrito como dirección; la tarjeta, el formulario y desvincular;
  - Epic: el código cambiado por la sesión con el cliente del lanzador; sin DLC, sin lo de Unreal y sin lo de pruebas; los no jugados; la sesión cerrada aunque falle; un código que no vale; una cuenta que ya es de otro; el código pegado de varias formas; la tarjeta y que el código no se guarda en ningún sitio.
- La batería completa, sin claves y con claves falsas y un proxy muerto: 624 tests en cada pasada, todos bien.
- **GOG contra GOG de verdad:**
  - un perfil público de 550 juegos en 12 páginas;
  - uno privado da «no es público» y uno que no existe, «no existe»;
  - una importación entera en un usuario provisional, que luego borré: 104 juegos jugados, 92 añadidos y 12 sin encontrar, en 43 segundos; la segunda vez, nada nuevo;
  - en el navegador, con `tester`: las dos tarjetas, el usuario de GOG que no existe y el código de Epic mal pegado.
- **Epic, solo simulado.** Quise comprobar en vivo, sin ninguna cuenta, que Epic acepta su cliente y qué forma tiene su catálogo, pero el sistema en el que trabajo bloqueó esa prueba porque usa las credenciales del lanzador de Epic. Está hecho con lo que hacen Legendary y Playnite, que sí funcionan, pero falta tu prueba con tu cuenta.

**Qué falta:**
- Que lo revises y pruebes Epic con tu cuenta. Al fusionar, `migrate` (`accounts.0032`).
- Detalle para producción: con una biblioteca grande, la primera importación tarda (GOG, unos 45 segundos con 100 juegos). En el servidor de desarrollo no pasa nada, pero un servidor de producción puede cortar las peticiones largas. Habría que mandarlo a segundo plano; a Steam y a PlayStation les pasa lo mismo.

---

## 13/11/2026 · NextPlay Sync: lo de Playnite se actualiza solo, cada día y con cada partida (fusionado con main, pendiente de revisión)

**Rama:** `playnite-sync`, encima de `cabecera-automatica`. Fusionada con `main` el 13/11/2026: [PR #43](https://github.com/mjovenburgui/NextPlay/pull/43). Pendiente de tu revisión.

**Por qué:** me preguntaste si lo de los CSV se podía actualizar a diario. Con un archivo, no: es una foto del momento, y el complemento de Playnite no exporta solo. Te propuse una extensión de Playnite propia y me dijiste «Sí, hazla».

**Qué cambia para ti:**
- **Una tarjeta nueva en Editar perfil › Cuentas vinculadas: «Playnite»**, con la etiqueta «Automático» y la franja en cian. También está en el modal «Vincular cuentas» de tu perfil. Con ella:
  - generas tu código personal. Se enseña una sola vez, con un botón para copiarlo; NextPlay solo guarda su huella, como de una contraseña. Si lo pierdes, generas otro y el anterior deja de valer;
  - descargas la extensión, `NextPlaySync.pext`, y ves la dirección de NextPlay que hay que pegar en ella;
  - ves cuándo fue la última sincronización y cuántos juegos trajo, y puedes desvincularla. Los juegos que trajo se quedan.
- **La extensión NextPlay Sync, en Playnite:**
  - manda tu biblioteca entera al abrir Playnite, si hace un día o más de la última vez, y después cada día mientras siga abierto;
  - al cerrar un juego, manda ese juego con su tiempo ya sumado. En NextPlay queda como una sesión de ese día, con su duración real, así que cuenta en el diario, en los retos de horas y en la cabecera «Lo que estoy jugando»;
  - se puede lanzar a mano, desde el menú principal de Playnite › NextPlay › Sincronizar ahora;
  - si algo falla (sin conexión, código que no vale), avisa en la campana de Playnite, y en sus ajustes dice qué pasó la última vez.
- **NextPlay lo importa igual que un archivo:**
  - por tienda, emparejado por nombre;
  - el estado y la nota de Playnite solo en los juegos que entran nuevos;
  - lo de Steam, PlayStation y Xbox se salta, porque se importa desde tu cuenta;
  - los juegos sin tienda (añadidos a mano o emulados) van a «Otras tiendas».

**Cómo comprobarlo tú (guion):**
1. **En el servidor de `main`** (http://localhost:8000/, con tu base de datos de verdad), entra con `tester_steam` y ve a Editar perfil › Cuentas vinculadas › Playnite. Para el paso 4, que manda un juego inventado, usa el de revisión.
2. **Pulsa «Generar el código».** Sale en una caja con «Copiar» y un aviso de que solo se enseña esta vez. Recarga la página: ya no está, y la tarjeta dice «Vinculado».
3. **Si tienes Playnite** (yo no lo he encontrado instalado en tu PC):
   1. pulsa «Descarga la extensión» y abre el archivo: Playnite la instala;
   2. en sus ajustes (Complementos › Ajustes de extensiones › Genéricas › NextPlay Sync), deja la dirección `http://localhost:8000`, que ya viene puesta, y pega el código;
   3. menú principal › NextPlay › Sincronizar ahora. Sale un aviso con lo que se ha traído, y la tarjeta de NextPlay dice cuándo y cuántos juegos;
   4. juega un rato a algo de Epic o GOG y ciérralo. A los 10 segundos, la ficha de ese juego en NextPlay tiene sus horas al día, y tu diario, la partida de hoy.
4. **Sin Playnite**, con el programa de prueba, que usa el mismo código que la extensión. Manda un Hades inventado, así que hazlo en el servidor de revisión (http://localhost:8001/, una copia de tu base de datos), no en el de `main`. Genera allí el código con `tester_steam`, como en el paso 2, y lánzalo desde la carpeta de esta sesión (`C:\Users\joven\Desktop\NextPlay\.claude\worktrees\pending-tasks-19995d`), que es donde está compilado:

   ```bash
   playnite-extension/Prueba/bin/Release/net462/Prueba.exe http://localhost:8001 TU_CODIGO
   ```

   Contesta algo como «BIEN: 1 juego añadido…» y, en tu biblioteca, aparece Hades de Epic (Completado, 4,5 estrellas). Con `partida` al final, Hades sube una hora y tu diario tiene esa sesión hoy.

**Qué he tocado:**
- En NextPlay:
  - `accounts/models.py`: `PlayniteAccount` (el código, del que solo se guarda la huella; migración `accounts.0031`) y `Profile.playnite`;
  - `accounts/playnite.py`, nuevo: qué manda la extensión y cómo se importa;
  - `accounts/views/sincronizar_playnite.py`, nuevo: generar el código, desvincular, descargar la extensión y la dirección `api/playnite/`, que no usa la sesión del navegador sino el código;
  - `accounts/csv_import.py`: `make_item`, la fila que comparten el archivo y la extensión;
  - la tarjeta, `accounts/linking/_playnite.html`, en Editar perfil y en el modal; el panel de administración; `static/css/app.css`.
- La extensión, en `playnite-extension/`:
  - `NextPlaySync/`: el plugin en C#, con el SDK 6.4 de Playnite, que vale para cualquier Playnite 10;
  - `Prueba/`: el programa de prueba;
  - `build.ps1`: la compila y la empaqueta en `dist/NextPlaySync.pext`. Lo compilado no se sube al repositorio;
  - su `README.md`.
- `README.md`, `docs/pantallas.json`, la propuesta y los dos PDF.

**Cómo lo he comprobado:**
- 5 tests nuevos:
  - el código solo se enseña una vez y se guarda su huella;
  - la dirección pide un código válido y una lista de juegos;
  - la biblioteca y después una partida, con su sesión;
  - la tarjeta y desvincular;
  - la descarga.
- La batería completa, sin claves y con claves falsas y un proxy muerto: 614 tests en cada pasada, todos bien.
- La extensión y el programa de prueba compilan sin errores ni avisos con el .NET SDK de tu PC. El `.pext` pesa 11 KB y lleva `extension.yaml` y la `.dll`.
- De punta a punta, en el servidor de revisión con `tester`:
  - el código, generado desde la página;
  - el programa de prueba, mandando la biblioteca: «1 juego añadido», con Portal 2 saltado por ser de Steam;
  - una partida: «1 con horas actualizadas» y una sesión de 60 minutos de hoy en Epic;
  - un código falso: «El código no vale…»;
  - la descarga del `.pext` desde la tarjeta.
- **Sin probar:** dentro de Playnite, porque no está instalado. Lo más dudoso es si, al cerrar un juego, Playnite ya ha sumado su tiempo cuando avisa a la extensión. Por eso espera 10 segundos y vuelve a leer el juego. Si llegara sin sumar, la partida aparecería igualmente con la sincronización del día siguiente.

**Qué falta:**
- Que lo revises y, si usas Playnite, que lo pruebes dentro. Al fusionar, `migrate` (`accounts.0031`).
- Para tenerla en tu PC con `main`, compilarla con `playnite-extension/build.ps1`: lo compilado no va en el repositorio.
- Cuando NextPlay tenga dirección pública, publicarla en la base de datos de complementos de Playnite.

---

## 12/11/2026 · Cabecera y color automáticos según lo que juegas (fusionado con main, pendiente de revisión)

**Rama:** `cabecera-automatica`, encima de `formularios-que-avisan`. Fusionada con `main` el 13/11/2026: [PR #42](https://github.com/mjovenburgui/NextPlay/pull/42). Pendiente de tu revisión.

**Por qué:** es de prioridad alta y del perfil, que es de lo primero que pediste («10000 veces más modificable»). Hasta ahora todo en el perfil era a mano y se quedaba viejo.

**Qué cambia para ti:**
- **Una cabecera nueva en Editar perfil › Apariencia: «Lo que estoy jugando».** Lleva el arte del juego al que estás jugando y cambia sola:
  - el juego es el de «Jugando» con lo último que ha pasado con él: su última partida importada o, si es después, cuándo lo pusiste en «Jugando» desde su ficha. Ponerlo a mano cuenta como jugarlo en ese momento, aunque su última partida importada sea de hace años;
  - si no tienes nada en «Jugando», lo último que has jugado del último mes; si tampoco, se queda la cabecera que tuvieras;
  - la imagen es el mejor arte de IGDB, el mismo que sale en la cabecera de su ficha; si no tiene ninguno, su portada desenfocada, como al elegir un juego a mano.
- **Cuándo cambia:** al sincronizar tus juegos (también la sincronización de cada noche), al pasar un juego a «Jugando» desde su ficha (ese sale enseguida, aunque otro tenga una partida más reciente) y al guardar Editar perfil. Nunca al abrir tu perfil, que así no espera a nadie.
- **Editar perfil te dice qué juego saldría** («Ahora sale Fortnite, lo último que has jugado de lo que tienes en «Jugando»») y el encuadre enseña su imagen.
- **«Sacarlo de la cabecera», en Color del perfil:**
  - el color del perfil sale de la imagen de la cabecera: la tuya subida, la de un juego o la automática;
  - con «Lo que estoy jugando», cambia con cada juego;
  - se aclara y se aviva lo justo para que se lea sobre el fondo oscuro, y nunca coge grises, negros ni blancos. Si la imagen es toda apagada, como el arte de The Witcher 3, coge su tono aunque sea leve (ahí, un azul);
  - si eliges un color a mano, la casilla se quita sola;
  - para quedarte con el color de una imagen y que ya no cambie: márcala, guarda y desmárcala.
- Con `tester`, en el servidor de revisión:
  - al elegirla, la cabecera ha pasado a Fortnite, que tiene en «Jugando» desde la importación de ejemplo, y el color del perfil, del cian a un naranja (#cb7851) sacado de su arte;
  - al poner Cyberpunk 2077 en «Jugando» desde su ficha, la cabecera ha pasado a su arte y el color, a un ámbar (#d48c44), con el texto encima en oscuro porque es un color claro.

**Cómo comprobarlo tú (guion, 5 minutos, en el servidor de `main`, http://localhost:8000/; al acabar, puedes volver a tu cabecera de antes):**
1. **Entra con `tester_steam`** y ve a Editar perfil › Apariencia › Cabecera. Hay una opción nueva, «Lo que estoy jugando». Al elegirla, debajo dice qué juego saldría ahora.
2. **En Color del perfil**, marca «Sacarlo de la cabecera».
3. **Pulsa «Guardar cambios».** En tu perfil, la cabecera es el arte de ese juego y el color de los botones y pestañas sale de ella.
4. **Haz que cambie:** abre la ficha de otro juego de tu biblioteca y ponlo en «Jugando». Vuelve a tu perfil: la cabecera ya es la suya, y el color también.
5. **Elige un color a mano** en Editar perfil: la casilla «Sacarlo de la cabecera» se desmarca sola.
6. **Con una imagen tuya:** elige «Una imagen mía», sube una, marca «Sacarlo de la cabecera» y guarda. El color sale de tu imagen.

**Qué he tocado:**
- `accounts/banner.py`, nuevo:
  - qué juego sale (`playing_game`) y con qué imagen;
  - ponerla al día (`refresh_playing`, `refresh_user`) y la vista previa;
  - el color de la cabecera (`banner_color`, `dominant_color`, con Pillow).
- `accounts/models.py`: `Profile.BannerMode.PLAYING` y `Profile.accent_from_banner` (migración `accounts.0030`); `banner_url` y `banner_blurred` valen también para la automática.
- `library/models.py`: `LibraryEntry.marked_playing_at`, cuándo pusiste un juego en «Jugando» desde su ficha (migración `library.0018`). Lo apunta `set_status` y se vacía si cambia a otro estado.
- `games/media.py`: `best_art`, la mejor imagen de un juego para una cabecera, que ahora comparten la ficha y el perfil.
- Dónde se pone al día:
  - `accounts/matching.py`, al importar, y `accounts/csv_import.py` otra vez al final, ya con los estados del archivo: un juego que Playnite da por terminado no se queda de cabecera;
  - `library/views/ficha_del_juego.py`, al cambiar el estado;
  - `accounts/forms.py`, al guardar y en la vista previa.
- `accounts/views/editar_perfil.py` y `templates/accounts/edit_profile.html`: la opción, el juego que saldría, su encuadre y la casilla del color.
- Tests, `docs/pantallas.json`, la propuesta (hecha) y los dos PDF.
- De paso, en Importar desde un archivo: «Se importará 1 juego», en singular (decía «Se importarán 1 juego»).

**Cómo lo he comprobado:**
- 7 tests nuevos:
  - qué juego sale, también el que acabas de poner en «Jugando»;
  - el juego con su imagen, su encuadre y su color, y que con otra cabecera no se toca;
  - un juego sin arte sale con su portada desenfocada;
  - el cambio de estado y la importación la mueven;
  - el color: sin grises, aclarado para leerse, y una sola petición a IGDB por imagen;
  - Editar perfil la ofrece, la guarda y la enseña en la vista previa.
- En el servidor de revisión, con `tester`:
  - elegida la cabecera y la casilla del color, guardado: la cabecera es el arte de Fortnite, que IGDB ha mandado al guardar, y el color, #cb7851;
  - la prueba sacó dos fallos, ya arreglados:
    - **The Witcher 3 puesto en «Jugando» desde su ficha** salía en la cabecera, pero al guardar Editar perfil volvía Fortnite: su partida importada era más antigua y ponerlo a mano no contaba. Para eso está ahora `marked_playing_at`. Repetido con Cyberpunk 2077: se queda.
    - **El color de The Witcher 3** no cambiaba: su arte es casi todo gris y negro y no encontraba ningún color vivo, así que se quedaba el anterior. Ahora coge el tono más presente aunque sea leve: un azul (#599dc0).
  - una importación de un CSV de Playnite en inglés («Time Played», «Last Played» con PM, «Beaten», «User Score»): se reconoce todo solo y se importa pulsando el botón nuevo que gira.
- La batería completa, sin claves y con claves falsas y un proxy muerto: 609 tests en cada pasada, todos bien.

**Qué falta:**
- Que lo revises. Al fusionar, tu base de datos necesita `migrate` (`accounts.0030` y `library.0018`).
- Lo que la propuesta deja para más adelante: un escaparate que cambie solo («Este mes he jugado a…»), una vitrina de logros elegidos y un aspecto guardado para cada juego.

---

## 12/11/2026 · Formularios que avisan mientras trabajan (fusionado con main, pendiente de revisión)

**Rama:** `formularios-que-avisan`, encima de `playnite-y-csv`. Fusionada con `main` el 13/11/2026: [PR #41](https://github.com/mjovenburgui/NextPlay/pull/41). Pendiente de tu revisión.

**Por qué esta y no «Tareas en segundo plano»**, que era la siguiente que apunté ayer:
- Las tareas en segundo plano solo se notan con un proceso aparte que las ejecute, y eso se decide al desplegar. La propuesta ya dice que no corre prisa mientras NextPlay esté en local.
- Lo que sí se nota ya es su otra mitad: que una importación larga diga que está trabajando y no se envíe dos veces. PlayStation y Xbox se van a quedar siempre en la petición, porque el código de Sony no se puede guardar en una cola.
- «Nintendo Switch con capturas» necesita 10 capturas tuyas de la app para probar la lectura antes de construir nada: la dejo para cuando me las pases.

**Plan:**
- [x] Un script en `base.html`: al enviar un formulario normal (no los de HTMX), el botón pulsado gira y dice lo que está pasando; los botones se desactivan justo después, cuando el navegador ya ha recogido cuál se pulsó, para que «Guardar borrador» no publique la reseña. Al volver atrás, todo vuelve a su sitio.
- [x] `data-busy` en los botones lentos: Steam, PlayStation, Xbox, importar un archivo, Publicar, Guardar cambios, reseñas, listas, tier lists, retos y crear la cuenta.
- [x] Tests, comprobarlo en el servidor de revisión (sobre todo el borrador de una reseña), propuesta, PDF y esta bitácora.

**Qué cambia para ti:**
- **Al pulsar un botón que recarga la página, se nota que está trabajando:** el botón gira y dice lo que hace. Por ejemplo, «Importando tus juegos…» en Steam y PlayStation, «Guardando…» en Editar perfil, «Publicando…» en una reseña o una publicación y «Creando…» en una lista, una tier list o un reto. Los demás botones del formulario se apagan.
- **Ya no se envía dos veces** aunque toques otra vez mientras espera: antes, una publicación con imágenes o una importación se podían duplicar.
- **Si vuelves atrás con el navegador**, el formulario está como lo dejaste, sin el botón girando para siempre.
- **Los botones desactivados se ven apagados**, como «Importar 0 juegos» en la importación desde un archivo. Antes parecían activos.
- Lo que va por HTMX (me gusta, estados, comentarios…) ya tenía su aviso y no cambia.

**Cómo comprobarlo tú (guion, 3 minutos, en el servidor de `main`, http://localhost:8000/; el borrador de reseña del paso 3, bórralo al acabar):**
1. **Editar perfil:** cambia cualquier cosa y pulsa «Guardar cambios». Durante un instante, el botón gira y dice «Guardando…». En tu PC va muy rápido; se ve mejor en lo lento.
2. **Lo lento:** en Cuentas vinculadas, pulsa «Sincronizar juegos» de Steam con `tester_steam`. Mientras trae tus juegos, el botón dice «Importando tus juegos…» y no se puede volver a pulsar.
3. **La trampa que había:** escribe una reseña y pulsa «Guardar borrador». Tiene que salir «Borrador guardado. Solo lo ves tú.», no publicarse.
4. **Volver atrás:** envía cualquier formulario y, en cuanto cargue la página siguiente, pulsa Atrás en el navegador. El botón ya no gira y se puede pulsar.

**Qué he tocado:**
- `templates/base.html`: el script, junto a los demás de todas las páginas. No va en la vista previa del perfil, como los otros.
- `static/css/app.css`: el giro (`.is-busy`, que se queda quieto si el sistema pide menos movimiento) y los botones desactivados.
- `data-busy` en `accounts/linking/_steam.html`, `_psn.html` y `_xbox.html`, `accounts/edit_profile.html`, `accounts/import_file.html`, `social/_composer.html`, `library/review_form.html`, `lists/form.html`, `edit.html` y `tier_form.html`, `challenges/form.html` y `edit.html`, `registration/signup.html` y `password_reset_form.html`.
- `accounts/import_file.html` ya no lleva su propio aviso al importar: usa el de todas.
- `config/tests.py`, la propuesta (hecha) y los dos PDF.

**Cómo lo he comprobado:**
- 2 tests nuevos: el script va en todas las páginas salvo en la vista previa del perfil, y los botones lentos llevan su `data-busy`.
- La batería completa, en las dos variantes. La primera vez fallaron 4 tests: el comentario del script nombraba pantallas («Editar perfil», «Nueva lista»…) y, como los comentarios de JavaScript salen en el HTML de todas las páginas, esas palabras aparecían donde no debían. Ahora el comentario no nombra ninguna, y pasan los 602 tests, sin claves y con claves falsas y un proxy muerto.
- En el servidor de revisión, con `tester`:
  - en Editar perfil, al enviar: «Guardando…», el giro, `aria-busy`, los botones apagados justo después y un segundo envío cancelado; al simular la vuelta atrás, todo vuelve a como estaba;
  - una reseña guardada con «Guardar borrador» se ha quedado en borrador, sin horas verificadas porque Battlefield 2042 solo tenía las del archivo. Después la he borrado.

**Qué falta:**
- Que lo revises.
- Lo que la propuesta deja para más adelante: evitar duplicados también en el servidor (un token de un solo uso en Publicar) y el progreso de verdad en las importaciones, que llega con las tareas en segundo plano.

---

## 12/11/2026 · Importar desde un archivo: Playnite (Epic, GOG, EA, Ubisoft, Battle.net, Amazon) y CSV de otros trackers (fusionado con main, pendiente de revisión)

**Rama:** `playnite-y-csv`, encima de `main`. Fusionada con `main` el 13/11/2026: [PR #40](https://github.com/mjovenburgui/NextPlay/pull/40). Pendiente de tu revisión.

**Por qué:** me dijiste «sigue con lo que haya pendiente». Lo pendiente era esto: el 11/11 se quedó a medias por el límite de uso y, tal cual, entró en `main` esa noche con el resto de ramas.

**Antes de nada, tu base de datos:** con esas ramas en `main`, a tu base de datos le faltaban seis migraciones (`accounts.0026` a `0028`, `library.0015` y `0016` y `social.0010`), y el servidor de `main` habría fallado al abrir casi cualquier página. Se las he aplicado. Antes hice una copia de seguridad, por si quieres volver atrás: `C:\Users\joven\AppData\Local\Temp\claude\d396e005d3d5d5ae\fd38f2ed-e13e-4d47-86a7-7223ea21c063\scratchpad\db-antes-de-migrar-2026-11-12.sqlite3`.

**Qué cambia para ti:**
- **Una tarjeta nueva en Editar perfil › Cuentas vinculadas: «Desde un archivo»**, con la franja dorada, y lo mismo en el modal «Vincular cuentas» de tu perfil. Lleva a la pantalla nueva, **Importar desde un archivo** (`/cuenta/importar-archivo/`).
- **Sirve para las tiendas sin API.** Subes el CSV que exporta Playnite con su complemento Library Exporter Advanced y te traes los juegos y las horas de Epic, GOG, EA, Ubisoft, Battle.net y Amazon. La página explica cómo sacarlo.
  - **Ojo (corregido por la tarde):** el complemento trae sin marcar el tiempo jugado, la última partida, el estado y la nota, y la página decía «deja marcados». Ahora dice que hay que marcarlos; sin ellos, el archivo llega sin horas.
  - No exporta solo: para que se actualice cada día haría falta una extensión de Playnite propia. Está apuntado en la propuesta, con cómo la haría.
- **Las columnas de Playnite se eligen solas**, lo tengas en castellano o en inglés: nombre, tienda, tiempo jugado, última partida, estado y nota. Lo he sacado del código del complemento. Las cabeceras salen en el idioma de Playnite, el tiempo va en segundos, las fechas con el formato de Windows (día o mes delante: se adivina) y la nota sobre 100.
- **Vale también el CSV de cualquier otro tracker.** Eliges qué columna es cada cosa, en qué viene el tiempo (horas, minutos, segundos o 12:30:00) y sobre cuánto va la nota.
- **Antes de importar ves cómo queda:**
  - las 10 primeras filas tal como se van a leer;
  - cuántos juegos van a cada tienda;
  - cuántas filas no se importan y por qué;
  - la tabla se recarga sola al cambiar cualquier desplegable.
- **Lo de Steam, PlayStation y Xbox se salta**, porque se importa desde su cuenta y contaría dos veces. Las filas sin tienda se saltan, salvo que elijas una para ellas.
- **Cada tienda es una plataforma más**, con su logo en las portadas del perfil, en «Tus horas» de la ficha y en «Horas por plataforma» de Estadísticas.
- **Lo que no se encuentra en el catálogo** va a Juegos importados, con la píldora de su tienda, como lo de PlayStation.
- **El estado y la nota del archivo solo se ponen en los juegos que entran nuevos.** Lo que ya tenías se queda como lo dejaste, con las horas de la tienda sumadas.
  - Un juego completado lleva como fecha su última partida, nunca la de hoy, para que no cuente en un reto que no le toca.
  - Un juego sin horas entra como Pendiente, porque Playnite lista también los que nunca has abierto.
- **Las horas de un archivo no son verificadas.** Cuentan en tu biblioteca, tus estadísticas y tus retos, pero no salen en el sello de horas de tus reseñas ni en la media «con horas jugadas» de la ficha: un archivo se puede retocar a mano.
- **Un detalle de paso:** el aviso de juegos sin encontrar ya habla en singular cuando es uno («1 no se encontró en el catálogo: emparéjalo a mano si es un juego»). Antes decía «1 no se encontraron». Vale para todas las importaciones.

**Cómo comprobarlo tú (guion, unos 10 minutos):**
1. **Abre el servidor de revisión:** http://localhost:8001/. Tiene el mismo código que `main` y una copia de tu base de datos, así que lo que hagas ahí no toca la de verdad. Este guion importa juegos inventados: no lo sigas en el servidor de `main` (http://localhost:8000/) con `tester_steam`. Tu propio archivo de Playnite, en cambio, súbelo en el de `main`. Si no responde (la app lo para cuando la sesión se queda quieta), arráncalo así y vuelve a abrirlo:

   ```bash
   C:/Users/joven/Desktop/NextPlay/.venv/Scripts/python.exe C:/Users/joven/Desktop/NextPlay/.claude/worktrees/pending-tasks-19995d/manage.py runserver 8001
   ```
2. **Entra con `tester_steam`**, tu cuenta con tus datos de verdad. Yo lo he probado con `tester` para dejarte la tuya sin tocar.
3. **Ve a Editar perfil › Cuentas vinculadas.** Debajo de «Otras plataformas» está «Desde un archivo». Pulsa «Importar un archivo».
4. **Sube un archivo:**
   - el de ejemplo que he dejado en la rama: `C:\Users\joven\Desktop\NextPlay\.claude\worktrees\pending-tasks-19995d\docs\ejemplos\playnite-ejemplo.csv`, con 14 juegos en el formato de Playnite en castellano;
   - o, si usas Playnite, el tuyo, con los pasos que da la página. Es lo que más me interesa que pruebes: yo no he podido ver un archivo real.
5. **Mira la vista previa** (con el de ejemplo):
   - las seis columnas ya elegidas y «En segundos (Playnite)» en el tiempo;
   - «Se importarán 12 juegos», repartidos así: Epic Games 4, GOG 3, Battle.net 2, y EA app, Ubisoft Connect y Amazon Games 1 cada una;
   - «No se importan: Steam: se importa desde tu cuenta (1) · Sin tienda: elige una para estas filas (1)»;
   - cambia «Filas sin tienda» a «Otras tiendas»: la página se recarga sola y Super Mario Odyssey pasa a contar (13).
6. **Pulsa «Importar 13 juegos».** Vuelves a tu perfil con el resumen, más o menos «… juegos añadidos, … con horas actualizadas y 1 fila sin importar. 1 no se encontró en el catálogo…». A `tester` le salieron 7 añadidos y 5 actualizados.
7. **Comprueba con `tester_steam`:**
   - **The Witcher 3** (lo tienes como Jugado, con 5 estrellas y 131 h: 70 de Steam y 61 de PlayStation): sigue Jugado y con tus 5 estrellas. En «Tus horas» de su ficha sale una fila más, la de GOG, con 100 h y su logo, y el total sube a unas 231 h.
   - **Diablo IV** (Jugando, 80 h): suma 70 h de Battle.net.
   - **Assassin's Creed Valhalla** (Pendiente, sin horas): pasa a Jugado con 30 h de Ubisoft. Es la regla de siempre: un Pendiente con horas pasa a Jugado.
   - **Battlefield 2042** (no lo tienes): entra como Abandonado, con 2 estrellas y 7,5 h de EA app.
   - **Disco Elysium**: entra como Pendiente, sin horas.
   - **Alan Wake 2 y Overwatch 2**: no están en tu catálogo, así que se buscan en IGDB. Con `tester`, Alan Wake 2 salió como «Alan Wake II»: Completado, 5 estrellas y completado el 28/12/2024, la fecha de su última partida. Overwatch 2 se emparejó con «Overwatch», porque en IGDB es otro nombre del mismo juego. Si no te parece bien, se corrige desde su ficha con «¿No es este el juego que jugaste?».
   - **Juegos importados**: «Juego Inventado de Prueba», con la píldora de Epic Games, para emparejarlo a mano o ocultarlo.
   - **Perfil › Estadísticas**: en «Horas por plataforma» salen ya GOG, Epic Games, Battle.net y las demás.
   - **Inicio**: en tu actividad, «importó … juegos de Epic Games» y una entrada por cada tienda con juegos nuevos.
8. **Las horas no verificadas:** escribe una reseña de Battlefield 2042, que solo tiene horas del archivo. No sale el sello de horas verificadas. En una de The Witcher 3 sí, pero con sus 131 h de Steam y PlayStation, sin las 100 de GOG.
9. **Si quieres repetir la prueba desde cero**, dímelo y vuelvo a copiar tu base de datos en la de revisión.

**Qué he tocado:**
- `accounts/csv_import.py` (terminado):
  - leer el CSV: UTF-8 o Latin-1, coma, punto y coma o tabulador, sin las columnas larguísimas como la descripción;
  - adivinar las columnas, la unidad del tiempo, la escala de la nota y si las fechas llevan el mes delante;
  - interpretar cada fila e importarla por tienda.
- `accounts/views/importar_archivo.py` (terminada) y su dirección en `accounts/urls.py`.
- Plantillas: la nueva `accounts/import_file.html`, la nueva `accounts/linking/_file.html` (la tarjeta), `edit_profile.html`, `linking/_dialog.html`, `linking/_platforms.html`, `imported_titles.html` y los logos de las tiendas nuevas en `library/_platform_symbols.html`.
- `accounts/matching.py`: `OPENED_ONLY`. Solo PlayStation y Xbox dan únicamente los juegos abiertos alguna vez; un archivo trae también los nunca jugados. Lo usan también `admin.py`, `games/editions.py` y `rematch_titles`, que ahora busca también los títulos de los archivos.
- `accounts/views/cuentas_vinculadas.py` (el aviso en singular) y `juegos_importados.py` (docstrings).
- Las migraciones `accounts.0029` y `library.0017`. Solo cambian las opciones de plataforma y no tocan las tablas.
- `static/css/app.css`: la página, la tarjeta y las píldoras de cada tienda.
- `docs/ejemplos/playnite-ejemplo.csv`, nuevo; `README.md`, `docs/pantallas.json`, la propuesta (en curso) y los dos PDF.

**Cómo lo he comprobado:**
- 7 tests nuevos:
  - el CSV de Playnite en castellano y en inglés y el de otro tracker con punto y coma y Latin-1;
  - las unidades del tiempo, los estados y las tiendas;
  - las fechas con el día o el mes delante;
  - la importación completa: lo nuevo, lo que ya tenías, lo que no se encuentra y la sesión al volver a importar;
  - que las horas de un archivo no son verificadas;
  - la página paso a paso;
  - los enlaces desde Cuentas vinculadas y el perfil.
- La batería completa, sin claves y con claves falsas y un proxy muerto: 600 tests en cada pasada, todos bien.
- En el servidor de revisión, con `tester`:
  - he subido el CSV de ejemplo, cambiado la tienda de las filas sin tienda e importado;
  - he mirado la ficha de The Witcher 3, Juegos importados, el perfil con los logos nuevos y Estadísticas;
  - a 375 px la página no se sale por los lados y la tabla se desliza dentro de su caja;
  - sin errores en la consola ni en el servidor.

**Qué falta:**
- Que lo revises y lo pruebes con un archivo real de Playnite. Al fusionar, `migrate` (las dos migraciones nuevas, que no tocan nada).
- Lo que sigue en la propuesta: una extensión propia de Playnite que sincronice sola, exportar tu biblioteca en el mismo CSV y plantillas por tracker. Y, con bibliotecas muy grandes, llevar la importación a segundo plano, que es la siguiente propuesta de la lista.

---

## 11/11/2026 · Qué jugar después

**Rama:** `que-jugar-despues`, encima de `estadisticas-y-resumen`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** era la siguiente de la lista. Es lo que da nombre a NextPlay, y tu pendiente tiene más de cien juegos.

**Qué cambia para ti:**
- **Pantalla nueva, «Qué jugar después»**, en el menú de Inicio y en la pestaña Pendiente de tu perfil:
  - «De tu pendiente»: por cuál empezar;
  - «Para descubrir»: del catálogo, sin lo que ya tienes ni lo que está en Lo quiero.
- **Cada juego dice por qué**: «Parecido a Dying Light, al que has jugado 112 h» si sale entre los juegos parecidos de IGDB de los tuyos que más pesan, o «Como Destiny 2: aventura y disparos» si comparte con ellos géneros y temas.
- **Tus gustos salen de cómo juegas**, porque notas casi no hay:
  - tus horas respecto a lo que dura cada juego (40 h en uno de 10 h dicen más que en uno de 100 h);
  - tu nota, si la hay;
  - medio punto más si lo terminaste y uno menos si lo dejaste.
- **En tandas de seis**, con «Ver otros». De un mismo juego tuyo solo salen dos parecidos seguidos, para que haya variedad.
- **«No me interesa»** lo quita para siempre.
- Con `tester_steam`, lo que más pesa es Final Fantasy XVI, The Witcher 3 y Apex Legends. Te propone, por ejemplo, State of Decay, Halo Infinite y Saints Row IV, y de tu pendiente, Ark y Final Fantasy XV. Tarda medio segundo.

**Qué he tocado:**
- `library/taste.py`, nuevo: el perfil de gustos, el porqué y las recomendaciones.
- `library/views/que_jugar_despues.py`, nuevo, con sus direcciones en `library/urls.py`.
- `Profile.not_interested` (migración `accounts.0028`).
- Las plantillas nuevas `library/next.html` y `_next_card.html`, el menú de `games/home.html` y la pestaña Pendiente de `profile.html`.
- `static/css/app.css` y `docs/pantallas.json`, con la pantalla nueva.

**Cómo lo he comprobado:**
- 2 tests nuevos: el peso de cada juego y las recomendaciones con su porqué, la variedad y «No me interesa».
- La batería completa en las dos variantes.
- Capturas y tiempos en la copia con `tester_steam`.

**Qué falta:**
- Que lo revises. Al fusionar, tu base de datos necesita `migrate` (`accounts.0028`).
- «¿Y ahora?» al completar un juego, y el filtrado colaborativo cuando haya más gente.

---

## 11/11/2026 · Estadísticas del perfil y resumen del año

**Rama:** `estadisticas-y-resumen`, encima de `horas-por-plataforma`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** era la siguiente de la lista y se apoya en lo de antes: las horas totales, el diario y los logros con fecha.

**Qué cambia para ti:**
- **Pestaña Estadísticas en el perfil:**
  - arriba, las cifras: juegos, horas, completados, nota media, reseñas, logros, platinos y juegos al 100 %, con enlaces al resumen de cada año que tiene algo;
  - en barras, las horas por plataforma, cómo está tu biblioteca, los géneros por horas, las notas que pones, de qué época son tus juegos y cuántos jugaste y completaste cada año;
  - lo más jugado.
  - Con `tester_steam`: 13.324 h, 2612 logros y años de 2016 a 2026.
- **Resumen del año** (`/u/tester_steam/resumen/2025/`, pantalla nueva):
  - los juegos que jugaste y terminaste, las horas en sesiones, a lo que más jugaste (por sesiones o, si ese año no hay, por logros), el mes con más actividad, tus géneros, tu logro más raro y tus reseñas;
  - al lado, una imagen vertical para compartir o descargar, con el color de tu perfil.
  - Tu 2025: 62 juegos y 686 logros; a lo que más jugaste, Warframe, Dead by Daylight y Yakuza: Like a Dragon.
- Respeta el perfil privado: los demás reciben un 404.

**Qué he tocado:**
- `library/stats.py`, nuevo: las estadísticas, el resumen del año y la imagen. La imagen usa la DejaVu del servidor, o Segoe o Arial en Windows; sin ninguna, quita las tildes para que no salgan cuadros.
- `accounts/views/resumen_anual.py`, nuevo, con sus dos direcciones en `accounts/urls.py`, y `accounts/views/perfil.py` (la pestaña).
- Las plantillas nuevas `accounts/_stats.html`, `_stat_bars.html` y `year_summary.html`, y `profile.html`.
- `static/css/app.css` y `docs/pantallas.json`, con la pantalla nueva.

**Cómo lo he comprobado:**
- 2 tests nuevos: las cifras y las barras, y el resumen con su imagen, su letra de reserva, los años sin sentido y el perfil privado.
- La batería completa en las dos variantes.
- Capturas en la copia con `tester_steam`.

**Qué falta:**
- Que lo revises.
- Dejar ocultar cifras concretas y compartir la imagen sin descargarla. Esto último va con «Vistas previas al compartir».

---

## 11/11/2026 · Horas por plataforma sin una columna por tienda

**Rama:** `horas-por-plataforma`, encima de `logros-fase-2`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** es la base de lo que viene después: importar Playnite (Epic, GOG, EA, Battle.net…) y Nintendo sin añadir dos columnas por tienda cada vez.

**Qué cambia para ti:** a la vista, nada; es por dentro.
- Cada juego de la biblioteca guarda sus horas totales y su última partida de cualquier plataforma en la base de datos, con un índice. La migración `library.0016` las rellena: en la copia, 403 juegos y 13.324 h de `tester_steam`.
- Las horas de una plataforma nueva van en un campo aparte, `extra_hours`. Todo lo que leía las tres columnas de Steam, PlayStation y Xbox pasa ahora por un mismo sitio: el perfil, la ficha, las plantillas de tier lists, el repaso, el diario, el feed y la media «con horas jugadas».
- Las tres columnas se quedan de momento. Quitarlas es un paso aparte.

**Qué he tocado:**
- `library/models.py`: `extra_hours`, `total_minutes` y `last_played`, y los métodos `minutes_on`, `last_played_on`, `set_platform` y `refresh_totals`, que llama `save`.
- La migración `library.0016`, que rellena los totales de lo que ya había.
- Los que leían las columnas: `accounts/matching.py`, `games/models.py` (la media «con horas jugadas»), `games/editions.py`, `social/activity.py`, `accounts/views/perfil.py`, `library/backlog.py`, `library/diary.py` y `lists/presets.py`.

**Cómo lo he comprobado:**
- 2 tests nuevos: los totales al día y una plataforma inventada que funciona sin tocar nada más, también al importarla.
- La batería completa en las dos variantes.
- La migración aplicada a la copia de tu base de datos.

**Qué falta:**
- Que lo revises. Al fusionar, tu base de datos necesita `migrate` (`library.0016`).
- Pasar Steam, PlayStation y Xbox también al campo genérico y quitar sus seis columnas, cuando no las lea nada.

---

## 11/11/2026 · Logros, fase 2: trofeos de PlayStation uno a uno, logros en el feed y el año pasado

**Rama:** `logros-fase-2`, encima de `gente-que-sigues`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** me dijiste «ahora sigue con las demás», y la siguiente de la lista era «Logros uno a uno», que tenía hecha solo la fase de Steam.

**Qué cambia para ti:**
- **Trofeos de PlayStation uno a uno.** Al sincronizar PlayStation, de cada lista de trofeos que ha cambiado (o que nunca se había leído así) se piden sus trofeos en castellano y cuáles tienes, con su fecha y lo raros que son. Se guardan igual que los logros de Steam. En la ficha, cada plataforma despliega los suyos: «Ver tus trofeos de PlayStation», con «Tu trofeo más raro».
- **Logros en el feed**, solo los que merecen salir y son de la última semana: «consiguió todos los logros de Hades en Steam», «consiguió el platino de…» o «consiguió un logro rarísimo en…», con los rarísimos nombrados (menos del 5 % de los jugadores). Los ocultos salen como «Un logro oculto», para no destripar nada. Una primera importación, que trae años de logros, no llena el feed.
- **«Jugados en 2025»** en Nueva tier list, además de la del año en curso. Cuenta tus últimas partidas, tus sesiones y los días en que conseguiste logros, así que entran los juegos que volviste a jugar después. Con `tester_steam` salen 62 juegos. La del año en curso también cuenta ya los logros.

**Qué he tocado:**
- `accounts/psn.py`: `trophy_details` y `read_trophies`. `save_trophies` dice qué títulos hay que leer.
- `accounts/achievements.py`: `save_unlocked` devuelve los recién conseguidos y `detail` elige la plataforma.
- `accounts/steam.py`: al leer los logros, pasa a la actividad lo que merece salir.
- `social/activity.py` (`achievements_read`) y `social/models.py` (`Activity.Kind.TROPHY` y `trophy_verb`). Migración `social.0010`.
- `lists/presets.py`: los logros en «Jugados en» y la plantilla del año pasado.
- `accounts/views/ficha_del_juego.py` y las plantillas `_achievements.html`, `_achievement_card.html` y `social/_activity.html`.

**Cómo lo he comprobado:**
- 3 tests nuevos:
  - los trofeos uno a uno con las respuestas de Sony simuladas, que no se vuelven a pedir sin cambios;
  - lo que sale y lo que no en el feed;
  - el año pasado con un logro.
- La batería completa en las dos variantes.

**Qué falta:**
- **Probar los trofeos con tu cuenta.** Necesita tu NPSSO, como cada sincronización de PlayStation: es lo primero que conviene mirar al revisarlo.
- Xbox uno a uno, cuando se pueda probar Xbox de verdad.

---

## 11/11/2026 · La gente que sigues, en la ficha y en los perfiles

**Rama:** `gente-que-sigues`, encima de `diario-de-partidas`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** era la dos de tu «ve haciendo la uno y la dos». Seguir a alguien solo servía para el feed; ahora su opinión sale justo donde decides qué jugar.

**Qué cambia para ti:**
- **En la ficha de un juego**, debajo de «Notas», un recuadro «Gente que sigues»: quién lo tiene, en qué estado, con qué nota y cuántas horas importadas, un enlace a su reseña y la media de sus notas. Con `tester_steam` en la copia, demo1 sale en la de The Witcher 3.
- **Las reseñas de la gente que sigues van delante** de las demás, con la etiqueta «Siguiendo», tanto en «Recientes» como en «Más gustadas».
- **En el perfil de otro**, una pestaña nueva, «En común»:
  - los juegos que tenéis los dos, con las horas y la nota de cada uno;
  - una frase que dice con qué se compara: con 5 o más juegos valorados por los dos, cuánto se parecen vuestras notas («de media os separan 0,8 estrellas»); si no, los juegos en común y si os van los mismos géneros, que salen como etiquetas;
  - el juego en el que más discrepáis, si vuestras notas se separan dos estrellas o más.
  - No sale ni en tu propio perfil ni sin sesión.
- **En Inicio**, «A quién seguir» en la columna derecha: gente con tus mismos juegos a la que aún no sigues. Si no sigues a nadie, el feed ya te la propone y la columna no la repite.
- **Un aviso nuevo**: cuando alguien a quien sigues reseña un juego que tienes en «Lo quiero» o en tu pendiente («Laura ha reseñado Hades, que tienes en «Lo quiero»»). Se apaga en Editar perfil › Avisos, en «Reseñas de la gente que sigues». Llega una vez por persona y reseña. Si el perfil del autor es privado, no llega a nadie.
- De un perfil privado no sale nada en ninguno de estos sitios.
- **Y en el diario:** en el móvil, el calendario del año en curso empieza por el final, que es lo último jugado.

**Qué he tocado:**
- `social/affinity.py`, nuevo: la gente que sigues en un juego, lo que tenéis en común, la frase de compatibilidad y el aviso.
- `games/views.py`, `templates/games/detail.html` y el nuevo `templates/games/_friends.html`: el recuadro de la ficha.
- `library/views/ficha_del_juego.py` y `templates/library/_review.html`: las reseñas de la gente que sigues delante.
- `accounts/views/perfil.py`, `templates/accounts/profile.html` y el nuevo `templates/social/_in_common.html`: la pestaña En común.
- `templates/games/home.html`: «A quién seguir».
- `accounts/models.py` y `accounts/notices.py`: el tipo de aviso, su regla y su grupo (migración `accounts.0027`). `library/views/escribir_resena.py` lo lanza al publicar.
- `library/diary.py` y `templates/library/_diary.html`: el calendario del año en curso empieza por el final.
- `static/css/app.css`, `docs/pantallas.json`, la propuesta y los dos PDF.

**Cómo lo he comprobado:**
- 6 tests nuevos: el recuadro y quién sale en él, el orden de las reseñas, En común con notas y sin ellas, el aviso y «A quién seguir».
- La batería completa, sin claves y con claves falsas y un proxy muerto: 584 tests en cada pasada, todos bien.
- Capturas en la copia con `tester_steam`: la ficha de The Witcher 3, En común con demo1 e Inicio.

**Qué falta:**
- Que lo revises. Al fusionar, tu base de datos necesita `migrate` (`accounts.0027`).
- Cuando existan los bloqueos, respetarlos aquí también, y ordenar «A quién seguir» por las notas cuando haya más.

---

## 11/11/2026 · Diario de partidas: lo que juegas y cuándo, sin apuntar nada

**Rama:** `diario-de-partidas`, encima de `sesiones-segunda-cuenta`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** me pediste «ve haciendo la uno y la dos», y la uno era «Diario de partidas que se escribe solo», la más gorda del núcleo.

**Qué cambia para ti:**
- **Pestaña Diario en el perfil:**
  - arriba, tu última partida: el juego, el día y la hora, la plataforma y lo que jugaste ese día si hay sesión;
  - el calendario del año, una casilla por día: el tono, en el color del perfil, dice cuánto jugaste, y en dorado salen los días en que conseguiste algún logro, aunque no haya sesión;
  - el año se cambia arriba, con todos los que tienen algo;
  - las cifras del año: horas en sesiones, días con partida o logro, la racha más larga y lo que más has jugado;
  - las últimas sesiones, con su día exacto o «entre el 1 y el 4 nov» si vienen de una sincronización tardía.
- **Con tus datos**, en la copia: 167 días con algo en 2026 aunque solo haya 10 sesiones, gracias a los logros, y años desde 2022.
- **En la ficha**, debajo de tus horas: «Primer logro el 25 oct 2026 · 2 sesiones, la última el 31 oct (5 h 47 min, aproximado) · Tu diario». Con PlayStation dice «Empezado el …», porque PlayStation da la primera partida.
- **Privacidad:** un interruptor nuevo en Editar perfil, «Diario de partidas visible». Apagado, la pestaña solo la ves tú.
- **Repasar la biblioteca** pregunta también por los juegos en «Jugando» cuya última partida importada es de hace más de un mes, si no los has tocado desde entonces. Antes hacían falta seis meses sin tocarlos. Es lo que la propuesta llamaba «estados sugeridos», pero en el repaso, que ya tiene sus botones, en vez de en un aviso nuevo.

**Qué he tocado:**
- `library/models.py`: `PlaySession.since` (el día de la partida anterior) y `LibraryEntry.timeline`. Migración `library.0015`.
- `accounts/matching.py`: al apuntar una sesión, desde qué día viene.
- `library/diary.py`, nuevo: el calendario, la última partida, las últimas sesiones y la línea de la ficha.
- `accounts/views/perfil.py`, `templates/accounts/profile.html` y el nuevo `templates/library/_diary.html`: la pestaña.
- `templates/library/_widget.html`: la línea de la ficha.
- `accounts/models.py` y `accounts/forms.py`: `Profile.diary_visible`. Migración `accounts.0026`.
- `library/backlog.py`: `IDLE_DAYS` para el repaso.
- `static/css/app.css`, la semilla (`seed_test_profile`: sus sesiones son de un solo día), `docs/pantallas.json`, la propuesta y los dos PDF.

**Cómo lo he comprobado:**
- 7 tests nuevos: el calendario y sus cifras, las sesiones del mismo día, desde cuándo viene cada sesión al importar, la última partida, la pestaña y quién la ve, la línea de la ficha y el repaso.
- La batería completa, sin claves y con claves falsas y un proxy muerto: 578 tests. Fallaba uno, que contaba un solo interruptor en Privacidad; ya está ajustado.
- Capturas de la pestaña y de la ficha con `tester_steam`, en una copia de tu base de datos con las migraciones.

**Qué falta:**
- Que lo revises. Al fusionar, tu base de datos necesita `migrate` por las dos migraciones.
- Lo pendiente de la propuesta: las horas de la semana en el feed y repartir las sesiones aproximadas en los retos de horas.

---

## 10/11/2026 · Las cuentas de Steam recién vinculadas ya no cuentan como sesiones de juego

**Rama:** `sesiones-segunda-cuenta`, encima de `main`. En `main` desde el 11/11, sin PR (ver «Estado de las ramas»).

**Por qué:** me preguntaste «¿se puede traer de Steam la última sesión del usuario?». Al mirarlo salió que, al vincular tu segunda cuenta de Steam el 02/11, la importación apuntó su historial entero como si lo hubieras jugado esos días. Elegiste «Arreglar las sesiones».

**Qué cambia para ti:**
- Al vincular otra cuenta de Steam, sus horas se suman a tu biblioteca como siempre, pero ya no cuentan como sesiones de juego: son de antes de vincularla. Las sesiones son lo que miden los retos de horas y las plantillas «Jugados en…» de las tier lists, y serán la base del diario de partidas.
- Desde la siguiente importación, lo que juegues en esa cuenta sí cuenta.
- En tu base de datos, `tester_steam` tenía 7 sesiones infladas por la segunda cuenta, no 2: 25.252 min (420,9 h) de 27.679. La peor, 19.841 min de 7 Days to Die en un solo día. He borrado 6 y he dejado la de Diablo IV del 01/11 en sus 57 min reales. Se queda con 10 sesiones y 2427 min. No estaba en ningún reto, así que no se ha dado ninguno por conseguido.

**Qué he tocado:**
- `accounts/steam.py`: `import_library` junta los minutos de las cuentas que se importan por primera vez (sin `synced_at`) y se los pasa a `update_library`.
- `accounts/matching.py`: `update_library(prior_minutes=…)` los descuenta de lo que ha subido cada juego antes de apuntar la sesión.
- `library/models.py`: el docstring de `PlaySession`.
- `accounts/tests.py`: un test con dos cuentas. Lo que trae la nueva no es sesión; en la importación siguiente, lo que sube en ella sí.
- `docs/propuestas.json`: notas y revisión de «Diario de partidas que se escribe solo», también con lo comprobado de la API de Steam. Los dos PDF, regenerados.

**Cómo lo he comprobado:**
- La batería completa, sin claves y con claves falsas y un proxy muerto: 571 tests en cada pasada, todos bien.
- La corrección de datos, primero en seco y con dos comprobaciones: que la segunda cuenta no hubiera jugado esos juegos después y que ninguna sesión anterior del mismo juego y día hubiera recibido la suma. Antes, una copia de seguridad de la base de datos (`db-antes-de-corregir-sesiones.sqlite3`, en el scratchpad de la sesión).

**Qué falta:**
- Que lo revises. Después: subirla, abrir el PR y fusionarla.
- Lo pendiente de las sesiones sigue en la propuesta: el día de cada sesión, porque todo va al de la última partida, y confirmar si Steam solo da la última partida a la cuenta dueña de la clave.

---

## 09/11/2026 · Ficha del juego más ligera: tres columnas, lo secundario plegado y cada DLC con su ficha y su precio (fusionado con main)

**Rama:** `ficha-ligera-y-dlc`, encima de `main`; en local era la del worktree `game-card-layout-design-39a461`. Fusionada con `main` el 09/11/2026: [PR #39](https://github.com/mjovenburgui/NextPlay/pull/39).

**Por qué:** me preguntaste «¿No crees que muestra demasiada información? Casi que debería verse en desplegables o aprovechar todo el ancho de la web». Sí. Después de la pasada a IGDB, la ficha de GTA V medía unos 4490 px de alto en una pantalla de 1440 px y solo usaba 1100 px de ancho. Además, la columna de la carátula se acababa a media página.

**Qué cambia para ti:**
- **Pantallas de 1280 px o más:** tres columnas en un contenedor de hasta 1440 px, como el de la portada.
  - A la izquierda: la carátula, «Notas», Cuánto dura y tus logros. «Notas» junta en una caja la nota de la crítica, la de los jugadores de IGDB y la de la comunidad.
  - En medio: tu biblioteca, la sinopsis, las imágenes y vídeos, «Dónde comprarlo», «Expansiones y DLC», «Ediciones y versiones» y las reseñas.
  - A la derecha: la ficha técnica, los idiomas, los juegos parecidos y las listas en las que está.
- **Entre 641 y 1279 px:** dos columnas; los datos bajan debajo de la carátula.
- **En el móvil:** una sola columna, en este orden: notas, tu biblioteca, Cuánto dura, sinopsis, imágenes, precios, expansiones y DLC, ficha técnica e idiomas, ediciones, parecidos, reseñas y, al final, logros y listas.
- **A la vista, «Expansiones y DLC»** (me preguntaste «¿y que salgan los DLC?»): una tira propia debajo de «Dónde comprarlo», con las expansiones primero y después los DLC. Cada uno lleva su tipo, su año, su precio más barato de ahora (con la rebaja) y el nombre sin el del juego delante («Shadow of the Erdtree»); el nombre entero sale al pasar el ratón. En la copia, 700 de los 2231 juegos con ficha técnica tienen alguno; The Witcher 3 tiene 8. En GTA V solo sale Grand Theft Auto Online: IGDB no le da más.
- **Cada DLC, con su ficha y su precio** (me preguntaste «¿y pueden salir con ficha, con precio y todo?»):
  - cada expansión o DLC lleva a su propia ficha, con «Dónde comprarlo», historial, imágenes y ficha técnica, como cualquier juego;
  - los que aún no están en el catálogo los trae de IGDB la ficha de su juego al abrirse, por HTMX, y busca a la vez sus precios. Mientras tanto, la tira dice «Trayendo la ficha y el precio de cada uno…»;
  - la ficha de un DLC dice de qué juego es («DLC de Borderlands 2») desde la primera visita;
  - en la copia: Borderlands 2 trae sus 11 DLC en 3,4 s y sus precios en 1,3 s, y 10 salen con precio y rebaja. The Witcher 3 trae 6; salen sin precio los 5 «New Quest», que eran gratis, y Songs of the Past, que sale en 2027;
  - una vez en el catálogo, `update_prices` les pone el precio al día cada noche, y `fill_game_fields`, la ficha técnica. El catálogo los sigue escondiendo salvo que se pidan con `?tipo=`.
- **Todos traídos de golpe** (me preguntaste «¿puedes traer todos los que puedas?»):
  - el comando nuevo `import_addons` trae de IGDB los DLC y las expansiones que faltan, con su ficha técnica, y busca sus precios de PC. Va también en `nightly`; sin nada pendiente no pide nada, y con `--simular` solo cuenta;
  - en la copia ha traído, en unos 4 minutos, los 3014 que faltaban, y en una segunda pasada otros 30: los DLC de las expansiones independientes (como Grand Theft Auto Online), que salen al traer su ficha. Ya tienen ficha propia los 3162 (2314 DLC, 689 expansiones y 121 expansiones independientes);
  - salen con precio 1761. Los demás son gratis, aún no han salido o no se venden en PC;
  - la copia pasa de 2260 a 5304 juegos, pero el catálogo sin filtros solo pasa de 2148 a 2239: los DLC y las expansiones siguen escondidos, y solo se suman las expansiones independientes, que son juegos;
  - Xbox y Nintendo ya no buscan los DLC por su nombre: sus buscadores solo miran juegos y nunca los encontrarían. Con 3000 DLC más, eso habrían sido miles de peticiones inútiles cada noche. Les ponen precio solo si IGDB da su ID de tienda;
  - **tu base de datos de verdad no los tiene.** Al fusionar, hay que lanzar `manage.py import_addons` en ella, con una copia de seguridad antes, o esperar a que `nightly` lo haga cuando lo programes.
- **Plegado:**
  - «Ediciones y versiones», ya sin los DLC: cerrada, dice cuántas ediciones, versiones y recopilatorios hay; si vienes de una edición, viene abierta.
  - «Idiomas».
  - La ficha técnica, si tiene más de seis filas: enseña las cinco que más se miran y deja el resto en «Más datos». La edad (PEGI) sube a esas cinco.
- **Resultado:** la ficha de GTA V pasa de unos 4490 px de alto a unos 2530.

**Qué he tocado:**
- Plantillas:
  - `templates/games/detail.html`: los tres bloques;
  - `_community.html`: ahora es una fila de «Notas»;
  - `_sheet.html` y el nuevo `_sheet_rows.html`: «Más datos»;
  - `_versions.html`: el desplegable;
  - el nuevo `_addons.html`: la tira de expansiones y DLC con sus precios, que también llega por HTMX con la ficha técnica (`_details.html`, que ahora puede traer la cabecera);
  - `_similar.html`: la rejilla de la columna;
  - un comentario de `accounts/_achievement_card.html`.
- `static/css/app.css`:
  - la rejilla de la ficha en tres, dos y una columna;
  - los desplegables, la caja «Notas» y la cabecera al ancho nuevo;
  - fuera las reglas viejas de la columna lateral.
- Código:
  - `games/details.py`: la edad va justo después del cooperativo; las expansiones y los DLC salen de `VERSION_GROUPS` y los prepara `addons`, con el nombre corto de `short_name` y su precio; `import_addons` trae de IGDB los que faltan;
  - `games/views.py`: la ficha y su trozo de HTMX llevan `addons`; la vista nueva `game_addons` (`/juegos/<juego>/expansiones-y-dlc/`) trae los que faltan y busca sus precios; `game_details` manda la cabecera cuando ya se sabe de qué juego es;
  - `games/urls.py`: la dirección nueva;
  - el comando nuevo `games/management/commands/import_addons.py`, y `accounts/management/commands/nightly.py`, que lo lanza después de `fill_game_fields`;
  - `games/models.py` (`STORE_ADDON_TYPES`), `games/xbox.py` y `games/nintendo.py`: los DLC y las expansiones no se buscan por su nombre en las tiendas de consola;
  - docstrings de `games/details.py`, `games/views.py` y `games/igdb.py`: decían «Si te gustó», un nombre que la ficha ya no usa.
- Tests (`games/tests.py`): las notas con sus nombres nuevos, los desplegables, la tira de DLC (también por HTMX) y pruebas nuevas de «Más datos», de los nombres cortos, del precio en la tira, de traer de IGDB los que faltan, de la cabecera de un DLC, del comando `import_addons` y de que Xbox y Nintendo no buscan los DLC por su nombre.
- `README.md` (el comando nuevo), `docs/pantallas.json` (lo que hay en la ficha y su dirección nueva), la propuesta «Ficha del juego más ligera: tres columnas y lo secundario plegado» y los dos PDF.

**Cómo lo he comprobado:**
- En el servidor de revisión del puerto 8001, con una copia de tu base de datos y la cuenta `tester`. Hice capturas a 1440, 1100 y 375 px con estas fichas:
  - GTA V y The Witcher 3;
  - Batman: Arkham Asylum, viniendo de su GOTY y sin sesión;
  - Star Wars: X-Wing, que carga la ficha técnica por HTMX.
- En el móvil no se sale nada de lado. La tira de DLC va justo después de los precios y se pasa de lado.
- Al valorar el juego, la fila «Comunidad» de «Notas» se pone al día por HTMX, como antes.
- Los DLC de The Witcher 3 y de Borderlands 2 se han traído de verdad (IGDB e IsThereAnyDeal) a la copia, y la ficha de uno de ellos (Captain Scarlett and Her Pirate's Booty) sale con sus precios.
- `import_addons` ha traído a la copia todos los que faltaban; antes guardé una copia de seguridad de la base de datos de revisión en el scratchpad. Fallout 4 enseña sus 6 DLC con precio y rebaja.
- Tests: los 570 pasan sin claves y también con claves falsas detrás de un proxy muerto.

**Qué falta:** nada tuyo. Justo después de fusionar traigo los DLC a tu base de datos de verdad con `import_addons`, con una copia de seguridad antes. Lo que salga te lo digo al terminar.

---

## 08/11/2026 · Una pasada a IGDB y las ediciones de cada juego (fusionado con main)

**Rama:** `pasada-a-igdb`, encima de `main`. Fusionada con `main` el 08/11/2026: [PR #38](https://github.com/mjovenburgui/NextPlay/pull/38).

**Por qué:** me dijiste «empieza con la 2 a ver si puedes hacer que también salgan las ediciones de cada juego». Una sola pasada a IGDB trae para todo el catálogo lo que piden cinco propuestas: «Quitar DLC y actualizaciones de las búsquedas en IGDB», «Ficha del juego más completa», «Duración estimada de los juegos», «Ediciones agrupadas bajo su juego» y «Catálogo con filtros y orden al nivel de Backloggd (y más)».

**Plan:**
- [x] **La pasada:** comando `fill_game_fields`. Para los 2235 juegos de la copia tarda menos de un minuto: unas tres peticiones por cada 500 juegos. Guarda tipo, estado, modos, temas, perspectiva, estudio, editora, nota de los usuarios de IGDB, duración, PEGI, sagas, ediciones, DLC, remakes y juegos parecidos. Lo que se filtra va en campos; lo que solo se lee, en `Game.details`.
- [x] **Ediciones:** la ficha enseña las ediciones de cada juego (GOTY, Deluxe…) con su portada. Si alguien tiene una edición importada, cuenta como el juego:
  - la ficha de la edición lleva a la del juego, que lo dice y la marca;
  - lo que se importa de una edición va al juego;
  - lo que ya estaba guardado lo junta `merge_editions`.
- [x] **Sin DLC en las búsquedas de IGDB.** El catálogo los esconde salvo que los pidas, y las tarjetas dicen si es remake, remaster, expansión…
- [x] **Ficha técnica y duración en la ficha.** Estudio, editora, PEGI, modos, cooperativo, temas, saga, motor, nota de los usuarios de IGDB y cuánto dura. Si lo estás jugando, cuánto te falta.
- [x] **Catálogo con filtros y orden.** Año, tipo, nota, duración, modo, tema, estudio, precio, rebajas y tu biblioteca, con la dirección lista para compartir.
- [x] **Extra para el repaso de la biblioteca:**
  - la pista «Suele durar unas 30 h, y tú llevas más», que propone «Lo terminé»;
  - los juegos sin final (Dead by Daylight, Fortnite…) van al fondo, como apuntamos el día 4.
- [x] Tests, propuestas, PDF y esta bitácora.
- [x] Comprobarlo en el servidor, con la copia de tu base de datos.

**Qué cambia para ti:**
- **Ficha del juego:**
  - **Ficha técnica**, debajo de la sinopsis. El estudio, los modos, la perspectiva y los temas llevan al catálogo filtrado por ellos.
  - **Nota de los jugadores de IGDB**, junto a la de la crítica.
  - **«Cuánto dura»** en la columna de la carátula: normal, con prisa y al 100 %. Si lo estás jugando, «Te faltan unas 4 h». Con menos de 5 respuestas dice «dato orientativo», y por encima de 200 h, que no tiene un final claro.
  - **«Ediciones y versiones»**, antes de «Dónde comprarlo»: las ediciones, los remakes, remasters y ports, las expansiones y DLC y los recopilatorios, con portada. Lo que no está en el catálogo lleva a buscarlo para traerlo de IGDB.
  - **«Juegos parecidos»**, después de los precios, primero los de tu Pendiente.
  - **En la cabecera**, de qué juego es («Remake de Resident Evil 4») y su estado si conviene saberlo («Ya no se vende», «Servidores cerrados»).
- **Ediciones juntadas:** la ficha de «Batman: Arkham Asylum - Game of the Year Edition» lleva a la de Batman: Arkham Asylum. Tus horas, notas, reseñas y listas de la edición cuentan en el juego.
- **Catálogo:**
  - por defecto, sin ediciones sueltas ni DLC; con «Tipo» se ven, y si tu búsqueda tiene alguno escondido, lo dice;
  - tipo, género, plataforma y orden a la vista, y el resto en «Más filtros»;
  - los filtros puestos salen como etiquetas que se quitan una a una;
  - la dirección se puede compartir: `/juegos/?duracion=corta&tema=terror`.
- **Repaso de la biblioteca:** dice cuánto suele durar cada juego y propone «Lo terminé» si llevas más. Los juegos sin final van al fondo y no se proponen.
- **Cada noche** (`nightly`): `fill_game_fields` pone al día las fichas de hace más de 30 días y `merge_editions` junta las ediciones nuevas.

**Qué he tocado:**
- **`games/models.py`:**
  - tipo, estado, edición de (`parent`), nota de IGDB, duración y `details` en `Game`;
  - modos, temas, perspectivas y compañías como tablas (`GameMode`, `Theme`, `Perspective`, `Company`).
  - Migración `games.0010`.
- **`games/igdb.py`:**
  - los campos nuevos en todas las consultas;
  - el filtro que deja fuera DLC, packs y actualizaciones;
  - `games_with_details`, `time_to_beat`, `classify` y `link_editions`.
- **Nuevos:**
  - `games/details.py`: la pasada y lo que enseña la ficha;
  - `games/editions.py`: juntar ediciones;
  - `games/filters.py`: los filtros del catálogo;
  - los comandos `fill_game_fields` y `merge_editions`.
- **Vistas y plantillas:**
  - `games/views.py`, con el trozo nuevo `games:details`, que la ficha pide con HTMX si un juego nunca ha tenido ficha técnica;
  - `_sheet.html`, `_duration.html`, `_versions.html`, `_similar.html` y `_details.html`;
  - `detail.html`, `_hero.html`, `_card.html` y `catalog.html`;
  - `static/css/app.css`.
- **Importaciones:**
  - `accounts/matching.py` y `accounts/steam.py`: una edición cuenta como su juego;
  - `lists/views/editar_lista.py`: al buscar juegos para una lista no salen ediciones.
- **Repaso:** `library/backlog.py`.
- **Admin:** «es una edición de», para los recopilatorios que IGDB no enlaza.
- **Documentación:**
  - `docs/pantallas.json` y el README;
  - cinco propuestas actualizadas y dos nuevas: «Páginas de saga con tu progreso» y «Ampliar el catálogo por tandas».

**Cómo lo he comprobado:**
- **Tests:** 24 nuevos, 562 en total. Todos pasan sin claves y con claves falsas detrás de un proxy muerto.
- **La pasada de verdad, en la copia de tu base de datos:**
  - los 2235 juegos tienen tipo y 1530, duración;
  - 899 tienen ediciones en IGDB, 1896 tienen PEGI y hay 1465 compañías.
- **`merge_editions` en la copia:** ha juntado 5 ediciones. Por ejemplo, `tester_steam` tenía «Battlefield 1» (383 min de PlayStation) y «Battlefield 1: Revolution» (278 min de Steam) como dos juegos, y ahora es uno con las dos horas.
- **En el navegador** (servidor del puerto 8004, sin sesión):
  - la ficha de The Witcher 3 enseña su ficha técnica, «Cuánto dura» (71 h según 42 jugadores), sus 3 ediciones, sus 3 expansiones y 5 DLC y los juegos parecidos;
  - la de la GOTY de Batman lleva a Batman: Arkham Asylum con la edición marcada;
  - en el catálogo, «Remakes» deja los 5 de Resident Evil, y «terror de menos de 10 h» da 84 juegos sin recargar la página;
  - a 375 px nada se sale por los lados;
  - sin errores en la consola ni en el servidor.
- **Sin ver en el navegador:** «Te faltan unas X h» y la carga con HTMX de una ficha técnica que nunca se había pedido, porque necesitan sesión o un juego sin pasar. Los comprueban los tests.

**Qué falta:**
1. Me pediste fusionarla al terminar, así que está en `main` sin que la hayas revisado: mírala cuando quieras.
2. En tu base de datos de verdad, justo después de fusionar y con una copia de seguridad antes:
   - la migración `games.0010`;
   - `fill_game_fields`, menos de un minuto;
   - `merge_editions --simular`, para que veas qué juntaría; lo junto de verdad cuando me digas.
3. Lo que se queda para otro día:
   - las páginas de saga con tu progreso;
   - ampliar el catálogo, que con 2235 juegos deja cortos los filtros finos;
   - la duración propia de la comunidad.

   Lo he apuntado en sus propuestas.

---

## 04-08/11/2026 · Siete remates rápidos (fusionado con main, PR #37)

**Rama:** `remates-rapidos`, encima de `repaso-de-la-biblioteca`. Lleva un commit por cada remate, para que se puedan revisar por separado.

**Por qué:** me preguntaste qué se podía hacer rápido y elegiste las siete. Todas son propuestas que ya estaban abiertas y no dependen de nada tuyo.

**Plan:**
- [x] 1. **Arreglos pequeños que salieron al medir:**
  - **«Mejor precio ahora»** sale ya en todas las fichas con precios, también cuando la tienda más barata está a la vista; antes solo salía si estaba plegada. El mínimo histórico va siempre a su lado.
  - **La vuelta de «Lo quiero»** comprueba que la página es de esta web, como las demás: `/\otra.web` ya no cuela.
  - **Las reseñas y los comentarios** traen ya la cuenta de Xbox de cada autor, en vez de una consulta por autor.
  - **Fuera 6 clases de CSS sin usar.** La séptima, `shop-logo`, sí se usa: la llevan los iconos de las tiendas.
  - 3 tests nuevos.
- [x] 2. **Páginas de error propias**, hecho en la rama `remates-rapidos`:
  - `404.html`, con la cabecera de siempre y un buscador;
  - `500.html`, que va sola, sin la base de datos, por si es eso lo que falla;
  - formulario caducado (`config.views.csrf_failure`), con tu sesión y un botón para volver atrás sin perder lo escrito.

  Está en `docs/pantallas.json` como «Páginas de error». Tiene 3 tests nuevos (`config/tests.py`). En el servidor de revisión no se ven: con el modo de desarrollo, Django pone sus propias páginas de error.
- [x] 3. **Aviso a quien abre una tier list a la comunidad** cuando alguien hace su versión. Llega uno por persona, con el enlace a su versión, y se apaga en Editar perfil › Avisos › «Tus listas», un grupo nuevo. Migración `accounts.0024`.
- [x] 4. **Listas colaborativas:**
  - **solo se puede invitar a quien te sigue:** si no, sale «leo no te sigue: solo puedes invitar a gente que te sigue». Las sugerencias del campo pasan a ser tus seguidores aún no invitados.
  - **aviso al dueño** cuando alguien acepta, una vez por persona, en el grupo «Tus listas». Migración `accounts.0025`.
  - **un nivel con un color raro** coge el de serie de su puesto, en vez de romper la tier list.
- [x] 5. **Editar perfil avisa al salir con cambios sin guardar.**
  - En cuanto tocas algo salen «Cambios sin guardar» y «Descartar» en la barra de guardar.
  - Si cierras, recargas o sales sin guardar, el navegador pregunta. Al guardar, no.
  - «Descartar» vuelve a lo guardado.
  - Es solo JavaScript: el test comprueba el HTML, pero el aviso del navegador hay que verlo en el servidor.
- [x] 6. **Inicio en el móvil**, solo con CSS:
  - tu tarjeta de resumen ya no sale (la barra de abajo lleva a tu perfil);
  - la caja de publicar se queda en su campo de texto hasta que la tocas, y no se pliega mientras tenga texto o imágenes.

  Así el feed sale antes. En escritorio no cambia nada.
- [x] 7. **Un test que obliga a que cada función diga sus pantallas** con nombres del catálogo (`config/tests.py`).
  - Usa las mismas reglas que el PDF y hoy pasa con todo el proyecto.
  - Lo he probado con un archivo que incumplía las dos cosas: falló como debía, y luego lo borré.

**Cómo lo he comprobado:**
- **Tests:** 10 nuevos, 538 en total. Todos pasan sin claves y con claves falsas detrás de un proxy muerto.
- **En el navegador, con la cuenta `tester`** (en la copia de tu base de datos):
  - **Editar perfil:**
    - al cargar no hay aviso, y el navegador no pregunta al salir;
    - al escribir en el nombre salen «Cambios sin guardar» (en violeta) y «Descartar», y el navegador ya preguntaría;
    - «Descartar» recarga la página y el nombre vuelve al guardado.
  - **Inicio a 375 px:**
    - no sale tu columna;
    - la caja de publicar va plegada y se abre al tocarla;
    - las pestañas del feed y la primera actividad caben en la primera pantalla.

    El campo plegado cortaba su texto de ayuda a media línea y enseñaba una barra de desplazamiento: lo he dejado en dos líneas enteras.
  - Sin errores en la consola ni en el servidor.
- **Migraciones:** `accounts.0024` y `accounts.0025` están aplicadas en la copia.
- **Los dos PDF están regenerados.**
- **Sin ver en el navegador:**
  - **las páginas de error:** con el modo de desarrollo, Django pone las suyas; solo las comprueban los tests;
  - **las listas colaborativas y el aviso de versiones de tier list:** también solo con tests.

---

## 04/11/2026 · Repaso de la biblioteca y valor del pendiente (fusionado con main, PR #36)

**Rama:** `repaso-de-la-biblioteca`, encima de `retos-fase-2`.

**Por qué ahora:** «Completado» está casi vacío porque las importaciones nunca completan nada. `tester_steam` tiene 1 juego completado y 263 en «Jugado» sin saber si los terminó. Con eso, los retos de terminar juegos y las estadísticas se quedan cortos. El repaso es lo que llena esa columna.

**Plan:**
- [x] **Página «Repasa tu biblioteca»** (`/biblioteca/repasar/`). Va de juego en juego con botones grandes: «Lo terminé», «Lo dejé», «Sigo jugando», «Al pendiente» y «Saltar». Al contestar sale el siguiente sin recargar.
  - Primero, los que están en «Jugando» y llevan 6 meses sin tocarse.
  - Después, los de «Jugado» que nunca has repasado: arriba los que tienen todos sus logros y, detrás, los de más horas.
- [x] **Pistas** con lo que ya sabe NextPlay: horas, última partida y logros. Si tienes todos los logros (o el platino), propone «Lo terminé».
- [x] **Fecha aproximada** al marcarlo terminado: la de tu último logro o la de tu última partida, no la de hoy, para que no cuente en un reto que no le toca. La tarjeta dice qué fecha va a apuntar.
- [x] **Lo repasado no se vuelve a preguntar** (`LibraryEntry.reviewed_at`). En el feed sale una sola entrada agrupada («ordenó su biblioteca: 12 terminados y 3 abandonados»), no una por juego.
- [x] **Resumen al terminar**, un aviso en tu perfil cuando hay juegos por repasar, y el valor del pendiente en la pestaña Pendiente del perfil («al precio de hoy, 34 de los 120 juegos del pendiente suman 447,91 €»).
- [x] **Extra del plan de la propuesta:** al acabar, un botón «Ponte un reto para este año». Abre Nuevo reto con 12 juegos del 1 de enero al 31 de diciembre, solo para ti.
- [x] Tests (6 nuevos, 528 en total, todos bien sin claves y con claves falsas), propuestas y PDF, y esta bitácora.
- [x] Commit en su rama y comprobarlo en el servidor.

**Cómo lo he comprobado:**
- **Tests:** 6 nuevos, 528 en total. Todos pasan sin claves y con claves falsas detrás de un proxy muerto.
- **En el navegador, con la cuenta de prueba `tester`** (en la copia de tu base de datos):
  - el perfil avisa de «121 en «Jugado» sin saber si los terminaste»;
  - la pestaña Pendiente dice «Al precio de hoy, 119 de los 127 juegos del pendiente suman 1202,52 €»;
  - la primera tarjeta del repaso es Dead by Daylight, con sus horas y su última partida;
  - al pulsar «Saltar», la siguiente llega sin recargar la página y el contador pasa a «Quedan 120 · hoy llevas 1».

**A mejorar:** como ordena por horas, salen primero los juegos online sin final (Dead by Daylight, Rainbow Six Siege…). Para mandarlos al fondo hacen falta los modos de juego de IGDB, que aún no se guardan; es la pieza «Una pasada a IGDB» de la revisión. Mientras tanto, «Saltar» o «Sigo jugando» los quitan de en medio.

**Qué he tocado:**
- **`library/backlog.py` (nuevo):** la cola (`queue`), las pistas (`hint`), las respuestas (`answer`), lo repasado hoy (`today_summary`) y lo que cuesta el pendiente (`value`).
- **La pantalla nueva:** `library/views/repasar_la_biblioteca.py` y las plantillas `library/tidy.html` y `library/_tidy_card.html`. «Repasar la biblioteca» está ya en `docs/pantallas.json`.
- **Migraciones:**
  - `LibraryEntry.reviewed_at`, migración `library.0014`;
  - `Activity.Kind.TIDY`, migración `social.0009`, en `social/activity.py`, `social/views.py` y `templates/social/_activity.html`.
- **Perfil:** el aviso y el valor del pendiente, en `accounts/views/perfil.py` y `templates/accounts/profile.html`.
- **Reto del año:** `challenges/views.py`.
- **Propuesta renombrada:** ahora se llama «Valor del pendiente y repaso de la biblioteca», también en la revisión, como sugería ésta.

**Lo que dejo para después:** la pista «llevas 40 h y suele durar 30». Hace falta guardar antes la duración de cada juego, que es otra propuesta: «Duración estimada de los juegos», donde lo he apuntado.

---

## 04/11/2026 · Retos, fase 2 (fusionado con main, PR #35)

**Rama:** `retos-fase-2`, encima de `avisos-en-un-solo-sitio`.

**Por qué ahora:** los retos son de lo primero que pediste y llevaban desde el 26/10 en la fase 1. No tenían sección en el perfil, no salían en el feed y no avisaban de nada. Con los avisos ya en un solo sitio, sus avisos salen casi solos.

**Plan:**
- [x] **Sección «Retos» en el escaparate del perfil**, con las insignias de los conseguidos y los que lleva en marcha con su barra. Los privados no se enseñan a los demás.
- [x] **El feed y la pestaña Actividad** dicen quién crea un reto, quién se une y quién lo consigue. Si lo deja, se borra. De los privados no ve nada nadie más.
- [x] **Avisos de los retos**, con su interruptor en Editar perfil › Avisos:
  - «¡Has conseguido…!»;
  - al creador, cuando alguien se une;
  - «te quedan 3 días»;
  - el puesto final cuando termina.
- [x] **Cierre de cada noche (`close_challenges`):**
  - da margen de 7 días a las sincronizaciones que llegan tarde;
  - avisa del final y apunta que el reto está cerrado.
- [x] Tests (7 nuevos, 522 en total, todos bien sin claves y con claves falsas), propuestas y PDF, y esta bitácora.
- [x] Commit en su rama y comprobarlo en el servidor.

**Cómo lo he comprobado:**
- **Tests:** 7 nuevos, 522 en total. Todos pasan sin claves y con claves falsas detrás de un proxy muerto.
- **Migraciones:** aplicadas en la copia de tu base de datos. El repaso de cada noche no hizo nada allí, como debía: ningún reto de `tester` estaba conseguido ni le quedaban 3 días.
- **En el navegador, con la cuenta de prueba `tester`** (en la copia):
  - la sección «Retos» del perfil salía con sus tres retos en marcha, el que antes acaba primero;
  - en «Pásate «Mis imprescindibles»» le faltaba GTA V; al marcarlo como Completado en su ficha, el reto pasó a las insignias, llegó el aviso «¡Has conseguido el reto…!» y el feed dice «consiguió el reto…» con el trofeo dorado;
  - en Editar perfil salen el grupo «Retos» de los avisos y la sección «Retos» del escaparate;
  - sin errores en la consola ni en el servidor.
- **Ojo, la copia ha cambiado:** `tester` tiene ahora GTA V como Completado. Tu base de datos de verdad no se ha tocado.
- **Si ves la insignia sin estilo,** recarga con Ctrl+F5: el navegador tenía guardada la hoja de estilos anterior.

**Qué cambia para ti:**
- **Perfil:** nueva sección «Retos» en el escaparate, que puedes mover u ocultar como las demás. Tiene dos partes:
  - **Insignias:** los retos conseguidos, con un trofeo dorado.
  - **En marcha:** hasta 3 retos con su barra de progreso. A los demás les dice «Lleva 2 de 5»; a ti, «Llevas».
- **Feed y Actividad:** «creó el reto…», «se unió al reto…» y «consiguió el reto…», con un trofeo donde los juegos llevan su portada.
  - Si te unes y lo consigues seguido, sale una sola entrada.
  - Si dejas el reto, se borra.
- **Avisos** (se apagan en Editar perfil › Avisos › Retos):
  - «¡Has conseguido el reto…!»;
  - a quien crea un reto, cada persona que se une (una vez por persona);
  - «Te quedan 3 días para el reto…: llevas 1 de 2 juegos»;
  - cuando termina: «lo conseguiste y quedaste 1.º de 2».
- **Página del reto:** ya no guarda nada al abrirla. Si has llegado al objetivo, sale «¡Lo has conseguido!» aunque aún no esté apuntado.
- **Retos que terminan:** siguen contando 7 días más, porque las sincronizaciones de PlayStation y Xbox son a mano. Pasado ese margen, se cierran.

**Qué he tocado:**
- **`challenges/progress.py`:**
  - `mark_completed` devuelve a quién ha apuntado y le avisa;
  - `check` mira también los retos que terminaron hace menos de 7 días;
  - `showcase` prepara la sección del perfil.
- **`challenges/closing.py` (nuevo)** y el comando `close_challenges`, que `nightly` lanza justo después de sincronizar.
- **`Challenge.closed_at`:** migración `challenges.0002`.
- **`Activity.Kind.CHALLENGE`** con el reto en `Activity.challenge` (migración `social.0008`), en `social/activity.py`, `social/views.py` y `templates/social/_activity.html`.
- **Cuatro tipos de aviso nuevos**, con sus reglas y su grupo en `accounts/notices.py` (migración `accounts.0023`).
- **`accounts/views/perfil.py`**, `templates/accounts/profile.html`, `templates/challenges/_card.html`, `templates/challenges/detail.html` y `static/css/app.css`.

**Lo que queda fuera** (es de otras propuestas):
- **Proponer «¿Lo has terminado?»** al llegar a las horas o al logro del final. Va con el repaso de la biblioteca.
- **Juntar en uno los avisos** de varias personas que se unen («Ana y 3 más…»).
- **El repaso de cada noche no corre** hasta que programes `nightly` al desplegar. Mientras tanto, los retos conseguidos se apuntan al momento: al completar un juego, al importar y al unirse.

**Qué falta:**
1. Que lo revises en el servidor del puerto 8001, junto con los avisos, que van debajo.
2. Cuando me digas «súbelas», abro un PR por rama y se fusionan en orden: primero los avisos y después los retos.
3. Después, aplicar a tu base de datos de verdad las cuatro migraciones de las dos ramas. Antes haré una copia de seguridad.

---

## 04/11/2026 · Avisos en un solo sitio, con preferencias por tipo (fusionado con main, PR #34)

**Rama:** `avisos-en-un-solo-sitio`, commit `d025255`, solo en local.

**Qué cambia para ti:**
- **Nueva sección «Avisos» en Editar perfil**, separada de «Privacidad», con seis interruptores:
  - bajadas de precio, con el correo aparte;
  - nuevos seguidores;
  - «me gusta»;
  - comentarios;
  - invitaciones a editar listas;
  - reseñas que se han quedado atrás.

  Lo que no toques sigue encendido. Las denuncias, que solo llegan a los administradores, no se pueden apagar.
- **La lista de deseos dice por dónde te avisamos** de las bajadas de precio, o cómo encender los avisos si están apagados.
- **Enlaces a la sección:** la página de Avisos y el correo de precios llevan a ella.
- **Tocar los avisos no recarga la vista previa del perfil.**

**Qué he tocado:**
- **`accounts/notices.py` (nuevo):** `notify()` es ya el único sitio donde se crean avisos. Decide igual para todos:
  - nadie recibe avisos de lo que hace él mismo;
  - cada tipo tiene su regla para no repetirse, en la tabla `REPEAT`;
  - solo llega lo que cada uno deja encendido, según los grupos de `GROUPS`.
- **Las 10 llamadas que había repartidas** pasan por ahí y se portan igual. Estaban en `library/wishlist.py`, `library/reminders.py`, `library/views/pagina_de_la_resena.py`, `library/views/comentarios_y_denuncias.py`, `lists/views/colaboradores.py`, `lists/views/pagina_de_la_lista.py`, `social/views.py` y `social/models.py`.
- **Una diferencia pequeña:** los «me gusta» y comentarios de las reseñas guardan ya quién los ha hecho, como los demás. Antes, si alguien cambiaba su nombre visible, su «me gusta» podía volver a avisar.
- **`Profile.notification_prefs`** (un JSON por grupos) sustituye a `price_alert_emails`.
  - La migración `accounts.0022` deja el correo apagado a quien lo tenía apagado.
  - Se puede deshacer.
- **Formulario y plantillas:** `accounts/forms.py` (los interruptores), `templates/accounts/edit_profile.html`, `templates/library/wishlist.html`, `templates/accounts/notifications.html` y `static/css/app.css`.

**Cómo lo he comprobado:**
- **Tests:** 14 nuevos, 515 en total. Todos pasan sin claves y con claves falsas detrás de un proxy muerto.
- **Migración, en una copia de tu base de datos:** a una cuenta con el correo apagado le queda apagado. La he deshecho y vuelto a aplicar.
- **En el navegador, con la cuenta de prueba `tester`** (en la copia):
  - apagar «Me gusta» y el correo de precios se guarda y se ve al volver a la página;
  - la lista de deseos dice «Te avisamos en la campana…»;
  - tocar los avisos no pide la vista previa, y tocar «Privacidad» sí, como antes;
  - sin errores en la consola ni en el servidor.

  Después he dejado a `tester` con todo encendido.

**Qué falta:**
1. Que lo revises en el servidor del puerto 8001.
2. Después: subir la rama, abrir el PR y fusionarlo.
3. Aplicar la migración `accounts.0022` a tu base de datos de verdad. Antes haré una copia de seguridad.

## 11/11/2026 · playnite-y-csv, a medias (terminado el 12/11: ver «Importar desde un archivo», arriba)

Cortado por el límite de uso. En el worktree, sin commit: accounts/csv_import.py (leer el CSV, adivinar las columnas, interpretar cada fila e importar por tienda), accounts/views/importar_archivo.py, las tiendas nuevas en ExternalTitle.Platform y HOURS_SOURCES, las horas verificadas solo de Steam, PlayStation y Xbox (Review.snapshot, Review.hours_since y la media de la ficha) y la pantalla nueva en pantallas.json. `manage.py check` pasa.

Falta: la plantilla accounts/import_file.html, la URL y el enlace desde Otras plataformas, los símbolos de las tiendas nuevas en library/_platform_symbols.html, las migraciones (choices de ExternalTitle.platform y PlaySession.platform), los tests, la propuesta, los dos PDF y el commit. Después: Tareas en segundo plano y Nintendo Switch con capturas.
