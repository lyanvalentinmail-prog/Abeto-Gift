# Abeto Gift Bot 🎄

Asistente local en Python para preparar regalos en Abeto. Guarda el enlace y los mensajes en el dispositivo, evita repetir mensajes hasta agotar la lista, muestra los controles y las opciones que realmente expone la página abierta y exige confirmación explícita antes de un posible clic de envío.

> **Limitación importante:** no se pudo inspeccionar Abeto desde este entorno (la red disponible no permite acceder a `abeto.app`). Por eso el proyecto no declara selectores, colores, formas ni diseños ficticios. La personalización visual se completa en la página real y el programa inspecciona sus controles visibles en tiempo de ejecución. La compatibilidad y los términos de Abeto pueden cambiar; revisa cada regalo en pantalla. Nunca introduce credenciales ni almacena contraseñas.

## Archivos

```text
Abeto-Gift/
├── abeto_gift_bot.py       # Menú, configuración, mensajes y flujo de navegador
├── config.json             # Se crea al configurar el enlace
├── messages.json           # Se crea con 20 mensajes; editable desde el menú
├── .message_pool.json      # Bolsa local para no repetir antes de agotar la lista
└── README.md
```

Los JSON se crean junto al script y se ajustan a permisos privados cuando el sistema lo permite. No compartas `config.json` si el enlace del árbol es privado. No hay contraseñas guardadas.

## Instalar en Termux (Android)

1. Instala Termux desde F-Droid o la fuente oficial de Termux; no mezcles Termux y sus complementos de fuentes distintas.
2. En Termux ejecuta:

   ```sh
   pkg update && pkg upgrade
   pkg install python git
   git clone <URL-del-repositorio>
   cd Abeto-Gift
   python abeto_gift_bot.py
   ```

   Si ya tienes el proyecto descargado, entra a su carpeta y ejecuta directamente el último comando. No hay dependencias Python obligatorias para el menú y el modo de uso manual.
3. Elige **1** e introduce el enlace HTTPS de tu árbol Abeto. El enlace se conserva en `config.json` y puedes cambiarlo repitiendo el paso.
4. Usa **3** para ver mensajes y **4** para agregar o borrar mensajes.
5. En Android, el flujo automatizado necesita una instancia Chrome accesible por CDP (no siempre disponible en Termux); si no la tienes, completa el proceso manualmente en el navegador. No compartas el puerto de depuración.

## Navegador con DevTools (opcional, para escritorio/Chrome accesible)

El cliente CDP opcional requiere Chrome/Chromium con el protocolo DevTools habilitado y accesible desde el equipo donde se ejecuta el script. En un entorno compatible:

```sh
python -m pip install websocket-client
# Inicia Chrome con depuración remota en localhost:9222 y deja una pestaña abierta.
python abeto_gift_bot.py
```

También se puede indicar otra URL de endpoint mediante `ABETO_CDP`, por ejemplo `ABETO_CDP=http://127.0.0.1:9222`. La opción 5 realiza el flujo solicitado con coincidencias sobre texto y controles visibles: «Dejar un regalo»; selección aleatoria entre las opciones reales visibles de Formas y Material (limitada a las opciones indicadas por el usuario); selección aleatoria entre opciones visibles de Color y Lazo; «Siguiente: tu mensaje»; nombre aleatorio y mensaje de la bolsa sin repetición. La vista previa se muestra antes de pedir `SI` como confirmación final para pulsar «Dejar bajo el árbol». Si una sección, campo u opción no se encuentra en la página real, el flujo se detiene sin enviar.

**En Android/Termux:** Playwright no distribuye un navegador Chromium Android listo para instalar como en escritorio. Este proyecto evita recomendar una instalación de Playwright no compatible; usa el flujo manual del navegador Android. El endpoint CDP es solo para una instancia de Chrome que realmente exponga DevTools al mismo entorno.

## Menú

1. Configurar o cambiar enlace.
2. Elegir un mensaje aleatorio (no repite hasta recorrer la bolsa; reinicia y baraja al agotarse).
3. Ver mensajes.
4. Añadir o eliminar mensajes.
5. Abrir/inspeccionar la página con el CDP opcional y pedir confirmación antes del envío.
6. Salir.

La opción 2 solo genera un mensaje; las opciones visibles de personalización se consultan en la página con la opción 5. La automatización no se ejecuta en segundo plano y exige confirmación manual justo antes del clic de envío. Respeta los límites y las reglas de Abeto; no uses automatización para evadir controles o límites del servicio.
