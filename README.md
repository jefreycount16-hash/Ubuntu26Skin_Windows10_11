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

## Descargar e instalar (fácil)

1. Pulsa el botón **Descargar** de arriba (o ve a la pestaña **Releases** de este repo y descarga `Ubuntu26Skin_Windows10_11.exe`).
2. Ejecuta el .exe — **no necesita permisos de administrador**.
3. Marca lo que quieras (wallpaper, modo oscuro, Dock, iconos, inicio automático) y pulsa **«Aplicar tema Ubuntu»**.
4. Pasa el ratón por el **borde izquierdo** de la pantalla para desplegar la barra lateral (Dock) estilo Ubuntu.

Enlace directo de descarga (siempre la última versión):
`https://github.com/jefreycount16-hash/Ubuntu26Skin_Windows10_11/releases/latest/download/Ubuntu26Skin_Windows10_11.exe`

## Qué incluye

- **Wallpaper Ubuntu 26** en 4K (degradado aubergine `#2C001E` → naranja `#E95420`, generado por código).
- **Tema oscuro + acento naranja Ubuntu** y archivo `Ubuntu26.theme`.
- **Barra lateral Ubuntu Dock** con autohide: Ubuntu, Navegador, Archivos, Terminal, Software, Editor, Correo, Calculadora, Ajustes y Papelera.
- **Iconos estilo Yaru** (.ico) en el escritorio para las apps principales.
- **Compatible con Windows 10 y Windows 11**: en Win11 aplica además ajustes propios (Widgets fuera de la barra de tareas, calculadora vía `ms-calculator:`).
- Botón **«Restaurar Windows»** para volver al aspecto original cuando quieras.

## Restaurar / desinstalar

Abre el programa y pulsa **«Restaurar Windows»**: quita la barra lateral, los iconos, el arranque automático, vuelve al tema claro y al fondo predeterminado.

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
