# Transcript Typer

Herramienta de comodidad para escribir tu propio texto en campos web/app que
bloquean el pegado (paste). Las teclas se inyectan a **nivel del sistema
operativo**, así que llegan como pulsaciones genuinas y funcionan en cualquier
sitio, sin hacks por página.

## Instalación (una sola vez)

```powershell
cd c:\Users\xkrxn\Desktop\Practicando\transcript-app
python -m pip install -r requirements.txt
```

## Uso

1. Abrí la app: doble clic en **`run.bat`** (o `python transcript_typer.py`).
2. Pegá tu texto en la caja grande.
3. Ajustá:
   - **Velocidad (WPM)**: palabras por minuto. 300 ≈ tipeo muy rápido; bajá para algo más natural.
   - **Delay inicial (s)**: cuánto espera antes de empezar (para que clickees el campo destino).
4. Hacé **clic en el campo de destino** (navegador, editor, etc.).
5. Apretá **F8** (o el botón *Iniciar*) → cuenta regresiva → empieza a escribir.
6. **F9** o **Esc** para frenar en cualquier momento.

> Los hotkeys F8/F9/Esc son **globales**: funcionan aunque la ventana de la app
> no esté en foco (justo lo que necesitás, porque el foco lo tiene el campo destino).

## Opciones

| Opción | Qué hace |
|---|---|
| **Modo humano** | Varía el ritmo entre teclas y mete micro-pausas en espacios y puntuación, en vez de un tipeo robótico perfectamente constante. |
| **Typos ocasionales** | Cada tanto (~1.5%) aprieta una tecla vecina, hace una pausa y la corrige con backspace. Puramente cosmético. |
| **Tab → 4 espacios** | Convierte los tabs en espacios. **Recomendado dejarlo activo**: en un textarea web una tecla Tab real mueve el foco a otro elemento y te rompe todo. |

## Notas técnicas

- **¿Por qué desktop y no una extensión?** Un evento de teclado disparado desde
  JavaScript nace con `isTrusted=false` y los frameworks (React/Vue) con
  *controlled inputs* lo ignoran. Las teclas a nivel OS llegan como input real.
- Los saltos de línea se envían como **Enter**. En campos de una sola línea, Enter
  podría enviar el formulario; pensado para textareas / editores de código.
- Probado con Python 3.12 en Windows 11.
