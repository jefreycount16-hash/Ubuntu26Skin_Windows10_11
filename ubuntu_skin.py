"""
Ubuntu 26 Skin para Windows 10 — instalador / lanzador (ejecutable .exe)
Aplica: wallpaper Ubuntu, modo oscuro + acento naranja Ubuntu, tema .theme,
iconos en el escritorio y barra lateral estilo Ubuntu Dock (autohide).
Sin administrador: todo en HKCU / %LOCALAPPDATA%.
"""
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

APP = "Ubuntu26Skin"
VERSION = "26.04"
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

def apply_wallpaper(log):
    src = assets_dir() / "wallpaper.jpg"
    if not src.exists():
        log("Wallpaper no encontrado en assets/wallpaper.jpg"); return False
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
    log(f"Wallpaper aplicado: {dst}")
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
    wp = str(install_dir() / "wallpaper.jpg")
    theme_path.write_text(
        "[Theme]\r\n"
        "DisplayName=Ubuntu 26\r\n"
        f"Wallpaper={wp}\r\n"
        "WallpaperStyle=10\r\nTileWallpaper=0\r\n"
        "ColorScheme=Ubuntu26\r\n"
        "[Control Panel\\Desktop]\r\n"
        f"Wallpaper={wp}\r\nWallpaperStyle=10\r\nTileWallpaper=0\r\n", encoding="utf-8")
    ctypes.windll.user32.SystemParametersInfoW(0x001A, 0, None, 0x03)  # SPI_SETDESKWALLPAPER-ish refresh theme observers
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
    return browser, terminal, term_args, str(windir / "explorer.exe"), str(windir / "System32" / "notepad.exe"), str(windir / "System32" / "calc.exe")

def app_list():
    browser, terminal, term_args, explorer, notepad, calc = resolve_apps()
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
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, text=True)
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
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            if log: log(f"Barra lateral (Dock) cerrada [PID {pid}]")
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
    p = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    reg_set(p, "AppsUseLightTheme", 1); reg_set(p, "SystemUsesLightTheme", 1)
    if is_windows_11():
        reg_set(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa", 1)
    default_wp = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Web" / "Wallpaper" / "Windows" / "img0.jpg"
    if default_wp.exists():
        reg_set(r"Control Panel\Desktop", "Wallpaper", str(default_wp), "sz")
        ctypes.windll.user32.SystemParametersInfoW(20, 0, str(default_wp), 0x03)
    theme = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Themes" / "Ubuntu26.theme"
    if theme.exists(): theme.unlink()
    log("Windows restaurado: tema claro, fondo predeterminado, sin Dock ni iconos Ubuntu")

def apply_all(opts, log):
    if opts.get("wallpaper"): apply_wallpaper(log)
    if opts.get("dark"): apply_dark_accent(log)
    if opts.get("icons"): create_desktop_icons(log)
    if opts.get("dock"):
        copy_icons(log) if not opts.get("icons") else None
        launch_dock(log)
    if opts.get("startup"): set_startup(True, log)
    log("Tema Ubuntu 26 aplicado correctamente.")

# ---------------------------------------------------------------- Dock
class Dock:
    W, STRIP = 72, 6

    def __init__(self):
        self.autohide = os.environ.get("UBUNTU_DOCK_AUTOHIDE", "1") == "1"
        self.root = tk.Tk()
        self.root.title("Ubuntu Dock")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.screen_h = self.root.winfo_screenheight()
        self.expanded = not self.autohide
        self.tip = None
        self._build()
        self._place()
        self.root.after(120, self._poll)
        self.root.mainloop()

    def _icon(self, name, size):
        p = assets_dir() / "icons" / f"{name}.png"
        img = tk.PhotoImage(file=str(p)) if p.exists() else None
        if img:
            z = max(1, round(256 / size))
            img = img.subsample(z, z) if 256 % size == 0 or size in (32, 48, 64) else img.zoom(1, 1)
            if size not in (32, 48, 64) and img.width() != size:
                img = img.subsample(max(1, img.width() // size), max(1, img.width() // size))
        return img

    def _build(self):
        self.frame = tk.Frame(self.root, bg=AUBERGINE2, width=self.W, height=self.screen_h)
        self.frame.pack(fill="both", expand=True)
        self.frame.pack_propagate(False)
        self.frame.bind("<Button-3>", lambda e: self._menu())
        apps = app_list()
        order = [a for a in apps if a[0] not in ("settings", "trash")]
        bottom = [a for a in apps if a[0] in ("settings", "trash")]
        self.photos = []
        def add(app, big=False):
            _id, label, icon, target, args, _desc = app
            btn = tk.Button(self.frame, bg=AUBERGINE2, activebackground="#4A1540", bd=0,
                            highlightthickness=0, cursor="hand2", padx=0, pady=0,
                            command=lambda t=target, a=args, i=_id: self._launch(i, t, a))
            img = self._icon(icon, 48)
            if img: btn.config(image=img); self.photos.append(img)
            btn.pack(pady=(10 if big else 5, 2), padx=8)
            btn.bind("<Enter>", lambda e, lbl=label, b=btn: self._show_tip(lbl, b))
            btn.bind("<Leave>", lambda e: self._hide_tip())
            bar = tk.Frame(self.frame, bg=AUBERGINE2, height=3)
            bar.pack_forget(); bar.pack(fill="x", padx=18, pady=(0, 0))
            return btn
        for i, app in enumerate(order):
            add(app, big=(i == 0))
        tk.Frame(self.frame, bg="#6B2A5C", height=1).pack(fill="x", padx=12, pady=8)
        for app in bottom:
            add(app)
        self.frame.pack(side="left", fill="y")

    def _launch(self, _id, target, args):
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

    def _menu(self):
        import tkinter.messagebox as mb
        if mb.askyesno("Ubuntu Dock", "¿Ocultar la barra lateral?", parent=self.root):
            self.autohide = True; self.expanded = False; self._place()

    def _show_tip(self, text, btn):
        self._hide_tip()
        t = tk.Toplevel(self.root); t.overrideredirect(True); t.attributes("-topmost", True)
        tk.Label(t, text="  " + text + "  ", bg="#1A0A14", fg=TEXT,
                 font=("Segoe UI", 10), padx=4, pady=3).pack()
        x = self.W + 6
        y = btn.winfo_rooty() + btn.winfo_height() // 2 - 14
        t.geometry(f"+{x}+{y}")
        self.tip = t

    def _hide_tip(self):
        if self.tip:
            try: self.tip.destroy()
            except Exception: pass
            self.tip = None

    def _place(self):
        w = self.W if self.expanded else self.STRIP
        self.root.geometry(f"{w}x{self.screen_h}+0+0")
        self.root.attributes("-alpha", 0.97 if self.expanded else 0.85)
        # strip indicator colour when collapsed
        self.root.configure(bg=ORANGE if not self.expanded else AUBERGINE2)

    def _cursor_x(self):
        pt = ctypes.wintypes.POINT() if hasattr(ctypes, "wintypes") else None
        class P(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        p = P(); ctypes.windll.user32.GetCursorPos(ctypes.byref(p)); return p.x

    def _poll(self):
        try:
            x = self._cursor_x()
            if self.autohide:
                if not self.expanded and x <= 8:
                    self.expanded = True; self._place()
                elif self.expanded and x > self.W + 6:
                    self.expanded = False; self._hide_tip(); self._place()
        except Exception:
            pass
        self.root.after(150, self._poll)

# ---------------------------------------------------------------- GUI principal
class MainGui:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"Ubuntu {VERSION} — Skin para Windows 10")
        self.root.geometry("860x580")
        self.root.minsize(760, 520)
        self.root.configure(bg=AUBERGINE)
        self.vars = {}
        self._build()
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
        self.preview.bind("<Configure>", self._draw_preview)
        self._wp_img = None
        try:
            self._wp_img = tk.PhotoImage(file=str(assets_dir() / "wallpaper.jpg"))
        except Exception:
            self._wp_img = None

        # Opciones
        opts = [
            ("wallpaper", "Wallpaper de Ubuntu", True),
            ("dark", "Modo oscuro + acento naranja Ubuntu", True),
            ("dock", "Barra lateral Ubuntu Dock (autohide)", True),
            ("icons", "Iconos en el escritorio", True),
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
        tk.Button(btns, text="Aplicar tema Ubuntu", command=self._apply, bg=ORANGE, fg="white",
                  activebackground=ORANGE_HI, font=("Segoe UI", 12, "bold"), bd=0, padx=18, pady=9).pack(side="left")
        tk.Button(btns, text="Abrir / cerrar Dock", command=lambda: self._toggle_dock(), bg="#4A1540", fg=TEXT,
                  activebackground="#6B2A5C", font=("Segoe UI", 11), bd=0, padx=14, pady=9).pack(side="left", padx=10)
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

    def _draw_preview(self, event=None):
        c = self.preview; w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 120)
        c.delete("all")
        x0, y0 = 30, 16; x1, y1 = w - 30, h - 34
        c.create_rectangle(x0, y0, x1, y1, fill="#15060F", outline="#6B2A5C", width=2)
        if self._wp_img:
            img = self._wp_img
            factor = max(1, img.width() // max(x1 - x0, 1) + 1)
            thumb = img.subsample(factor, factor) if factor > 1 else img
            c.create_image(x0, y0, anchor="nw", image=thumb)
            self._thumb = thumb
        # dock a la izquierda de la preview
        c.create_rectangle(x0, y0, x0 + 26, y1, fill=AUBERGINE2, outline="")
        for i, col in enumerate([ORANGE, "#F28C28", "#FFC53D", "#2EA3D8", "#8A8D93"]):
            cy = y0 + 18 + i * 34
            c.create_oval(x0 + 6, cy, x0 + 20, cy + 14, fill=col, outline="")
        c.create_rectangle(x0, y1 - 14, x1, y1, fill="#1E0A16", outline="")
        c.create_text((x0 + x1) // 2, y1 - 7, text="Windows 10  ·  Ubuntu 26", fill=MUTED, font=("Segoe UI", 8))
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
        opts = {k: v.get() for k, v in self.vars.items()}
        try:
            apply_all(opts, self.log)
            messagebox.showinfo("Ubuntu 26", "Tema Ubuntu aplicado.\nLa barra lateral aparece al pasar el ratón por el borde izquierdo.", parent=self.root)
        except Exception as e:
            self.log(f"ERROR: {e}")
            messagebox.showerror("Ubuntu 26", f"Error al aplicar el tema:\n{e}", parent=self.root)

    def _restore(self):
        if messagebox.askyesno("Ubuntu 26", "¿Restaurar el aspecto predeterminado de Windows 10?", parent=self.root):
            try:
                restore_windows(self.log)
                messagebox.showinfo("Ubuntu 26", "Windows restaurado.", parent=self.root)
            except Exception as e:
                self.log(f"ERROR: {e}")

    def _toggle_dock(self):
        f = dock_pid_file()
        if f.exists():
            stop_dock(self.log)
        else:
            copy_icons(self.log); launch_dock(self.log)

def main():
    args = sys.argv[1:]
    if "--dock" in args:
        Dock(); return
    if "--apply" in args:
        print_lambda = lambda m: print(m, flush=True)
        apply_all({"wallpaper": True, "dark": True, "dock": True, "icons": True, "startup": True}, print_lambda)
        return
    if "--restore" in args:
        restore_windows(lambda m: print(m, flush=True)); return
    MainGui()

if __name__ == "__main__":
    main()
