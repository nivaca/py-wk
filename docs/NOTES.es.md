# Notas de las versiones

## 1.22

**Documentación.** La documentación, revisada en español y en inglés: redacción más llana,
comillas “ ” en español, y usted para quien la lee. El programa funciona como en la 1.21.

## 1.21

**Páginas más seguras en la terminal.** Los caracteres de control que pudiera traer una
página (un ESC, o los caracteres C1 como U+009B) se quitan al leerla, de su texto, de sus
atributos y de los títulos de la búsqueda: antes llegaban tal cual a la terminal con
`py-wk PALABRA`, donde podían mover el cursor, borrar la pantalla o cambiar el título de la
ventana, y un hipervínculo escrito en el texto de una página aparecía como enlace en la
ventana y en la interfaz de terminal. Un enlace cuya dirección tenga uno de esos caracteres
ya no se hace.

**Una AppImage hecha con archivos comprobados.** La AppImage se hace con un Python fijo
(3.15.1, como antes), appimagetool 1.9.1 y el runtime de AppImage del 8 de noviembre de
2025, cada uno comprobado por su SHA-256 al descargarlo y cada vez que se toma de la
caché; antes se tomaban el Python más reciente y el appimagetool `continuous` tal como
venían, y appimagetool descargaba el runtime por su cuenta. Un archivo cambiado upstream
detiene ahora la construcción.

El depósito de Zenodo lleva el código de la etiqueta en un `.zip`, y la etiqueta se hace
con la dirección de la clave de firma, para que GitHub la muestre como verificada.

## 1.20

**Palabras sin tildes.** Una palabra buscada sin tildes trae también las entradas de la
misma palabra con ellas: `apostrofo` muestra, después de sus propias lenguas, el español
*apóstrofo* y el italiano *apostrofò*, cada uno con su grafía junto al nombre de la lengua.
Son las palabras de la línea “See also” de la página que solo difieren en acentos u otros
diacríticos, en los dos sentidos; una palabra sin página propia (`murcielago`) se encuentra
con el buscador del Wiktionary, que no distingue acentos. El filtro de lenguas se aplica a
ellas como a las demás, y el ajuste `general.accent_variants` lo desactiva. En `--json`,
las lenguas de las otras páginas llevan la clave `"page"`.

**Un proyecto de uv.** La carpeta tiene ahora `pyproject.toml` y `uv.lock`, para correr y
probar el programa desde el código (`uv sync`, y luego `uv run ./py-wk PALABRA`); se sigue
instalando desde sus paquetes y solo necesita la biblioteca estándar de Python. Las pruebas
corren a la vez (`tools/test.py`), todas con unittest, y el guion de publicación las corre
primero.

## 1.19

**Versiones solo en GitHub.** Las versiones se publican solo en GitHub; el repositorio de
Codeberg ya no se mantiene al día. El guion de publicación manda primero el RPM fuente a
Copr y espera la construcción, de modo que si falla no se pone la etiqueta ni se publica
nada. Cada versión se publica también en Zenodo, con un depósito del árbol de la etiqueta,
firmado, y el `.deb` entra en el repositorio APT de mis programas (github.com/nivaca/apt),
cuyo índice va firmado con la misma clave. Los archivos de una versión se hacen y se firman
en `build/release/`; `dist/` guarda solo el RPM, el zip y el tar.gz del código más
recientes.

## 1.18

**Cada versión firmada.** Además del RPM, cada archivo publicado (el zip, la AppImage, el
`.deb`) va ahora con su firma (`.asc`), con `SHA256SUMS` y su firma, y con la clave pública
(`RPM-GPG-KEY-py-wk`); la etiqueta de la versión también va firmada. Cada firma se
comprueba con la clave publicada antes de publicar nada, y el README explica cómo comprobar
una descarga. `tools/release.py` hace ahora siempre el RPM firmado (`--no-rpm` lo omite).

## 1.17

**Un paquete para Debian y Ubuntu.** Las versiones traen ahora un `.deb`
(`py-wk_1.17-1_all.deb`), que instala lo mismo que el RPM: los tres programas en
`/usr/bin`, los accesos del menú, los iconos y los documentos, con el Python y el Tk del
sistema. Va firmado aparte (`.deb.asc`) con la clave del RPM. Necesita que el `python3` del
sistema sea 3.15, que Debian y Ubuntu todavía no tienen; mientras tanto, allí sirve el
AppImage. Lo genera `packaging/build-deb.py`, solo con la biblioteca estándar de Python, y
`tools/release.py` lo adjunta a cada versión (`--no-deb` lo omite).

## 1.16

**Un nombre nuevo: py-wk.** py-wtk se llama ahora py-wk, un nombre que se distingue mejor
del antiguo py-wkt. Todo lo sigue: los comandos (`py-wk`, `py-wk-tui`, `py-wk-gui`), el
instalador (`py-wk-install.py`), el paquete RPM, la carpeta de ajustes (`~/.config/py-wk`),
la caché (`~/.cache/py-wk`), la variable `PY_WK_CONFIG` y los repositorios, ahora
`nivaca/py-wk` en Codeberg y GitHub (las direcciones viejas llevan allí).

Los ajustes de py-wtk pasan solos a la carpeta nueva la primera vez que arranca el
programa, y el `config.toml` viejo se renombra `config.toml.old`; las páginas guardadas en
`~/.cache/py-wtk` no se trasladan, y esa carpeta se puede borrar. Las variables
`PY_WTK_CONFIG` y `PY_WKT_CONFIG` se siguen leyendo. `py-wk-install.py` quita los accesos
del menú y los iconos que había añadido con los nombres viejos.

El RPM está ahora en Copr como `nivaca/py-wk`, y el paquete py-wk reemplaza al paquete
py-wtk. Quien lo haya instalado desde Copr debe cambiar de repositorio:
`sudo dnf copr disable nivaca/py-wtk`, `sudo dnf copr enable nivaca/py-wk` y
`sudo dnf install py-wk`.

## 1.15

**Las licencias del software que usa.** `docs/LICENCIAS_es.md` (en inglés,
`docs/LICENSES.md`) enumera el software libre que py-wtk usa o lleva en la AppImage, con su
función y su licencia, y las herramientas con que se hace py-wtk. Los README remiten a
ella, y el RPM la incluye entre sus documentos.

**Un registro de cambios.** `CHANGELOG_es.md` (en inglés, `CHANGELOG.md`) recoge los
cambios de cada versión, con sus fechas.

## 1.14

**El texto sigue la escala de una pantalla de alta resolución.** En una pantalla escalada
al 200 %, el texto de la ventana podía salir a la mitad de su tamaño mientras la ventana y
sus controles sí se escalaban: Tk 9, que usa el RPM, deja el tamaño de las fuentes a
fontconfig, y una regla de la configuración de fontconfig del usuario que fija la
resolución (a 96 DPI, por ejemplo) se imponía a la escala del escritorio. Ahora la ventana
le da a fontconfig la resolución del escritorio, después de las reglas del usuario, que se
mantienen en lo demás. El tamaño de la ventana se guarda ahora en píxeles a 96 DPI y se
escala al abrirla, como el ancho del índice, así que un tamaño guardado al 100 % no queda
pequeño al 200 %.

**Una nueva dirección de contacto.** La dirección del autor en los archivos y en el paquete
es ahora nicolasvaughan@proton.me.

## 1.13

**Python 3.15 o posterior.** py-wtk necesita ahora Python 3.15 (antes, 3.13). La AppImage
lleva su propio Python 3.15. El RPM se construye para Fedora 45 y posteriores, que lo
tienen; Fedora 44, cuyo Python es 3.14, ya no se construye, y se queda con la versión que
tiene.

## 1.12

**Python 3.13 o posterior.** py-wtk necesita ahora Python 3.13 (antes, 3.11), como los
demás programas del autor. La AppImage lleva su propio Python 3.13 y todas las Fedora
compatibles tienen uno más reciente, así que solo afecta a quien use el zip con un Python
más antiguo.

## 1.11

**Ya no hay Flatpak.** Las versiones vuelven a traer solo el zip, la AppImage y el RPM: el
Flatpak de la 1.10 ya no se hace, y también se quitó de esa versión.

**Documentación más llana.** Los README, las descripciones, estas notas y los comentarios
del código se leen de forma más llana y natural, en inglés y en español; el programa es el
mismo.

## 1.10

**Copiar y pegar.** La ventana tiene un menú *Edit* con Cut, Copy y Paste (cortar, copiar y
pegar: `Ctrl+X`, `Ctrl+C`, `Ctrl+V`), para el cuadro de búsqueda, el de las lenguas y el de
buscar en la página, y Copy también para el texto seleccionado en la entrada; lo que no se
puede hacer en ese momento aparece en gris. En la interfaz de terminal, `y` (o `F7`) copia
toda la entrada como texto simple, con el programa del sistema para el portapapeles o, si no
hay ninguno, a través de la propia terminal.

**Un Flatpak.** Cada versión publicada trae ahora también `py-wtk-v.VERSIÓN-x86_64.flatpak`,
con los tres programas, sus accesos en el menú y el icono, que funciona en cualquier Linux
con Flatpak: `flatpak install --user py-wtk-v.*-x86_64.flatpak`, y luego
`flatpak run io.github.nivaca.PyWtk` (la ventana). Su runtime viene de Flathub.

**El índice sigue el tamaño del texto.** Sus filas tenían una altura fija, así que con un
texto más grande (`Ctrl++`) o en una pantalla de alta resolución escalada los elementos se
montaban unos sobre otros; ahora son tan altas como su texto. En una pantalla escalada, el
panel tiene además el ancho que le corresponde.

## 1.9

**La interfaz de terminal arranca en la AppImage.** El Python de la AppImage no podía leer
cómo se describen la mayoría de las terminales (las de 256 colores, como en Fedora y en
Debian 12 y posteriores), y `py-wtk-tui` se detenía enseguida con “setupterm: could not
find terminal”. Ahora la AppImage lleva esas descripciones en una forma que puede leer.

## 1.8

**Un icono nuevo.** El `pW` entre corchetes del programa, dibujado ahora con formas en lugar
de con una fuente (así se ve igual en todos los sistemas), en blanco y crema sobre un fondo
verde azulado, con una marca de acento ámbar antes de la `p`, como en una pronunciación. Se
lee sobre paneles claros y oscuros, y hasta en 16 píxeles. Si añadiste el programa al menú
de aplicaciones con `py-wtk-install.py`, ejecútalo de nuevo para tener allí el icono nuevo.

**Una clave nueva para firmar el RPM.** El RPM de las versiones publicadas va firmado ahora
con la clave `8187 0643 CA22 1AF9 0C30  554E BE68 32CD 3599 4948` (hay una copia en
`packaging/RPM-GPG-KEY-py-wtk`, y en cada versión como `RPM-GPG-KEY-py-wtk`). Si instalaste
un RPM anterior de una versión publicada, importa la clave nueva una vez:
`sudo rpm --import RPM-GPG-KEY-py-wtk`. El paquete de Copr no cambia.

## 1.7

**La ventana sigue la escala del escritorio en pantallas de alta resolución.** Con el
escritorio escalado (por ejemplo al 200 % en Plasma), la ventana de la AppImage salía muy
pequeña: su Tk no hacía caso de la escala que el escritorio da a los programas X11
(`Xft.dpi`). Ahora la ventana la lee, y el texto y el tamaño de la ventana crecen con ella.

**Un paquete para Fedora.** py-wtk es ahora un RPM, que usa el Python y el Tk del sistema y
añade los tres programas al `PATH` y al menú de aplicaciones. Está en
[Copr](https://copr.fedorainfracloud.org/coprs/nivaca/py-wtk/), así que `dnf upgrade` trae
cada versión nueva (`sudo dnf copr enable nivaca/py-wtk && sudo dnf install py-wtk`), y las
versiones publicadas lo traen también, firmado, con su clave pública.

## 1.6

**Desinstalar quita solo lo que añadió el instalador.** `py-wtk-install.py --uninstall`
quita del menú de aplicaciones los archivos `.desktop` y los iconos que hizo el instalador,
y nada más: una entrada del mismo nombre que no escribió él (una sin el icono del programa)
se deja como está, y lo mismo los enlaces. `--only-gui` sigue la misma regla cuando quita
las entradas de la versión de terminal y de la línea de comandos.

**Error corregido: caracteres extraños en la línea de comandos.** Cuando una entrada larga
se abría en un paginador distinto de `less` (por ejemplo `PAGER=most`), sus enlaces
aparecían como caracteres extraños, del tipo `^[]8;;`. Solo `less` puede mostrar estos
enlaces, así que con cualquier otro paginador la entrada se muestra ahora sin ellos,
conservando sus colores. La captura de la línea de comandos del README también mostraba
estos caracteres; se ha tomado de nuevo.

## 1.5

**Los enlaces abren la entrada al principio.** Un enlace a otra entrada la abre ahora al
principio, con todas las lenguas del filtro (con `all`, todas las lenguas de la página),
en la ventana y en la interfaz de terminal. Antes saltaba a la lengua del enlace
(`rosa#Latin` bajaba hasta el latín), y parecía que la lengua había cambiado. Un enlace a
otra parte de la misma entrada sigue llevando allí.

## 1.4

**Error corregido.** `py-wtk --set NOMBRE=VALOR` y `py-wtk --unset NOMBRE` fallaban con
un error en lugar de cambiar el ajuste. Ahora funcionan de nuevo, y un nombre equivocado o
ambiguo (por ejemplo `--set links=false`, que es `cli.links` y `gui.links`) se indica con
claridad.

**Los mismos mensajes en los tres programas.** El tamaño de la caché en disco se muestra
igual en todas partes (“2 pages, 192.7 KB”; la interfaz de terminal decía “1 pages”), y lo
mismo el mensaje de una lengua que la página no tiene. En la ventana, “Open in browser” y
“Clear disk cache” dicen ahora en la línea de estado lo que han hecho. En la línea de
comandos, un error de red al buscar (`-s`) da un mensaje claro.

**Instalador.** `py-wtk-install.py --only-gui` añade solo la ventana (`py-wtk (GUI)`) al
menú de aplicaciones; si una ejecución anterior añadió la versión de terminal y la línea de
comandos, sus entradas se quitan.

**Por dentro.** El código que cada uno de los tres programas tenía por su cuenta (el
historial de Atrás y Adelante, los enlaces, los mensajes, la caché en disco, las opciones
comunes) está ahora en un solo lugar, `pywtk/common.py`, y el dibujo de las listas y la
línea de comandos son más sencillos. Las entradas se muestran exactamente como antes.

**Para desarrolladores.** Los scripts que generan los paquetes están ahora en `tools/` con
los demás: `python3 tools/bundle-zip.py` y `python3 tools/bundle-appimage.py`. El nuevo
`tools/icons.py` genera de nuevo todos los iconos a partir de `icons/py-wtk.svg`.

## 1.3

**Nuevo icono.** El icono tiene ahora un fondo blanco, y las letras están mejor centradas.
Los iconos de todos los tamaños (Linux, macOS, Windows y los PNG) se han generado de nuevo a
partir de él. Vuelve a ejecutar `py-wtk-install.py` para tener el nuevo icono en el menú de
aplicaciones.

Las capturas de pantalla del README están actualizadas.

## 1.2

**Enlaces en los que se puede hacer clic.** Los enlaces de las entradas funcionan ahora en
los tres programas. Un enlace a otra entrada la abre en el programa, en la lengua del enlace
(`rosa#Latin` abre “rosa” en el latín); los demás enlaces (Wikipedia, los apéndices del
Wiktionary, otros diccionarios…) se abren en el navegador. Los enlaces a páginas que aún no
existen, las notas al pie y los enlaces de edición no son activos.

- **Ventana (`py-wtk-gui`):** los enlaces llevan el color de los enlaces y se subrayan al
  pasar el ratón; un clic los abre, y la barra de estado dice adónde llevan. Arrastrar
  sobre un enlace selecciona el texto sin abrirlo. Nuevo ajuste `gui.links` (activado por
  defecto).
- **Interfaz de terminal (`py-wtk-tui`):** los enlaces son azules (subrayados sin
  colores). Un clic los abre (con el ratón activado), y la nueva tecla `L` muestra la lista
  de los enlaces de la pantalla, para abrir uno con el teclado.
- **Línea de comandos (`py-wtk`):** los enlaces son hipervínculos (OSC 8), en los que se
  puede hacer clic en la mayoría de las terminales modernas y en `less`. Solo con colores,
  de modo que `--json`, `--no-color` y la salida hacia otros programas no cambian. Nuevo
  ajuste `cli.links` (activado por omisión), para desactivarlos en las terminales que los
  muestran como caracteres extraños.

El texto de las entradas es el mismo que antes.

**Línea de comandos interactiva.** `py-wtk -i` pide una palabra tras otra (cada línea
puede llevar también opciones, como `rosa -l la`; las opciones dadas junto a `-i` valen
para todas). `Ctrl-D` o `Ctrl-C` lo terminan.

**Instalador.** `py-wtk-install.py` añade también `py-wtk (CLI)` al menú de aplicaciones,
que abre `py-wtk -i` en una terminal. Las entradas están ahora solo en las categorías
Oficina y Diccionario, para que no aparezcan dos veces en algunos menús. Vuelve a
ejecutarlo para tener la nueva entrada.

**Otros cambios.** `py-wtk-tui`, iniciado sin terminal (por ejemplo, desde un menú cuyo
emulador de terminal falta), lo dice, en lugar de fallar con un error de curses.

## 1.0

Primera versión del nuevo py-wtk: la línea de comandos, la interfaz de terminal y la
ventana, con los ajustes compartidos entre ellos, la caché en disco, el zip y la AppImage,
y `py-wtk-install.py` para añadir los programas al menú de aplicaciones.
