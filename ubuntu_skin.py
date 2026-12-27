"""
Ubuntu 26 Skin para Windows 10/11 — instalador / lanzador (ejecutable .exe)
Aplica: wallpaper Ubuntu (selector con 4 variantes + rotación opcional),
modo oscuro + acento naranja Ubuntu, tema .theme, iconos en el escritorio,
barra lateral estilo Ubuntu Dock (autohide) y barra superior estilo GNOME.
Sin administrador: todo en HKCU / %LOCALAPPDATA%. Restaura el estado previo exacto.
"""
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

APP = "Ubuntu26Skin"
APP_VERSION = "1.3.0"
VERSION = "26.04"
# (id, etiqueta visible) — archivos en assets/wallpapers/<id>.jpg, previews en assets/previews/<id>.png
WALLPAPERS = [
    ("aubergine", "Aubergine 26 (clásico)"),
    ("resolute", "Resolute (naranja intenso)"),
    ("nebula", "Nebula (medianoche)"),
    ("sahara", "Sahara (dunas)"),
]
TOPBAR_H = 34

class CURSORPOS(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
AUBERGINE = "#2C001E"
AUBERGINE2 = "#300A24"
ORANGE = "#E95420"
ORANGE_HI = "#F2703D"
TEXT = "#F7F3F0"
MUTED = "#C9B8C4"

def windows_build():
    try:
        return int(platform.version().split(".")[2])
    except Exception:
        return 0

def is_windows_11():
    # platform.release() devuelve "10" tambien en Windows 11; manda el build (>=22000 = Win11)
    return windows_build() >= 22000

def os_label():
    return f"Windows 11 (build {windows_build()})" if is_windows_11() else f"Windows 10 (build {windows_build()})"

def is_frozen():
    return getattr(sys, "frozen", False)

def base_dir():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

def assets_dir():
    return base_dir() / "assets"

def install_dir():
    d = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / APP
    d.mkdir(parents=True, exist_ok=True)
    return d

def self_command(extra=None):
    """Comando para relanzarse (exe compilado o pythonw en desarrollo)."""
    args = list(extra or [])
    if is_frozen():
        return [sys.executable] + args
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = str(pyw) if pyw.exists() else sys.executable
    return [exe, str(Path(__file__).resolve())] + args

# ---------------------------------------------------------------- registro
def reg_set(path, name, value, typ="dword"):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
        if typ == "dword":
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))
        else:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))

def reg_get(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            v, t = winreg.QueryValueEx(k, name)
            return ("dword" if t == winreg.REG_DWORD else "sz"), v
    except Exception:
        return None

def reg_delete(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except Exception:
        pass

def apply_dark_chrome(win):
    """Titulo oscuro (modo inmersivo DWM) para nuestras propias ventanas:
    asi se adaptan al tema oscuro igual que Explorer/Ajustes. Solo Win10 1903+/Win11."""
    try:
        hwnd = win if isinstance(win, int) else ctypes.windll.user32.GetAncestor(win.winfo_id(), 2)
        if not hwnd:
            return
        val = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                break
    except Exception:
        pass

def broadcast_settingchange():
    """Avisa a las apps (Explorer/temas) del cambio de color/tema sin reiniciar sesion."""
    try:
        ctypes.windll.user32.SendMessageTimeoutW(
            ctypes.c_void_p(0xFFFF), 0x001A, 0, "ImmersiveColorSet", 0x0002, 5000, None)
    except Exception:
        pass

# Valores del registro que el tema modifica: se respaldan antes de tocarlos
# para que «Restaurar» devuelva el PC exactamente a como estaba.
_BACKUP_DEFS = [
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme"),
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "SystemUsesLightTheme"),
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency"),
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AccentColor"),
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AccentColorMenu"),
    (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "ColorPrevalence"),
    (r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAcrylicOpacity"),
    (r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa"),
    (r"Control Panel\Desktop", "Wallpaper"),
    (r"Control Panel\Desktop", "WallpaperStyle"),
    (r"Control Panel\Desktop", "TileWallpaper"),
]

def backup_path():
    return install_dir() / "backup.json"

def backup_settings():
    f = backup_path()
    if f.exists():
        return  # no sobrescribir el original en aplicaciones repetidas
    data = {}
    for path, name in _BACKUP_DEFS:
        got = reg_get(path, name)
        data[f"{path}|{name}"] = list(got) if got else None
    f.write_text(json.dumps(data), encoding="utf-8")

def restore_settings(log):
    f = backup_path()
    if not f.exists():
        return False
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return False
    for key, got in data.items():
        path, name = key.split("|", 1)
        if got is None:
            reg_delete(path, name)
        else:
            reg_set(path, name, got[1], got[0])
    f.unlink()
    log("Valores originales de Windows restaurados (respaldo)")
    return True

def config_path():
    return install_dir() / "config.json"

def load_config():
    cfg = {"wallpaper_id": "aubergine", "rotate": False, "rotate_minutes": 30, "topbar": True}
    try:
        cfg.update(json.loads(config_path().read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg

def save_config(opts):
    cfg = {"wallpaper_id": opts.get("wallpaper_id", "aubergine"),
           "rotate": bool(opts.get("rotate", False)),
           "rotate_minutes": int(opts.get("rotate_minutes", 30)),
           "topbar": bool(opts.get("topbar", True))}
    try:
        config_path().write_text(json.dumps(cfg), encoding="utf-8")
    except Exception:
        pass
    return cfg

def process_name(pid):
    """Nombre del ejecutable de un PID (para no matar un PID reutilizado por otro programa)."""
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        buf = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_ulong(1024)
        ok = ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
        ctypes.windll.kernel32.CloseHandle(h)
        return Path(buf.value).name if ok else None
    except Exception:
        return None

def pid_alive(pid):
    return process_name(pid) is not None

def wallpaper_src(wallpaper_id="aubergine"):
    cands = [assets_dir() / "wallpapers" / f"{wallpaper_id}.jpg",
             assets_dir() / "wallpaper.jpg",
             assets_dir() / "wallpapers" / "aubergine.jpg"]
    for c in cands:
        if c.exists():
            return c
    return cands[0]

def wallpaper_label(wallpaper_id):
    for wid, label in WALLPAPERS:
        if wid == wallpaper_id:
            return label
    return wallpaper_id

def apply_wallpaper(log, wallpaper_id="aubergine"):
    src = wallpaper_src(wallpaper_id)
    if not src.exists():
        log(f"Wallpaper no encontrado: {src}"); return False
    dst = install_dir() / "wallpaper.jpg"
    shutil.copy2(src, dst)
    p = r"Control Panel\Desktop"
    reg_set(p, "Wallpaper", str(dst), "sz")
    reg_set(p, "WallpaperStyle", "10", "sz")   # Fill
    reg_set(p, "TileWallpaper", "0", "sz")
    SPI_SETDESKWALLPAPER = 20
    SPIF_UPDATEINIFILE, SPIF_SENDWININICHANGE = 0x01, 0x02
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, str(dst), SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE)
    log(f"Wallpaper aplicado: {wallpaper_label(wallpaper_id)} ({dst})")
    return True

def apply_dark_accent(log):
    p = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    reg_set(p, "AppsUseLightTheme", 0)
    reg_set(p, "SystemUsesLightTheme", 0)
    reg_set(p, "EnableTransparency", 1)
    accent_abgr = 0x002054E9  # #E95420 en ABGR
    reg_set(p, "AccentColor", accent_abgr)
    reg_set(p, "AccentColorMenu", accent_abgr)
    reg_set(p, "ColorPrevalence", 0)
    reg_set(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAcrylicOpacity", 1)
    if is_windows_11():
        # Barra de tareas de Win11: quitar Widgets (TaskbarDa) para un aspecto limpio tipo Ubuntu.
        # En Win10 esta clave no existe y el sistema la ignora.
        adv = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
        reg_set(adv, "TaskbarDa", 0)
        log("Ajustes especificos de Windows 11 aplicados (Widgets fuera de la barra)")
    # Archivo .theme de Ubuntu (perfil de usuario, sin admin)
    theme_path = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Themes" / "Ubuntu26.theme"
    theme_path.parent.mkdir(parents=True, exist_ok=True)
    wp_path = install_dir() / "wallpaper.jpg"
    if not wp_path.exists():
        # Si el usuario no eligio wallpaper, el .theme aun asi necesita uno valido
        src = wallpaper_src("aubergine")
        if src.exists():
            shutil.copy2(src, wp_path)
    wp = str(wp_path)
    theme_path.write_text(
        "[Theme]\r\n"
        "DisplayName=Ubuntu 26\r\n"
        f"Wallpaper={wp}\r\n"
        "WallpaperStyle=10\r\nTileWallpaper=0\r\n"
        "[VisualStyles]\r\n"
        "Path=%SystemRoot%\\resources\\Themes\\Aero\\Aero.msstyles\r\n"
        "ColorStyle=NormalColor\r\nSizeName=NormalSize\r\n"
        "[Control Panel\\Desktop]\r\n"
        f"Wallpaper={wp}\r\nWallpaperStyle=10\r\nTileWallpaper=0\r\n", encoding="utf-8-sig")
    broadcast_settingchange()
    log("Modo oscuro + acento naranja Ubuntu (#E95420) aplicados; tema Ubuntu26.theme creado")

def resolve_apps():
    pf = [os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")]
    def find(rel):
        for base in pf:
            if base and (Path(base) / rel).exists():
                return str(Path(base) / rel)
        w = shutil.which(Path(rel).name)
        return w or ""
    browser = (find(r"Mozilla Firefox\firefox.exe") or find(r"Google\Chrome\Application\chrome.exe")
               or find(r"Microsoft\Edge\Application\msedge.exe") or str(Path(os.environ.get("WINDIR", r"C:\Windows")) / "explorer.exe"))
    terminal = shutil.which("wt.exe") or str(Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    term_args = "" if Path(terminal).name.lower() == "wt.exe" else "-NoExit"
    return browser, terminal, term_args, str(windir / "explorer.exe"), str(windir / "System32" / "notepad.exe")

def app_list():
    browser, terminal, term_args, explorer, notepad = resolve_apps()
    self_cmd = self_command()
    return [
        # id, etiqueta, icono, destino, argumentos, descripcion
        ("ubuntu",   "Ubuntu 26",   "ubuntu",   self_cmd[0], " ".join(f'"{a}"' for a in self_cmd[1:]), "Ubuntu 26 Skin"),
        ("browser",  "Navegador",   "browser",  browser, "", "Navegador"),
        ("files",    "Archivos",    "files",    explorer, "", "Explorador de archivos"),
        ("terminal", "Terminal",    "terminal", terminal, term_args, "Terminal"),
        ("software", "Software",    "software", explorer, "ms-windows-store:", "Tienda de aplicaciones"),
        ("editor",   "Editor",      "editor",   notepad, "", "Editor de texto"),
        ("mail",     "Correo",      "mail",     explorer, "mailto:", "Correo"),
        # ms-calculator: funciona en Win10 y Win11 (en Win11 calc.exe es solo un stub)
        ("calc",     "Calculadora", "calc",     explorer, "ms-calculator:", "Calculadora"),
        ("settings", "Ajustes",     "settings", explorer, "ms-settings:", "Ajustes de Windows"),
        ("apps",     "Aplicaciones", "apps",    explorer, "shell:AppsFolder", "Todas las aplicaciones"),
        ("trash",    "Papelera",    "trash",    explorer, "shell:RecycleBinFolder", "Papelera de reciclaje"),
    ]

def copy_icons(log):
    src, dst = assets_dir() / "icons", install_dir() / "icons"
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.ico"):
        shutil.copy2(f, dst / f.name)
    log(f"Iconos copiados a {dst}")

def ps_shortcuts(shortcuts, log, label):
    """shortcuts: lista (ruta_lnk, destino, args, icono, descripcion, workdir)"""
    lines = ["$ws = New-Object -ComObject WScript.Shell"]
    for lnk, target, args, icon, desc, workdir in shortcuts:
        def q(s): return "'" + str(s).replace("'", "''") + "'"
        lines.append(
            f"$s = $ws.CreateShortcut({q(lnk)}); $s.TargetPath = {q(target)}; "
            f"$s.Arguments = {q(args)}; $s.IconLocation = {q(icon)}; "
            f"$s.Description = {q(desc)}; $s.WorkingDirectory = {q(workdir)}; $s.Save()")
    script = "; ".join(lines)
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    ps = windir / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    exe = str(ps) if ps.exists() else (shutil.which("powershell") or "powershell")
    r = subprocess.run([exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        log(f"AVISO ({label}): {r.stderr.strip()[:300]}")
    else:
        log(f"{label}: {len(shortcuts)} acceso(s) creado(s)")

def desktop_dir():
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
        v, _ = winreg.QueryValueEx(k, "Desktop")
    return Path(os.path.expandvars(v))

def create_desktop_icons(log):
    copy_icons(log)
    desk = desktop_dir()
    sc = []
    for _id, label, icon, target, args, desc in app_list():
        if _id == "ubuntu":
            continue  # el acceso principal va al inicio; el Dock ya es el lanzador
        sc.append((str(desk / f"{label}.lnk"), target, args,
                   f"{install_dir() / 'icons' / (icon + '.ico')},0", desc, str(Path.home())))
    ps_shortcuts(sc, log, "Iconos en el escritorio")

# ------------------------------------------------- iconos del sistema (estilo Ubuntu)
# Overrides por usuario (HKCU): se respaldan antes y se revierten al restaurar.
_SHELL_CLSID_ICONS = {
    "{645FF040-5081-101B-9F08-00AA002F954E}": "trash",     # Papelera
    "{20D04FE0-3AEA-1069-A2D8-08002B3039D3}": "pc",        # Este equipo
    "{26EE0668-A00A-44D7-B640-EBB11322DCB2}": "settings",  # Panel de control
    "{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}": "network",   # Red
    "{59031A47-3F72-44A7-91C5-55D9A3ECFAF9}": "userhome",  # Carpeta de usuario
    "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}": "pc",        # Escritorio
}
_CLASS_ICONS = {"Folder": "folder", "Directory": "folder", "exefile": "ubuntu"}
_EXT_ICONS = {}
for _e in ("txt", "md", "log", "rtf"):
    _EXT_ICONS[_e] = "editor"
for _e in ("doc", "docx"):
    _EXT_ICONS[_e] = "docx"
for _e in ("xls", "xlsx", "csv"):
    _EXT_ICONS[_e] = "xlsx"
for _e in ("ppt", "pptx"):
    _EXT_ICONS[_e] = "pptx"
_EXT_ICONS["pdf"] = "pdf"
for _e in ("jpg", "jpeg", "png", "gif", "webp", "bmp", "svg"):
    _EXT_ICONS[_e] = "pictures"
for _e in ("mp3", "wav", "flac", "ogg", "m4a"):
    _EXT_ICONS[_e] = "music"
for _e in ("mp4", "mkv", "avi", "mov", "webm", "wmv"):
    _EXT_ICONS[_e] = "videos"
for _e in ("zip", "rar", "7z", "tar", "gz"):
    _EXT_ICONS[_e] = "archive"
for _e in ("html", "htm", "url"):
    _EXT_ICONS[_e] = "browser"

def _key_exists(path):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path):
            return True
    except Exception:
        return False

def icon_override_targets():
    """(clave DefaultIcon, nombre de icono) — el icono va en el valor predeterminado (\"\"name)."""
    base = r"Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID"
    for clsid, icon in _SHELL_CLSID_ICONS.items():
        yield (f"{base}\\{clsid}\\DefaultIcon", icon)
    for cls, icon in _CLASS_ICONS.items():
        yield (f"Software\\Classes\\{cls}\\DefaultIcon", icon)
    for ext, icon in _EXT_ICONS.items():
        yield (f"Software\\Classes\\.{ext}\\DefaultIcon", icon)

def icons_backup_path():
    return install_dir() / "icons_backup.json"

def backup_icon_registry():
    f = icons_backup_path()
    if f.exists():
        return
    data = {}
    for path, _icon in icon_override_targets():
        data[path] = {"existed": _key_exists(path), "value": reg_get(path, "")}
    f.write_text(json.dumps(data), encoding="utf-8")

def restore_icon_registry(log):
    f = icons_backup_path()
    if not f.exists():
        return
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return
    for path, info in data.items():
        if not info.get("existed"):
            try:
                ctypes.windll.advapi32.RegDeleteTreeW(ctypes.c_void_p(0x80000001), path)
            except Exception:
                pass
        elif info.get("value"):
            reg_set(path, "", info["value"][1], info["value"][0])
        else:
            reg_delete(path, "")
    f.unlink()
    log("Iconos del sistema restaurados")

def refresh_shell_icons():
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
    except Exception:
        pass
    try:
        windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
        exe = windir / "System32" / "ie4uinit.exe"
        if exe.exists():
            subprocess.run([str(exe), "-show"], capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
    except Exception:
        pass

def start_menu_ubuntu_dir():
    return Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Ubuntu 26"

def taskbar_pin_dir():
    return Path(os.environ["APPDATA"]) / r"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"

def apply_system_icons(log):
    copy_icons(log)
    backup_icon_registry()
    ico_dir = install_dir() / "icons"
    count = 0
    for path, icon in icon_override_targets():
        ico = ico_dir / f"{icon}.ico"
        if ico.exists():
            reg_set(path, "", f"{ico},0", "sz")
            count += 1
    # Menu Inicio: carpeta «Ubuntu 26» con todas las apps (visible en Win10/11 al buscar)
    sm = start_menu_ubuntu_dir(); sm.mkdir(parents=True, exist_ok=True)
    sc = [(str(sm / f"{label}.lnk"), target, args, f"{ico_dir / (icon + '.ico')},0", desc, str(Path.home()))
          for _id, label, icon, target, args, desc in app_list()]
    ucmd = self_command(["--uninstall"])
    sc.append((str(sm / "Desinstalar Ubuntu 26.lnk"), ucmd[0], subprocess.list2cmdline(ucmd[1:]),
               f"{ico_dir / 'ubuntu.ico'},0", "Desinstalar Ubuntu 26 Skin", str(Path.home())))
    ps_shortcuts(sc, log, "Accesos en menu Inicio (Ubuntu 26)")
    # Barra de tareas (carpeta de anclados de Win10; en Win11 la ignora el sistema, sin danio)
    tb = taskbar_pin_dir()
    if tb.exists():
        keep = ("browser", "files", "terminal", "software", "editor", "settings")
        sc2 = [(str(tb / f"{label}.lnk"), target, args, f"{ico_dir / (icon + '.ico')},0", desc, str(Path.home()))
               for _id, label, icon, target, args, desc in app_list() if _id in keep]
        ps_shortcuts(sc2, log, "Iconos anclados en la barra de tareas")
    refresh_shell_icons()
    log(f"Iconos del sistema estilo Ubuntu: {count} asociaciones (Papelera, Este equipo, carpetas y tipos de archivo)")

def restore_system_icons(log):
    restore_icon_registry(log)
    sm = start_menu_ubuntu_dir()
    if sm.exists():
        shutil.rmtree(sm, ignore_errors=True)
    tb = taskbar_pin_dir()
    if tb.exists():
        for _id, label, *_ in app_list():
            l = tb / f"{label}.lnk"
            if l.exists():
                l.unlink()
    refresh_shell_icons()
    log("Accesos de Inicio/barra de tareas de Ubuntu eliminados")

def set_startup(enabled, log):
    startup = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup"
    lnk = startup / "UbuntuDock.lnk"
    if not enabled:
        if lnk.exists(): lnk.unlink()
        log("Inicio automático con Windows desactivado"); return
    cmd = self_command(["--dock"])
    ps_shortcuts([(str(lnk), cmd[0], " ".join(f'"{a}"' for a in cmd[1:]),
                   f"{install_dir() / 'icons' / 'ubuntu.ico'},0", "Ubuntu Dock", str(install_dir()))],
                 log, "Barra lateral al iniciar con Windows")

def dock_pid_file():
    return install_dir() / "dock.pid"

def stop_dock(log=None):
    f = dock_pid_file()
    if f.exists():
        try:
            pid = int(f.read_text().strip())
            name = (process_name(pid) or "").lower()
            if name.startswith("ubuntu26skin") or name in ("python.exe", "pythonw.exe"):
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if log: log(f"Barra lateral (Dock) cerrada [PID {pid}]")
            elif log:
                log(f"PID {pid} ya no es el Dock ({name or 'sin proceso'}); no se toca")
        except Exception:
            pass
        try: f.unlink()
        except Exception: pass

def launch_dock(log=None):
    stop_dock()
    cmd = self_command(["--dock"])
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    dock_pid_file().write_text(str(p.pid))
    if log: log(f"Barra lateral Ubuntu Dock iniciada [PID {p.pid}]")
    return p.pid

def restore_windows(log):
    stop_dock(log)
    try:
        lnk = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup" / "UbuntuDock.lnk"
        if lnk.exists(): lnk.unlink()
        desk = desktop_dir()
        for _id, label, *_ in app_list():
            l = desk / f"{label}.lnk"
            if l.exists(): l.unlink()
        log("Accesos directos y arranque automático eliminados")
    except Exception as e:
        log(f"AVISO al limpiar accesos: {e}")
    try:
        restore_system_icons(log)
    except Exception as e:
        log(f"AVISO al restaurar iconos del sistema: {e}")
    restored = restore_settings(log)
    if not restored:
        # Sin respaldo (restauracion manual): valores predeterminados razonables
        p = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        reg_set(p, "AppsUseLightTheme", 1); reg_set(p, "SystemUsesLightTheme", 1)
        if is_windows_11():
            reg_set(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa", 1)
        default_wp = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Web" / "Wallpaper" / "Windows" / "img0.jpg"
        if default_wp.exists():
            reg_set(r"Control Panel\Desktop", "Wallpaper", str(default_wp), "sz")
            ctypes.windll.user32.SystemParametersInfoW(20, 0, str(default_wp), 0x03)
    else:
        prev = reg_get(r"Control Panel\Desktop", "Wallpaper")
        if prev and prev[1]:
            ctypes.windll.user32.SystemParametersInfoW(20, 0, str(prev[1]), 0x03)
    broadcast_settingchange()
    theme = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Themes" / "Ubuntu26.theme"
    if theme.exists(): theme.unlink()
    for junk in ("config.json", "last_rotate.txt"):
        try: (install_dir() / junk).unlink()
        except Exception: pass
    log("Windows restaurado: valores originales, sin Dock ni iconos Ubuntu")

UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Ubuntu26Skin"

def register_uninstaller(log):
    """Registra el desinstalador en Configuracion > Aplicaciones (HKCU, sin admin)."""
    try:
        ico = install_dir() / "icons" / "ubuntu.ico"
        if not ico.exists():
            src = assets_dir() / "icons" / "ubuntu.ico"
            if src.exists():
                ico.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, ico)
        ustr = subprocess.list2cmdline(self_command(["--uninstall"]))
        reg_set(UNINSTALL_KEY, "DisplayName", "Ubuntu 26 Skin (Windows 10/11)", "sz")
        reg_set(UNINSTALL_KEY, "DisplayVersion", APP_VERSION, "sz")
        reg_set(UNINSTALL_KEY, "Publisher", "Ubuntu26Skin", "sz")
        reg_set(UNINSTALL_KEY, "UninstallString", ustr, "sz")
        reg_set(UNINSTALL_KEY, "QuietUninstallString", ustr, "sz")
        reg_set(UNINSTALL_KEY, "DisplayIcon", f"{ico},0", "sz")
        log("Desinstalador registrado en Configuracion > Aplicaciones")
    except Exception as e:
        log(f"AVISO: no se pudo registrar el desinstalador: {e}")

def schedule_self_delete():
    """Borra el propio .exe cuando este proceso termine (un .exe en ejecucion no se puede borrar)."""
    if not is_frozen():
        return False
    exe = str(Path(sys.executable))
    q = exe.replace(chr(39), chr(39) + chr(39))
    script = (
        f"$f = '{q}'; $w = {os.getpid()}; "
        f"while (Get-Process -Id $w -ErrorAction SilentlyContinue) {{ Start-Sleep -Milliseconds 200 }}; "
        f"for ($i = 0; $i -lt 40; $i++) {{ Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue; "
        f"if (-not (Test-Path -LiteralPath $f)) {{ break }}; Start-Sleep -Milliseconds 500 }}")
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    ps = windir / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    exe_ps = str(ps) if ps.exists() else (shutil.which("powershell") or "powershell")
    try:
        # Sin DETACHED_PROCESS: PowerShell no arranca bien con esa flag + CREATE_NO_WINDOW
        subprocess.Popen([exe_ps, "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                         close_fds=True)
        return True
    except Exception:
        return False

def uninstall_all(log, delete_exe=False):
    """Desinstalacion completa: restaura Windows, quita accesos/iconos, borra la
    carpeta de instalacion y la entrada en Aplicaciones. Opcionalmente borra el .exe."""
    restore_windows(log)
    try:
        ctypes.windll.advapi32.RegDeleteTreeW(ctypes.c_void_p(0x80000001), UNINSTALL_KEY)
        log("Entrada de desinstalacion eliminada de Configuracion > Aplicaciones")
    except Exception:
        pass
    d = install_dir()
    shutil.rmtree(d, ignore_errors=True)
    if not d.exists():
        log(f"Carpeta de instalacion eliminada: {d}")
    if delete_exe and schedule_self_delete():
        log("El ejecutable se borrara automaticamente al cerrarse el programa")
    log("Ubuntu 26 Skin desinstalado por completo. Hasta pronto.")

def apply_all(opts, log):
    try:
        backup_settings()
    except Exception as e:
        log(f"AVISO: no se pudo respaldar la configuracion previa: {e}")
    def step(label, fn):
        try:
            return fn()
        except Exception as e:
            log(f"ERROR en {label}: {e}")
            return None
    if opts.get("wallpaper"):
        step("wallpaper", lambda: apply_wallpaper(log, opts.get("wallpaper_id", "aubergine")))
    if opts.get("dark"):
        step("tema oscuro", lambda: apply_dark_accent(log))
    if opts.get("icons"):
        step("iconos", lambda: create_desktop_icons(log))
    if opts.get("sysicons"):
        step("iconos del sistema", lambda: apply_system_icons(log))
    step("desinstalador", lambda: register_uninstaller(log))
    save_config(opts)
    if opts.get("startup"):
        step("inicio automatico", lambda: set_startup(True, log))
    if opts.get("dock"):
        if not opts.get("icons"):
            step("iconos", lambda: copy_icons(log))
        step("barra lateral", lambda: launch_dock(log))
    log("Tema Ubuntu 26 aplicado correctamente.")

# ---------------------------------------------------------------- Dock
class Dock:
    W, STRIP = 72, 6

    def __init__(self):
        self.cfg = load_config()
        self.autohide = os.environ.get("UBUNTU_DOCK_AUTOHIDE", "1") == "1"
        self.topbar_enabled = bool(self.cfg.get("topbar", True))
        self.root = tk.Tk()
        self.root.title("Ubuntu Dock")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.top_offset = TOPBAR_H if self.topbar_enabled else 0
        self.expanded = not self.autohide
        self.tip = None
        self.running = set()
        self.indicators = {}
        self._leave_since = None
        self._last_clock = ""
        self._last_rotate_check = 0.0
        self._build()
        if self.topbar_enabled:
            self._build_topbar()
        self._place()
        self.root.update_idletasks()
        apply_dark_chrome(self.root)
        if self.topbar_enabled and hasattr(self, "topbar"):
            apply_dark_chrome(self.topbar)
        self.root.after(120, self._poll)
        self.root.mainloop()

    def _icon(self, name, size):
        p = assets_dir() / "icons" / f"{name}.png"
        if not p.exists():
            return None
        img = tk.PhotoImage(file=str(p))
        factor = max(1, -(-256 // size))  # ceil(256/size)
        return img.subsample(factor, factor) if factor > 1 else img

    def _build_topbar(self):
        bar = tk.Toplevel(self.root)
        bar.overrideredirect(True)
        bar.attributes("-topmost", True)
        bar.geometry(f"{self.screen_w}x{TOPBAR_H}+0+0")
        bar.configure(bg=AUBERGINE2)
        try:
            bar.attributes("-alpha", 0.97)
        except Exception:
            pass
        tk.Button(bar, text="  ☰  Actividades  ", bg=AUBERGINE2, fg=TEXT, activebackground="#4A1540",
                  activeforeground="white", bd=0, highlightthickness=0, cursor="hand2",
                  font=("Segoe UI", 10), command=self._open_start).pack(side="left", fill="y", padx=(2, 0))
        tk.Label(bar, text="Ubuntu 26", bg=AUBERGINE2, fg=ORANGE_HI,
                 font=("Segoe UI", 10, "bold"), padx=10).pack(side="left", fill="y")
        self.clock_lbl = tk.Label(bar, text="", bg=AUBERGINE2, fg=TEXT,
                                  font=("Segoe UI", 10), padx=12)
        self.clock_lbl.pack(side="right", fill="y")
        tk.Label(bar, text="●", bg=AUBERGINE2, fg=ORANGE, padx=4).pack(side="right", fill="y")
        self.topbar = bar

    def _open_start(self):
        try:
            VK_LWIN, KEYUP = 0x5B, 0x0002
            ctypes.windll.user32.keybd_event(VK_LWIN, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_LWIN, 0, KEYUP, 0)
        except Exception:
            pass

    def _build(self):
        self.frame = tk.Frame(self.root, bg=AUBERGINE2, width=self.W, height=self.screen_h)
        self.frame.pack(fill="both", expand=True)
        self.frame.pack_propagate(False)
        self.frame.bind("<Button-3>", self._menu)
        apps = app_list()
        order = [a for a in apps if a[0] not in ("settings", "trash", "apps")]
        bottom = [a for a in apps if a[0] in ("settings", "apps", "trash")]
        self.photos = []
        def add(app, big=False):
            _id, label, icon, target, args, _desc = app
            btn = tk.Button(self.frame, bg=AUBERGINE2, activebackground="#4A1540", bd=0,
                            highlightthickness=0, cursor="hand2", padx=0, pady=0,
                            command=lambda t=target, a=args, i=_id: self._launch(i, t, a))
            img = self._icon(icon, 48)
            if img: btn.config(image=img); self.photos.append(img)
            btn.pack(pady=(10 if big else 5, 1), padx=8)
            btn.bind("<Enter>", lambda e, lbl=label, b=btn: self._show_tip(lbl, b))
            btn.bind("<Leave>", lambda e: self._hide_tip())
            ind = tk.Label(self.frame, text="●", fg=AUBERGINE2, bg=AUBERGINE2, font=("Segoe UI", 7))
            ind.pack(pady=(0, 2))
            self.indicators[_id] = ind
            return btn
        for i, app in enumerate(order):
            add(app, big=(i == 0))
        tk.Frame(self.frame, bg="#6B2A5C", height=1).pack(fill="x", padx=12, pady=8)
        for app in bottom:
            add(app)
        self.frame.pack(side="left", fill="y")

    def _mark_running(self, _id):
        self.running.add(_id)
        ind = self.indicators.get(_id)
        if ind:
            try: ind.config(fg=ORANGE)
            except Exception: pass

    def _launch(self, _id, target, args):
        self._mark_running(_id)
        if _id == "ubuntu":
            subprocess.Popen(self_command())
            return
        if args and target.lower().endswith("explorer.exe"):
            subprocess.Popen([target, args]); return
        cmd = [target] + ([args] if args else [])
        try:
            subprocess.Popen(cmd)
        except Exception:
            subprocess.Popen([os.environ.get("WINDIR", r"C:\Windows") + r"\explorer.exe", target])

    def _menu(self, event):
        m = tk.Menu(self.root, tearoff=0, bg="#1A0A14", fg=TEXT, activebackground=ORANGE, activeforeground="white",
                    bd=0, font=("Segoe UI", 10))
        m.add_command(label="Siempre visible", command=lambda: self._set_autohide(False))
        m.add_command(label="Autohide (mostrar al tocar el borde)", command=lambda: self._set_autohide(True))
        m.add_separator()
        m.add_command(label="Abrir ajustes de Ubuntu 26", command=lambda: subprocess.Popen(self_command()))
        m.add_separator()
        m.add_command(label="Cerrar barra lateral", command=self.root.destroy)
        m.post(event.x_root, event.y_root)

    def _set_autohide(self, value):
        self.autohide = value
        self.expanded = not value
        self._leave_since = None
        self._place()

    def _show_tip(self, text, btn):
        if not self.expanded:
            return
        self._hide_tip()
        t = tk.Toplevel(self.root); t.overrideredirect(True); t.attributes("-topmost", True)
        tk.Label(t, text="  " + text + "  ", bg="#1A0A14", fg=TEXT,
                 font=("Segoe UI", 10), padx=4, pady=3).pack()
        x = self.W + 6
        y = btn.winfo_rooty() + btn.winfo_height() // 2 - 14
        t.geometry(f"+{x}+{y}")
        t.update_idletasks()
        apply_dark_chrome(t)
        self.tip = t

    def _hide_tip(self):
        if self.tip:
            try: self.tip.destroy()
            except Exception: pass
            self.tip = None

    def _place(self):
        w = self.W if self.expanded else self.STRIP
        h = self.screen_h - self.top_offset
        self.root.geometry(f"{w}x{h}+0+{self.top_offset}")
        self.root.attributes("-alpha", 0.97 if self.expanded else 0.85)
        # strip indicator colour when collapsed
        self.root.configure(bg=ORANGE if not self.expanded else AUBERGINE2)

    def _cursor_x(self):
        p = CURSORPOS()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
        return p.x

    def _maybe_rotate(self):
        if not self.cfg.get("rotate"):
            return
        try:
            now = time.time()
            last_f = install_dir() / "last_rotate.txt"
            last = float(last_f.read_text().strip()) if last_f.exists() else 0.0
            interval = int(self.cfg.get("rotate_minutes", 30)) * 60
            if now - last < interval:
                return
            ids = [w for w, _ in WALLPAPERS]
            cur = self.cfg.get("wallpaper_id", "aubergine")
            nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0]
            if apply_wallpaper(lambda m: None, nxt):
                self.cfg["wallpaper_id"] = nxt
                save_config({**self.cfg, "wallpaper_id": self.cfg.get("wallpaper_id", "aubergine"),
                             "rotate": True, "topbar": self.topbar_enabled})
                last_f.write_text(str(now))
        except Exception:
            pass

    def _poll(self):
        try:
            if self.topbar_enabled and hasattr(self, "clock_lbl"):
                txt = datetime.now().strftime("%H:%M   %d/%m/%Y")
                if txt != self._last_clock:
                    self._last_clock = txt
                    self.clock_lbl.config(text=txt)
            now = time.time()
            if now - self._last_rotate_check > 60:
                self._last_rotate_check = now
                self._maybe_rotate()
            if self.autohide:
                x = self._cursor_x()
                if not self.expanded and x <= 8:
                    self.expanded = True; self._leave_since = None; self._place()
                elif self.expanded and x > self.W + 6:
                    if self._leave_since is None:
                        self._leave_since = now
                    elif now - self._leave_since > 0.8:
                        self.expanded = False; self._leave_since = None
                        self._hide_tip(); self._place()
                else:
                    self._leave_since = None
        except Exception:
            pass
        self.root.after(150, self._poll)

# ---------------------------------------------------------------- GUI principal
class MainGui:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"Ubuntu {VERSION} — Skin para Windows 10/11 · v{APP_VERSION}")
        self.root.geometry("860x580")
        self.root.minsize(760, 520)
        self.root.configure(bg=AUBERGINE)
        self.vars = {}
        self._build()
        self.root.update_idletasks()
        apply_dark_chrome(self.root)
        self.root.mainloop()

    def _build(self):
        # Cabecera
        head = tk.Frame(self.root, bg=ORANGE); head.pack(fill="x")
        inner = tk.Frame(head, bg=ORANGE); inner.pack(fill="x", padx=20, pady=14)
        try:
            logo = tk.PhotoImage(file=str(assets_dir() / "icons" / "ubuntu.png")).subsample(4, 4)
            self._logo = logo
            tk.Label(inner, image=logo, bg=ORANGE).pack(side="left", padx=(0, 12))
        except Exception:
            pass
        tk.Label(inner, text=f"Ubuntu {VERSION}", bg=ORANGE, fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(inner, text=f"Skin para Windows 10 y 11 · {os_label()} detectado · wallpaper · tema oscuro · iconos · Dock",
                 bg=ORANGE, fg="#FFE3D6", font=("Segoe UI", 10)).pack(anchor="w")

        body = tk.Frame(self.root, bg=AUBERGINE); body.pack(fill="both", expand=True, padx=20, pady=14)

        # Vista previa
        prev = tk.LabelFrame(body, text=" Vista previa ", bg=AUBERGINE2, fg=TEXT, font=("Segoe UI", 10, "bold"))
        prev.pack(fill="both", expand=True)
        self.preview = tk.Canvas(prev, bg="#1A0A14", highlightthickness=0)
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)
        self.preview.bind("<Configure>", self._on_configure)
        self._after_id = None
        self._wp_img = None
        self._load_preview("aubergine")

        # Selector de wallpaper (los JPG no cargan en Tk: se usan previews PNG)
        sel = tk.Frame(body, bg=AUBERGINE); sel.pack(fill="x", pady=(6, 2))
        tk.Label(sel, text="Wallpaper:", bg=AUBERGINE, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(side="left")
        self.wp_var = tk.StringVar(value=WALLPAPERS[0][1])
        om = tk.OptionMenu(sel, self.wp_var, *[lbl for _, lbl in WALLPAPERS],
                           command=lambda _v: self._on_wallpaper_pick())
        om.config(bg=AUBERGINE2, fg=TEXT, activebackground="#4A1540", highlightthickness=0,
                  bd=0, font=("Segoe UI", 11), indicatoron=1)
        om["menu"].config(bg="#1A0A14", fg=TEXT, activebackground=ORANGE, activeforeground="white", bd=0)
        om.pack(side="left", fill="x", expand=True, padx=8)

        # Opciones
        opts = [
            ("wallpaper", "Aplicar wallpaper de Ubuntu", True),
            ("dark", "Modo oscuro + acento naranja Ubuntu", True),
            ("dock", "Barra lateral Ubuntu Dock (autohide, boton derecho = opciones)", True),
            ("topbar", "Barra superior estilo Ubuntu (Actividades + reloj)", True),
            ("rotate", "Rotar wallpapers automaticamente (cada 30 min)", False),
            ("icons", "Iconos en el escritorio", True),
            ("sysicons", "Iconos del sistema estilo Ubuntu (Papelera, carpetas, Inicio, tipos de archivo)", True),
            ("startup", "Iniciar la barra lateral con Windows", True),
        ]
        for key, label, default in opts:
            v = tk.BooleanVar(value=default); self.vars[key] = v
            cb = tk.Checkbutton(body, text=label, variable=v, bg=AUBERGINE, fg=TEXT,
                                activebackground=AUBERGINE, activeforeground=TEXT,
                                selectcolor=AUBERGINE2, font=("Segoe UI", 11), anchor="w")
            cb.pack(fill="x", pady=1)

        # Botones
        btns = tk.Frame(body, bg=AUBERGINE); btns.pack(fill="x", pady=(10, 4))
        self._apply_btn = tk.Button(btns, text="Aplicar tema Ubuntu", command=self._apply, bg=ORANGE, fg="white",
                  activebackground=ORANGE_HI, font=("Segoe UI", 12, "bold"), bd=0, padx=18, pady=9)
        self._apply_btn.pack(side="left")
        self._applying = False
        tk.Button(btns, text="Abrir / cerrar Dock", command=lambda: self._toggle_dock(), bg="#4A1540", fg=TEXT,
                  activebackground="#6B2A5C", font=("Segoe UI", 11), bd=0, padx=14, pady=9).pack(side="left", padx=10)
        self._uninstall_btn = tk.Button(btns, text="Desinstalar", command=self._uninstall, bg="#7A1F2B", fg=TEXT,
                  activebackground="#9C2A3A", font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=9)
        self._uninstall_btn.pack(side="right", padx=(10, 0))
        tk.Button(btns, text="Restaurar Windows", command=self._restore, bg="#5A2438", fg=TEXT,
                  activebackground="#7A3049", font=("Segoe UI", 11), bd=0, padx=14, pady=9).pack(side="right")

        # Registro
        lf = tk.LabelFrame(body, text=" Registro ", bg=AUBERGINE, fg=MUTED, font=("Segoe UI", 9))
        lf.pack(fill="both", expand=False, pady=(6, 0))
        self.logbox = tk.Text(lf, height=6, bg="#1A0A14", fg="#E8D8E2", insertbackground=TEXT,
                              font=("Consolas", 9), bd=0, state="disabled")
        self.logbox.pack(fill="both", expand=True, padx=6, pady=6)
        self.log(f"Sistema detectado: {os_label()} (compatible con Windows 10 y Windows 11)")
        self.log("Listo. Pulsa «Aplicar tema Ubuntu». No requiere administrador.")

    def _selected_wallpaper_id(self):
        for wid, lbl in WALLPAPERS:
            if lbl == self.wp_var.get():
                return wid
        return "aubergine"

    def _load_preview(self, wallpaper_id):
        self._wp_img = None
        for cand in (assets_dir() / "previews" / f"{wallpaper_id}.png",
                     assets_dir() / "previews" / "aubergine.png"):
            if cand.exists():
                try:
                    self._wp_img = tk.PhotoImage(file=str(cand))
                    break
                except Exception:
                    pass

    def _on_wallpaper_pick(self):
        self._load_preview(self._selected_wallpaper_id())
        self._draw_preview()

    def _on_configure(self, _event=None):
        if self._after_id:
            try: self.root.after_cancel(self._after_id)
            except Exception: pass
        self._after_id = self.root.after(120, self._draw_preview)

    def _draw_preview(self):
        self._after_id = None
        c = self.preview; w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 120)
        c.delete("all")
        x0, y0 = 30, 16; x1, y1 = w - 30, h - 34
        c.create_rectangle(x0, y0, x1, y1, fill="#15060F", outline="#6B2A5C", width=2)
        if self._wp_img:
            img = self._wp_img
            aw, ah = max(x1 - x0 - 26, 1), max(y1 - y0, 1)
            import math as _m
            factor = max(1, _m.ceil(img.width() / aw), _m.ceil(img.height() / ah))
            thumb = img.subsample(factor, factor) if factor > 1 else img
            c.create_image(x0 + 26, y0, anchor="nw", image=thumb)
            self._thumb = thumb
        # animated top bar + dock (resumen de la UI Ubuntu)
        c.create_rectangle(x0, y0, x1, y0 + 12, fill=AUBERGINE2, outline="")
        c.create_text(x0 + 40, y0 + 6, text="Actividades", fill=MUTED, font=("Segoe UI", 7))
        c.create_rectangle(x0, y0, x0 + 26, y1, fill=AUBERGINE2, outline="")
        for i, col in enumerate([ORANGE, "#F28C28", "#FFC53D", "#2EA3D8", "#8A8D93"]):
            cy = y0 + 18 + i * 34
            c.create_oval(x0 + 6, cy, x0 + 20, cy + 14, fill=col, outline="")
        c.create_rectangle(x0, y1 - 14, x1, y1, fill="#1E0A16", outline="")
        c.create_text((x0 + x1) // 2, y1 - 7, text=f"{os_label()}  ·  Ubuntu 26", fill=MUTED, font=("Segoe UI", 8))
        c.create_text((x0 + x1) // 2, (y0 + y1) // 2, text="Ubuntu 26", fill="white",
                      font=("Segoe UI", 20, "bold"))

    def log(self, msg):
        line = f"[{datetime.now():%H:%M:%S}] {msg}\n"
        try:
            self.logbox.config(state="normal"); self.logbox.insert("end", line)
            self.logbox.see("end"); self.logbox.config(state="disabled")
        except Exception:
            print(line, end="")

    def _apply(self):
        if self._applying:
            return
        opts = {k: v.get() for k, v in self.vars.items()}
        opts["wallpaper_id"] = self._selected_wallpaper_id()
        opts["rotate_minutes"] = 30
        self._applying = True
        self._apply_btn.config(state="disabled", text="Aplicando…")

        def worker():
            ok, err = True, None
            try:
                apply_all(opts, lambda m: self.root.after(0, lambda msg=m: self.log(msg)))
            except Exception as e:
                ok, err = False, e
            self.root.after(0, lambda: self._apply_done(ok, err))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_done(self, ok, err):
        self._applying = False
        self._apply_btn.config(state="normal", text="Aplicar tema Ubuntu")
        if ok:
            messagebox.showinfo("Ubuntu 26", "Tema Ubuntu aplicado.\nLa barra lateral aparece al pasar el ratón por el borde izquierdo.", parent=self.root)
        else:
            self.log(f"ERROR: {err}")
            messagebox.showerror("Ubuntu 26", f"Error al aplicar el tema:\n{err}", parent=self.root)

    def _restore(self):
        if messagebox.askyesno("Ubuntu 26", "¿Restaurar el aspecto que tenias antes de aplicar Ubuntu 26?", parent=self.root):
            try:
                restore_windows(self.log)
                messagebox.showinfo("Ubuntu 26", "Windows restaurado.", parent=self.root)
            except Exception as e:
                self.log(f"ERROR: {e}")

    def _uninstall(self):
        if self._applying:
            return
        if not messagebox.askyesno(
                "Desinstalar Ubuntu 26",
                "Esto deshara el tema Ubuntu por completo:\n"
                "• Restaura tu configuracion original de Windows\n"
                "• Quita la barra lateral, iconos, accesos y arranque automatico\n"
                "• Borra la carpeta de datos del tema\n\n"
                "¿Continuar?",
                parent=self.root):
            return
        delete_exe = False
        if is_frozen() and messagebox.askyesno(
                "Eliminar ejecutable",
                f"¿Borrar tambien el archivo {Path(sys.executable).name}?\n"
                "Se eliminara automaticamente cuando el programa se cierre.",
                parent=self.root):
            delete_exe = True
        self._applying = True
        self._apply_btn.config(state="disabled")
        self._uninstall_btn.config(state="disabled", text="Desinstalando…")

        def worker():
            uninstall_all(lambda m: self.root.after(0, lambda msg=m: self.log(msg)), delete_exe=delete_exe)
            self.root.after(0, self._uninstall_done)

        threading.Thread(target=worker, daemon=True).start()

    def _uninstall_done(self):
        self._applying = False
        messagebox.showinfo("Ubuntu 26", "Ubuntu 26 Skin ha sido desinstalado.\nEl programa se cerrara ahora.", parent=self.root)
        self.root.destroy()

    def _toggle_dock(self):
        f = dock_pid_file()
        alive = False
        if f.exists():
            try:
                alive = pid_alive(int(f.read_text().strip()))
            except Exception:
                alive = False
        if alive:
            stop_dock(self.log)
        else:
            if f.exists():
                try: f.unlink()
                except Exception: pass
            copy_icons(self.log); launch_dock(self.log)

def main():
    args = sys.argv[1:]
    if "--version" in args:
        print(f"Ubuntu26Skin_Windows10_11 {APP_VERSION} (Ubuntu {VERSION})"); return
    if "--dock" in args:
        Dock(); return
    if "--apply" in args:
        wp_id = "aubergine"
        if "--wallpaper" in args:
            i = args.index("--wallpaper")
            if i + 1 < len(args):
                wp_id = args[i + 1]
        print_lambda = lambda m: print(m, flush=True)
        apply_all({"wallpaper": True, "dark": True, "dock": True, "topbar": True,
                   "rotate": False, "wallpaper_id": wp_id, "icons": True, "sysicons": True, "startup": True}, print_lambda)
        return
    if "--restore" in args:
        restore_windows(lambda m: print(m, flush=True)); return
    if "--uninstall" in args:
        # Lo invoca \"Configuracion > Aplicaciones\" o el acceso de Inicio.
        # Borra el .exe al terminar salvo que se pase --keep-exe (solo ejecutable compilado).
        uninstall_all(lambda m: print(m, flush=True),
                      delete_exe=("--keep-exe" not in args))
        return
    MainGui()

if __name__ == "__main__":
    main()
