#!/usr/bin/env python3
"""Abeto Gift Bot: human-confirmed helper for the live Abeto gift form.

The bot never assumes product choices or selectors: it reads the current page's
visible form controls and asks the user to review the result before submission.
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"
MESSAGES_PATH = APP_DIR / "messages.json"
DEFAULT_MESSAGES = [
    "Que la magia de la Navidad te acompañe hoy y siempre. 🎄",
    "Eres uno de mis regalos favoritos. ¡Felices fiestas! ❤️",
    "Te deseo una Navidad llena de abrazos y momentos felices. ✨",
    "Gracias por hacer mis días más bonitos. ¡Feliz Navidad!",
    "Que nunca te falten motivos para sonreír. 🎁",
    "Un abrazo enorme para alguien muy especial. 💚",
    "Ojalá estas fiestas te traigan toda la alegría que mereces.",
    "Brindo por nuestra amistad y por muchos recuerdos más. 🥂",
    "Que tus sueños brillen tanto como las luces navideñas. ⭐",
    "Te mando cariño, alegría y un poquito de magia. 🎅",
    "La Navidad es mejor con personas como tú. ¡Gracias!",
    "Que el año nuevo llegue cargado de buenas sorpresas. 🎉",
    "Eres luz en la vida de quienes te rodean. ✨",
    "Que hoy te rodeen el amor, la paz y las cosas ricas. 🍪",
    "Un detalle pequeño para una persona gigante. 💝",
    "Que cada día nuevo te regale una razón para celebrar.",
    "Felices fiestas: que compartir nos siga haciendo felices. 🎄",
    "Te deseo calma, ilusión y mucho amor para estas fiestas.",
    "Gracias por estar. ¡Que tengas una Navidad preciosa! 💌",
    "Que la alegría de hoy te acompañe durante todo el año. 🌟",
]


def read_json(path: Path, fallback: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def save_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass


def messages() -> list[str]:
    result = read_json(MESSAGES_PATH, None)
    if not isinstance(result, list) or not all(isinstance(x, str) for x in result):
        result = DEFAULT_MESSAGES.copy()
        save_json(MESSAGES_PATH, result)
    return result


def configure() -> None:
    current = read_json(CONFIG_PATH, {})
    print("Enlace actual:", current.get("tree_url") or "(sin configurar)")
    value = input("Pega el enlace del árbol: ").strip()
    if not re.match(r"^https://(?:www\.)?abeto\.app/", value):
        print("El enlace debe ser HTTPS y pertenecer a abeto.app.")
        return
    current["tree_url"] = value
    save_json(CONFIG_PATH, current)
    print(f"Configuración guardada en {CONFIG_PATH.name}.")


def edit_messages() -> None:
    items = messages()
    while True:
        print("\n1 Agregar mensaje  2 Eliminar por número  3 Volver")
        choice = input("> ").strip()
        if choice == "1":
            text = input("Nuevo mensaje (vacío cancela): ").strip()
            if text:
                items.append(text)
                save_json(MESSAGES_PATH, items)
                print("Agregado.")
        elif choice == "2":
            show_messages(items)
            try:
                index = int(input("Número: ")) - 1
                removed = items.pop(index)
                save_json(MESSAGES_PATH, items)
                print("Eliminado:", removed)
            except (ValueError, IndexError):
                print("Número inválido.")
        elif choice == "3":
            return


def show_messages(items: list[str] | None = None) -> None:
    for i, item in enumerate(items if items is not None else messages(), 1):
        print(f"{i:2}. {item}")


def get_tree_url() -> str | None:
    return read_json(CONFIG_PATH, {}).get("tree_url")


class CDP:
    """Small Chrome DevTools Protocol client; requires websocket-client."""
    def __init__(self, ws_url: str):
        try:
            import websocket  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Falta websocket-client. Instala con: pip install websocket-client") from exc
        self.ws = websocket.create_connection(ws_url, timeout=20, suppress_origin=True)
        self.seq = 0

    def call(self, method: str, params: dict | None = None) -> dict:
        self.seq += 1
        ident = self.seq
        self.ws.send(json.dumps({"id": ident, "method": method, "params": params or {}}))
        while True:
            answer = json.loads(self.ws.recv())
            if answer.get("id") == ident:
                if "error" in answer:
                    raise RuntimeError(answer["error"].get("message", "Error CDP"))
                return answer.get("result", {})

    def evaluate(self, expression: str) -> Any:
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if result.get("exceptionDetails"):
            raise RuntimeError(result["exceptionDetails"].get("text", "Error JavaScript"))
        return result.get("result", {}).get("value")


def discover_tab() -> tuple[str, str]:
    """Connect to a locally running Chrome DevTools endpoint (desktop workflow)."""
    endpoint = os.environ.get("ABETO_CDP", "http://127.0.0.1:9222")
    try:
        with urllib.request.urlopen(endpoint.rstrip("/") + "/json", timeout=4) as response:
            tabs = json.load(response)
    except (OSError, urllib.error.URLError) as exc:
        raise RuntimeError(
            f"No se pudo acceder a Chrome DevTools en {endpoint}. "
            "Abre Chrome con depuración remota (puerto 9222) y vuelve a intentarlo."
        ) from exc
    for tab in tabs:
        if tab.get("type") == "page" and "webSocketDebuggerUrl" in tab:
            return tab["webSocketDebuggerUrl"], tab.get("url", "")
    raise RuntimeError("No hay pestaña web disponible en Chrome.")


SNAPSHOT_JS = r'''(() => {
 const visible=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length);
 return [...document.querySelectorAll('input,textarea,select,button,[role="button"],[role="radio"],[role="option"]')]
 .filter(visible).map((e,i)=>({i,tag:e.tagName,type:e.type||'',role:e.getAttribute('role')||'',
  text:(e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').trim().slice(0,160),
  label:(e.labels?[...e.labels].map(x=>x.innerText).join(' '):'')||e.getAttribute('aria-label')||'',
  name:e.name||'',value:e.value||'',options:e.tagName==='SELECT'?[...e.options].filter(o=>!o.disabled).map(o=>({text:o.text,value:o.value})):[]}));
})()'''


def automation() -> None:
    url = get_tree_url()
    if not url:
        print("Configura primero el enlace del árbol.")
        return
    print("\nModo navegador: abre el árbol en una pestaña Chrome conectada a DevTools.")
    print("Este programa inspecciona solo controles visibles del sitio actual; no presupone opciones.")
    try:
        ws_url, tab_url = discover_tab()
        client = CDP(ws_url)
        if tab_url.rstrip("/") != url.rstrip("/"):
            client.call("Page.enable")
            client.call("Page.navigate", {"url": url})
            time.sleep(4)
        client.call("Runtime.enable")
        controls = client.evaluate(SNAPSHOT_JS) or []
        if not controls:
            print("No se encontraron controles visibles. Comprueba la página, inicia sesión si hace falta y reintenta.")
            return
        print("\nControles visibles detectados en Abeto:")
        for c in controls:
            details = f"[{c['i']}] {c['tag']} {c['type']} {c['label'] or c['text']}"
            if c["options"]:
                details += " — opciones: " + ", ".join(o["text"] for o in c["options"])
            print(details[:300])
        # Make a fresh gift message without replacement until the pool is exhausted.
        pool = read_json(APP_DIR / ".message_pool.json", [])
        all_messages = messages()
        pool = [m for m in pool if m in all_messages]
        if not pool:
            pool = all_messages.copy()
            random.shuffle(pool)
        gift_message = pool.pop()
        save_json(APP_DIR / ".message_pool.json", pool)
        print("\nMensaje seleccionado:", gift_message)
        print("Personaliza los controles del sitio en el navegador. El bot no selecciona diseños a ciegas.")
        input("Cuando hayas revisado y terminado la personalización en pantalla, pulsa Enter para mostrar vista previa…")
        preview = client.evaluate("({title:document.title,url:location.href,text:(document.body.innerText||'').slice(0,5000)})")
        print("\n--- VISTA PREVIA (página real) ---")
        print("Título:", preview.get("title"), "\nURL:", preview.get("url"))
        print(preview.get("text", "")[:3500])
        print("\nMensaje para pegar en el campo del formulario:", gift_message)
        print("\nImportante: inspecciona el mensaje y el diseño en la pestaña antes de continuar.")
        if input("¿Confirmas que el regalo está listo y quieres buscar el botón de envío? Escribe SI: ").strip() != "SI":
            print("Cancelado; no se envió nada.")
            return
        buttons = client.evaluate("""[...document.querySelectorAll('button,input[type=submit],[role=button]')]
          .filter(e=>e.offsetWidth||e.offsetHeight||e.getClientRects().length)
          .map((e,i)=>({i,text:(e.innerText||e.value||e.getAttribute('aria-label')||'').trim()}))""") or []
        candidates = [b for b in buttons if re.search(r"enviar|send|regalar|crear regalo", b["text"], re.I)]
        if not candidates:
            print("No se identificó un botón de envío claro. No se envió; termina el envío manualmente en la página.")
            return
        print("Botones de envío detectados:", candidates)
        if input("Última confirmación: ¿hacer clic ahora? Escribe ENVIAR: ").strip() != "ENVIAR":
            print("Cancelado; no se envió nada.")
            return
        idx = candidates[0]["i"]
        client.evaluate(f"""(()=>{{const a=[...document.querySelectorAll('button,input[type=submit],[role=button]')]
          .filter(e=>e.offsetWidth||e.offsetHeight||e.getClientRects().length); a[{idx}].click(); return true}})()""")
        print("Se hizo clic en el control identificado. Verifica el resultado en la página.")
    except Exception as exc:
        print("No se pudo completar la automatización:", exc)
        print("No se enviaron datos automáticamente. Puedes continuar de forma manual en Abeto.")


def main() -> None:
    while True:
        print("\n🎄 Abeto Gift Bot")
        print("1. Configurar enlace del árbol\n2. Generar regalo aleatorio\n3. Ver mensajes disponibles\n4. Modificar mensajes\n5. Iniciar automatización\n6. Salir")
        choice = input("> ").strip()
        if choice == "1":
            configure()
        elif choice == "2":
            pool = read_json(APP_DIR / ".message_pool.json", [])
            items = messages()
            pool = [m for m in pool if m in items]
            if not pool:
                pool = items.copy()
                random.shuffle(pool)
            print("Mensaje:", pool.pop())
            save_json(APP_DIR / ".message_pool.json", pool)
            print("Diseños disponibles: se consultan únicamente en el formulario real; usa opción 5.")
        elif choice == "3":
            show_messages()
        elif choice == "4":
            edit_messages()
        elif choice == "5":
            automation()
        elif choice == "6":
            print("¡Felices fiestas!")
            return
        else:
            print("Opción inválida.")

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nHasta luego.")
        sys.exit(0)
