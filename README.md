<p align="center">
  <img src="assets/icons/ubuntu.png" width="96" alt="Ubuntu 26">
</p>

<h1 align="center">Ubuntu26Skin_Windows10_11</h1>

<p align="center">Tema skin Ubuntu 26 para <b>Windows 10 y Windows 11</b> en un solo .exe:<br>
wallpaper Ubuntu · modo oscuro con acento naranja · iconos estilo Yaru · barra lateral Ubuntu Dock</p>

<p align="center">
  <a href="https://github.com/jefreycount16-hash/Ubuntu26Skin_Windows10_11/releases/latest/download/Ubuntu26Skin_Windows10_11.exe">
    <img src="https://img.shields.io/badge/Descargar-Ubuntu26Skin_Windows10_11.exe-E95420?style=for-the-badge&logo=windows" alt="Descargar exe">
  </a>
</p>

![Wallpaper Ubuntu 26](assets/wallpaper.jpg)

## Novedades de la v1.2.0

- **Las ventanas se adaptan al tema**: al aplicar, Windows activa el modo oscuro del sistema (Explorer, Inicio, Ajustes y apps oscuras cambian al instante, con aviso a todo el sistema) y las ventanas del propio skin usan marco oscuro DWM. Al restaurar, todo vuelve a tu estado anterior.
- **Todos los iconos con estilo Ubuntu**, no solo los del escritorio: Papelera, Este equipo, carpetas de usuario/red/escritorio, carpeta genérica y tipos de archivo más comunes (documentos, imágenes, música, vídeo, PDF, TXT, ZIP, HTML, EXE…) en estilo Yaru (por usuario, sin tocar archivos del sistema).
- **Menú Inicio**: carpeta «Ubuntu 26» con todas las apps y sus iconos (búscalas desde Inicio), y accesos anclados en la barra de tareas (Windows 10).
- Todo es **reversible**: «Restaurar Windows» deshace también los iconos del sistema (se respaldan antes de cambiarlos).

![Iconos del sistema estilo Ubuntu](assets/icons2_contact.png)

## Novedades de la v1.1.0

- **4 wallpapers Ubuntu 26** con selector en la ventana principal: Aubergine (clásico), Resolute (naranja), Nebula (medianoche estrellada) y Sahara (dunas) — y **rotación automática opcional** cada 30 minutos, como los fondos programados de GNOME.
- **Barra superior estilo Ubuntu/GNOME**: botón «Actividades» (abre el Inicio de Windows), marca Ubuntu 26 y reloj en vivo.
- **Dock mejorado**: botón «Aplicaciones» (rejilla 3×3, `shell:AppsFolder`), indicadores de apps en ejecución, menú contextual con botón derecho (siempre visible / autohide / cerrar) y cierre suave con retardo al salir el ratón.
- **Restauración exacta**: antes de aplicar, se respaldan tus valores originales (tema, acento, fondo…) y «Restaurar Windows» los devuelve tal cual.
- Correcciones: la vista previa ahora muestra el wallpaper real (antes el JPG no cargaba en Tk), la aplicación corre en segundo plano sin congelar la ventana ni mostrar consolas de PowerShell, el tema `.theme` es válido en Windows 10/11, y el cierre del Dock verifica que el proceso sea realmente el Dock.

![Los 4 wallpapers de la v1.1.0](assets/wallpapers_contact.png)

## Descargar e instalar (fácil)

1. Pulsa el botón **Descargar** de arriba (o ve a la pestaña **Releases** de este repo y descarga `Ubuntu26Skin_Windows10_11.exe`).
2. Ejecuta el .exe — **no necesita permisos de administrador**.
3. Marca lo que quieras (wallpaper, modo oscuro, Dock, iconos, inicio automático) y pulsa **«Aplicar tema Ubuntu»**.
4. Pasa el ratón por el **borde izquierdo** de la pantalla para desplegar la barra lateral (Dock) estilo Ubuntu.

Enlace directo de descarga (siempre la última versión):
`https://github.com/jefreycount16-hash/Ubuntu26Skin_Windows10_11/releases/latest/download/Ubuntu26Skin_Windows10_11.exe`

## Qué incluye

- **4 wallpapers Ubuntu 26** en 4K a elegir (Aubergine, Resolute, Nebula y Sahara, generados por código) con **rotación automática opcional** cada 30 minutos.
- **Tema oscuro + acento naranja Ubuntu** y archivo `Ubuntu26.theme`.
- **Barra lateral Ubuntu Dock** con autohide: Ubuntu, Navegador, Archivos, Terminal, Software, Editor, Correo, Calculadora, Ajustes, Aplicaciones y Papelera — con indicadores de ejecución y menú contextual.
- **Barra superior estilo GNOME**: «Actividades», marca Ubuntu 26 y reloj (opcional).
- **Iconos estilo Yaru** (.ico) en el escritorio, menú Inicio, barra de tareas y en todo el sistema (Papelera, Este equipo, carpetas y tipos de archivo).
- **Ventanas adaptadas al tema**: modo oscuro del sistema al aplicar (y restauración exacta al revertir).
- **Compatible con Windows 10 y Windows 11**: en Win11 aplica además ajustes propios (Widgets fuera de la barra de tareas, calculadora vía `ms-calculator:`).
- Botón **«Restaurar Windows»** para volver al aspecto original cuando quieras.

## Restaurar / desinstalar

Abre el programa y pulsa **«Restaurar Windows»**: quita la barra lateral, los iconos, el arranque automático y devuelve tus valores originales de tema/acento/fondo (respaldo creado al aplicar). Si no había respaldo, vuelve al tema claro y al fondo predeterminado.

## Para desarrolladores: compilar desde el código

Requisitos: Python 3.10+ y conexión para instalar Pillow/PyInstaller una sola vez.

```bat
pip install pillow pyinstaller
build.bat
```

`build.bat` genera el wallpaper y los iconos (`make_assets.py`) y compila el ejecutable en `dist\Ubuntu26Skin_Windows10_11.exe`.

Archivos principales:

| Archivo | Descripción |
| --- | --- |
| `ubuntu_skin.py` | Aplicación: instalador gráfico, Dock (`--dock`) y modo `--restore` |
| `make_assets.py` | Genera `assets/wallpaper.jpg` e iconos PNG/ICO |
| `build.bat` | Compila el .exe con PyInstaller |
| `assets/` | Wallpaper e iconos incluidos |

## Notas

- Todo se aplica por usuario (registro HKCU y `%LOCALAPPDATA%`); no modifica archivos del sistema.
- El Dock se puede abrir/cerrar desde la ventana principal («Abrir / cerrar Dock»).
