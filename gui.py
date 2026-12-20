"""Tkinter control panel. Tk widgets and settings stay on the main thread."""
from copy import deepcopy
from queue import Empty, SimpleQueue
from threading import Event, Thread
import tkinter as tk
from tkinter import ttk
from mfd_theme import ICON, apply_theme, telemetry_colour, GREEN

import pygame

from hotkey import GlobalHotkey
from joystick_input import JoystickInput
from settings import WARNINGS, load_settings, save_settings


def telemetry_dialog(root, commands, auto_enabled=False, remember=None):
    from mfd_theme import set_window_icon, PANEL, TEXT, GREEN
    from telemetry_decoder import valid_passphrase

    win = tk.Toplevel(root)
    win.title("SCSAM | Star Citizen 5.0 telemetry")
    win.transient(root)
    win.resizable(False, False)
    set_window_icon(win)
    box = ttk.Frame(win, padding=16)
    box.grid()
    ttk.Label(box, text="GAME TELEMETRY", style="Title.TLabel").grid(sticky="w")
    ttk.Label(box, text=(
        "In Star Citizen, go to Options > Comms, FOIP, VR & Head Tracking.\n"
        "Set Game Telemetry to Yes. Choose Local Only for access.\n"
        "Game Telemetry Actions can stay off."
    )).grid(sticky="w", pady=(6, 14))
    def choose(automatic, value=None):
        if remember is not None:
            remember(automatic)
        commands.put(("auto" if automatic else "session", value))
        win.destroy()

    ttk.Label(box, text="AUTO CONNECT  |  " + ("ON" if auto_enabled else "OFF"),
              foreground=GREEN).grid(sticky="w")
    ttk.Label(box, text=(
        "Read the telemetry passphrase from the running game's profile.\n"
        "Remember this choice on startup. Disconnect turns it off."
    )).grid(sticky="w", pady=(4, 6))
    ttk.Button(box, text="AUTO CONNECT", command=lambda: choose(True)).grid(sticky="ew")
    ttk.Separator(box).grid(sticky="ew", pady=14)
    ttk.Label(box, text="MANUAL PASSPHRASE  |  TURNS OFF AUTO CONNECT", foreground=GREEN).grid(sticky="w")
    entry = tk.Entry(box, show="*", exportselection=False, bg=PANEL,
                     fg=TEXT, insertbackground=GREEN, relief="solid",
                     highlightthickness=1, highlightcolor=GREEN)
    entry.grid(sticky="ew", ipady=5, pady=5)
    hint = ttk.Label(box, text="Session only  |  127.0.0.1:2942  |  Never use your RSI password.")
    hint.grid(sticky="w")
    row = ttk.Frame(box)
    row.grid(sticky="ew", pady=(14, 0))

    def submit(event=None):
        value = entry.get()
        if not valid_passphrase(value):
            hint.configure(text="Enter 1-128 printable ASCII characters.", style="Error.TLabel")
            entry.focus_set()
            return
        choose(False, value)

    def disconnect():
        choose(False, "")

    ttk.Button(row, text="DISCONNECT", command=disconnect).pack(side="left")
    ttk.Button(row, text="CONNECT", command=submit).pack(side="right")
    ttk.Button(row, text="CANCEL", command=win.destroy).pack(side="right", padx=8)
    win.bind("<Escape>", lambda event: win.destroy())
    entry.bind("<Return>", submit)
    win.grab_set()
    entry.focus_set()


def run_panel(monitor):
    root = tk.Tk()
    style = apply_theme(root)
    root.title("SCSAM v0.12.0 | TACTICAL GREEN")
    icon = ICON
    root.resizable(False, False)
    settings, load_error = load_settings()
    commands, status, keys = SimpleQueue(), SimpleQueue(), SimpleQueue()
    stop = Event()
    tray = None
    tray_actions = SimpleQueue()
    hook = None
    controller = None

    panel = ttk.Frame(root, padding=18)
    panel.grid(sticky="nsew")
    ttk.Label(panel, text="SCSAM  v0.12.0", style="Title.TLabel").grid(sticky="w")
    ttk.Label(panel, text="STAR CITIZEN SOUND ASSIST MODULE", style="Subtitle.TLabel").grid(sticky="w", pady=(0, 10))

    def persist():
        try:
            save_settings(settings)
            settings_status.set("")
        except OSError as error:
            settings_status.set(f"Could not save settings: {error}")

    def change():
        commands.put(("settings", deepcopy(settings)))
        persist()

    enabled = tk.BooleanVar(value=settings["enabled"])

    def toggle_system():
        settings["enabled"] = enabled.get()
        change()

    system = ttk.Frame(panel)
    system.grid(sticky="ew")
    def configure_telemetry():
        # Never let a pending key rebinding capture passphrase input.
        if hook is not None:
            hook.capture(False)
            binding_status.set(settings["keybind"]["label"])
        def remember(automatic):
            settings["auto_telemetry"] = automatic
            persist()

        telemetry_dialog(root, commands, settings["auto_telemetry"], remember)

    ttk.Button(system, text="TELEMETRY", command=configure_telemetry).pack(side="right")
    ttk.Checkbutton(system, text="MASTER SYSTEM ENABLED", variable=enabled,
                    command=toggle_system).pack(side="left")
    telemetry_status = tk.StringVar(value="Starting audio and telemetry...")
    telemetry_label = ttk.Label(
        panel,
        textvariable=telemetry_status,
        style="Telemetry.TLabel",
        wraplength=380
    )

    telemetry_label.grid(sticky="w", pady=(3, 6))

    def update_telemetry_colour(*args):
        telemetry_label.configure(
            foreground=telemetry_colour(telemetry_status.get())
        )

    telemetry_status.trace_add(
        "write",
        update_telemetry_colour
    )

    update_telemetry_colour()

    ack = ttk.LabelFrame(panel, text=" ACKNOWLEDGE WARNINGS ", padding=9)
    ack.grid(sticky="ew")
    ttk.Button(ack, text="MASTER ACK", style="Ack.TButton", command=lambda: commands.put(("ack", None))).grid(row=0, column=0)
    binding_status = tk.StringVar(value=settings["keybind"]["label"])
    ttk.Label(ack, textvariable=binding_status, wraplength=235).grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))

    def rebind():
        if controller is not None:
            controller.capturing = False
            controller_status.set(controller.describe())
        hook.capture(True)
        binding_status.set("Press a key to bind. Esc cancels.")

    bind_button = ttk.Button(ack, text="CHANGE KEY", command=rebind)
    bind_button.grid(row=0, column=1, padx=(10, 0))
    try:
        import keyboard
        hook = GlobalHotkey(keyboard, settings["keybind"], keys)
    except Exception as error:
        bind_button.state(["disabled"])
        binding_status.set(f"Global key unavailable: {error}")

    controller_status = tk.StringVar(value="Detecting controllers...")

    def capture_controller():
        if controller.capturing:
            controller.capturing = False
        else:
            if hook is not None:
                hook.capture(False)
                binding_status.set(settings["keybind"]["label"])
            controller.capturing = True
        show_controller()

    def clear_controller():
        controller.capturing = False
        controller.binding = settings["controller"] = None
        persist()
        show_controller()

    def show_controller():
        controller_status.set(controller.describe())
        controller_button.configure(text="CANCEL" if controller.capturing else "BIND CONTROLLER")
        clear_button.state(["!disabled"] if controller.binding is not None else ["disabled"])

    controller_button = ttk.Button(ack, text="BIND CONTROLLER", command=capture_controller)
    controller_button.grid(row=2, column=0, sticky="w", pady=(8, 0))
    clear_button = ttk.Button(ack, text="CLEAR BINDING", command=clear_controller)
    clear_button.grid(row=2, column=1, padx=(10, 0), pady=(8, 0))
    ttk.Label(ack, textvariable=controller_status, wraplength=365).grid(
        row=3, column=0, columnspan=2, sticky="w", pady=(5, 0))
    try:
        controller = JoystickInput(pygame, settings["controller"])
        show_controller()
    except pygame.error as error:
        controller_status.set(f"Controller input unavailable: {error}")
        controller_button.state(["disabled"])
        clear_button.state(["disabled"])

    warnings = ttk.LabelFrame(panel, text=" WARNING SYSTEMS ", padding=9)
    warnings.grid(sticky="ew", pady=10)
    toggles = {}

    def toggle_warning(key):
        settings["warnings"][key] = toggles[key].get()
        change()

    for index, (key, label) in enumerate(WARNINGS.items()):
        toggles[key] = tk.BooleanVar(value=settings["warnings"][key])
        ttk.Checkbutton(warnings, text=label, variable=toggles[key],
                        command=lambda key=key: toggle_warning(key)).grid(
                            row=index // 2, column=index % 2, sticky="w", padx=(0, 12))

    mixer = ttk.LabelFrame(panel, text=" AUDIO MIXER ", padding=9)
    mixer.grid(sticky="ew")
    from custom_sounds import open_editor
    audio_label = tk.StringVar()

    def show_pack():
        name = settings["voice_pack"]
        audio_label.set("VOICE PACKS & CUSTOM SOUNDS  |  " +
                        (name if len(name) <= 18 else name[:15] + "..."))

    def save_pack():
        show_pack()
        persist()

    show_pack()
    ttk.Button(mixer, textvariable=audio_label,
               command=lambda: open_editor(root, settings, commands, save_pack)).grid(
                   row=5, column=0, columnspan=3, sticky="ew", pady=(6, 0))
    mixer.columnconfigure(1, weight=1)
    percentages = {}

    def volume(key, value):
        level = round(float(value))
        percentages[key].set(f"{level}%")
        settings["volumes"][key] = level / 100
        change()

    for index, (key, value) in enumerate(settings["volumes"].items()):
        if key == "master":
            ttk.Label(mixer, text="MASTER").grid(row=index, column=0, sticky="w")
        else:
            labels = {"voice": "VOICE", "warning": "WARNING TONES", "radar": "RADAR TONE"}
            active = tk.BooleanVar(value=settings["channels"][key])

            def toggle_channel(key=key, active=active):
                settings["channels"][key] = active.get()
                change()

            ttk.Checkbutton(mixer, text=labels[key], variable=active,
                            command=toggle_channel).grid(row=index, column=0, sticky="w")
        slider = ttk.Scale(mixer, from_=0, to=100)
        slider.set(value * 100)
        slider.configure(command=lambda value, key=key: volume(key, value))
        slider.grid(row=index, column=1, sticky="ew", padx=10)
        percentages[key] = tk.StringVar(value=f"{value:.0%}")
        ttk.Label(mixer, textvariable=percentages[key], width=5, foreground=GREEN).grid(row=index, column=2)

    settings_status = tk.StringVar(value=load_error)
    ttk.Label(panel, textvariable=settings_status, style="Error.TLabel", wraplength=380).grid(sticky="w", pady=(6, 0))
    if not load_error:
        persist()
    worker = Thread(target=monitor, args=(deepcopy(settings), commands, stop, status.put))
    worker.start()

    def show_panel():
        root.deiconify()
        root.lift()
        root.focus_force()

    def close_panel():
        if tray is not None and tray.visible:
            root.withdraw()
        else:
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_panel)
    if root.tk.call("tk", "windowingsystem") == "win32" and icon.is_file():
        try:
            from PIL import Image
            import pystray

            with Image.open(icon) as image:
                tray_image = image.convert("RGBA")
            tray = pystray.Icon(
                "SCSAM", tray_image, "SCSAM v0.12.0",
                pystray.Menu(
                    pystray.MenuItem("Open control panel", lambda: tray_actions.put("open"), default=True),
                    pystray.MenuItem("MASTER ACK", lambda: commands.put(("ack", None))),
                    pystray.MenuItem("Exit SCSAM", lambda: tray_actions.put("exit")),
                ),
            )
            tray.run_detached()
        except Exception as error:
            settings_status.set(f"System tray unavailable: {error}")

    def poll():
        try:
            while True:
                action = tray_actions.get_nowait()
                if action == "exit":
                    root.destroy()
                    return
                show_panel()
        except Empty:
            pass
        if controller is not None:
            before = controller.describe()
            for kind, value in controller.poll():
                if kind == "binding":
                    settings["controller"] = value
                    persist()
                else:
                    commands.put(("ack", None))
            if controller.describe() != before:
                show_controller()
        try:
            while True:
                kind, value = keys.get_nowait()
                if kind == "ack":
                    commands.put(("ack", None))
                elif kind == "binding":
                    settings["keybind"] = value
                    binding_status.set(value["label"])
                    persist()
                else:
                    binding_status.set(settings["keybind"]["label"])
        except Empty:
            pass
        try:
            while True:
                telemetry_status.set(status.get_nowait())
        except Empty:
            pass
        root.after(25, poll)

    root.after(25, poll)
    try:
        root.mainloop()
    finally:
        stop.set()
        if tray is not None:
            if tray.visible:
                tray.visible = False
            tray.stop()
        if hook is not None:
            hook.close()
        if controller is not None:
            controller.close()
        worker.join()
