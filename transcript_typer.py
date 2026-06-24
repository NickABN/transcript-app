"""
Transcript Typer
================
Una herramienta de comodidad: pegás tu texto, lo escribís en cualquier campo
web/app a velocidad regulable. Las teclas se inyectan a nivel del sistema
operativo (pynput), así que llegan como pulsaciones GENUINAS (isTrusted=true) y
funcionan en cualquier sitio, sin importar si el campo bloquea el paste.

Flujo:
    1. Pegá tu texto en la caja.
    2. Ajustá las palabras por minuto (WPM) y el delay inicial.
    3. Hacé clic en el campo de destino (navegador, editor, etc.).
    4. Apretá F8 (o el botón Iniciar) -> empieza a tipear tras la cuenta regresiva.
    5. F9 o Esc para frenar en cualquier momento.
"""

import random
import threading
import time
import tkinter as tk
from tkinter import ttk

from pynput.keyboard import Controller, GlobalHotKeys, Key

# 1 "palabra" estándar = 5 caracteres. Convención clásica de mecanografía.
CHARS_PER_WORD = 5

# Teclas físicas vecinas en un teclado QWERTY, para que los typos parezcan
# errores humanos reales (apretar la tecla de al lado) y no aleatoriedad pura.
NEIGHBORS = {
    "a": "sqzw", "b": "vghn", "c": "xdfv", "d": "serfcx", "e": "wrsdf",
    "f": "drtgvc", "g": "ftyhbv", "h": "gyujnb", "i": "ujko", "j": "huikmn",
    "k": "jiolm", "l": "kop", "m": "njk", "n": "bhjm", "o": "iklp",
    "p": "ol", "q": "wa", "r": "edft", "s": "awedxz", "t": "rfgy",
    "u": "yhji", "v": "cfgb", "w": "qase", "x": "zsdc", "y": "tghu",
    "z": "asx",
}


class TyperApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.keyboard = Controller()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None

        root.title("Transcript Typer")
        root.geometry("640x560")
        root.minsize(520, 460)

        self._build_ui()
        self._setup_hotkeys()

    # ------------------------------------------------------------------ UI ---
    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}

        ttk.Label(
            self.root,
            text="Pegá tu texto acá:",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", **pad)

        text_frame = ttk.Frame(self.root)
        text_frame.pack(fill="both", expand=True, padx=10)
        self.text = tk.Text(text_frame, wrap="word", undo=True, font=("Consolas", 11))
        scroll = ttk.Scrollbar(text_frame, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)

        # ---- Fila de controles ----
        controls = ttk.Frame(self.root)
        controls.pack(fill="x", **pad)

        ttk.Label(controls, text="Velocidad (WPM):").grid(row=0, column=0, sticky="w")
        self.wpm = tk.IntVar(value=300)
        ttk.Spinbox(
            controls, from_=20, to=1200, increment=10, width=6, textvariable=self.wpm
        ).grid(row=0, column=1, padx=(6, 20))

        ttk.Label(controls, text="Delay inicial (s):").grid(row=0, column=2, sticky="w")
        self.delay = tk.DoubleVar(value=3.0)
        ttk.Spinbox(
            controls, from_=0, to=15, increment=0.5, width=6, textvariable=self.delay
        ).grid(row=0, column=3, padx=(6, 0))

        # ---- Opciones ----
        options = ttk.Frame(self.root)
        options.pack(fill="x", **pad)

        self.human = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options, text="Modo humano (ritmo variable)", variable=self.human
        ).grid(row=0, column=0, sticky="w")

        self.typos = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            options, text="Typos ocasionales (se autocorrigen)", variable=self.typos
        ).grid(row=0, column=1, sticky="w", padx=(20, 0))

        self.tabs_to_spaces = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options, text="Tab -> 4 espacios", variable=self.tabs_to_spaces
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        # ---- Botones ----
        buttons = ttk.Frame(self.root)
        buttons.pack(fill="x", **pad)
        self.start_btn = ttk.Button(buttons, text="Iniciar (F8)", command=self.start_typing)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(
            buttons, text="Frenar (F9)", command=self.stop_typing, state="disabled"
        )
        self.stop_btn.pack(side="left", padx=(8, 0))

        self.status = tk.StringVar(value="Listo. Hacé clic en el campo destino y apretá F8.")
        ttk.Label(self.root, textvariable=self.status, foreground="#2563eb").pack(
            anchor="w", **pad
        )

    # ------------------------------------------------------------- hotkeys ---
    def _setup_hotkeys(self) -> None:
        # GlobalHotKeys corre su propio listener en un hilo aparte. Los callbacks
        # NO tocan widgets directamente (tkinter no es thread-safe): delegan al
        # hilo principal con root.after.
        self.hotkeys = GlobalHotKeys(
            {
                "<f8>": lambda: self.root.after(0, self.start_typing),
                "<f9>": self.stop_typing,
                "<esc>": self.stop_typing,
            }
        )
        self.hotkeys.start()

    # ------------------------------------------------------------- control ---
    def start_typing(self) -> None:
        if self.worker and self.worker.is_alive():
            return  # ya está tipeando, ignorar
        content = self.text.get("1.0", "end-1c")
        if not content:
            self._set_status("No hay texto para escribir.")
            return

        cps = max(1.0, self.wpm.get() * CHARS_PER_WORD / 60.0)
        params = {
            "delay": float(self.delay.get()),
            "base_interval": 1.0 / cps,
            "human": self.human.get(),
            "typos": self.typos.get(),
            "tabs_to_spaces": self.tabs_to_spaces.get(),
        }

        self.stop_event.clear()
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.worker = threading.Thread(
            target=self._type_worker, args=(content, params), daemon=True
        )
        self.worker.start()

    def stop_typing(self) -> None:
        self.stop_event.set()

    # -------------------------------------------------------------- worker ---
    def _type_worker(self, content: str, params: dict) -> None:
        try:
            # Cuenta regresiva (te da tiempo a clickear el campo destino).
            remaining = params["delay"]
            while remaining > 0 and not self.stop_event.is_set():
                self._set_status(f"Empieza en {remaining:.1f} s... (clic en el campo)")
                time.sleep(min(0.1, remaining))
                remaining -= 0.1

            total = len(content)
            for i, char in enumerate(content):
                if self.stop_event.is_set():
                    self._set_status("Detenido.")
                    return

                self._type_char(char, params)

                if i % 20 == 0:
                    self._set_status(f"Escribiendo... {i + 1}/{total}")
                self._sleep_interval(char, params)

            if not self.stop_event.is_set():
                self._set_status(f"Listo. {total} caracteres escritos.")
        finally:
            self.root.after(0, self._reset_buttons)

    def _type_char(self, char: str, params: dict) -> None:
        if char == "\n":
            self.keyboard.tap(Key.enter)
            return
        if char == "\t":
            if params["tabs_to_spaces"]:
                self.keyboard.type("    ")
            else:
                self.keyboard.tap(Key.tab)
            return

        # Typo ocasional: tecla vecina, breve pausa, backspace, y sigue con la
        # correcta (el bucle principal escribe la real después).
        if (
            params["typos"]
            and char.lower() in NEIGHBORS
            and random.random() < 0.015
        ):
            wrong = random.choice(NEIGHBORS[char.lower()])
            if char.isupper():
                wrong = wrong.upper()
            self.keyboard.type(wrong)
            time.sleep(random.uniform(0.08, 0.2))
            self.keyboard.tap(Key.backspace)
            time.sleep(random.uniform(0.05, 0.12))

        self.keyboard.type(char)

    def _sleep_interval(self, char: str, params: dict) -> None:
        interval = params["base_interval"]
        if params["human"]:
            # Jitter gaussiano alrededor del intervalo base + pausas de "pensar".
            interval *= max(0.3, random.gauss(1.0, 0.35))
            if char in " \n.,;:":
                interval += random.uniform(0.0, params["base_interval"] * 2)
            if random.random() < 0.02:
                interval += random.uniform(0.15, 0.45)
        time.sleep(interval)

    # --------------------------------------------------------------- utils ---
    def _set_status(self, message: str) -> None:
        self.root.after(0, lambda: self.status.set(message))

    def _reset_buttons(self) -> None:
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")


def main() -> None:
    root = tk.Tk()
    TyperApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
