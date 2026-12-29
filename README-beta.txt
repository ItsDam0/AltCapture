AltCapture 0.7.0 Beta | Windows 10 y 11 x64

Cambios en 0.7.0

- Limita el relleno de audio a la duración del video y admite MP4 fragmentado.
- Sigue grabando video si no abre el audio y avisa de la interrupción.
- Intenta guardar lo grabado si hay poco espacio o un cierre de FFmpeg.
- Copiar reporte incluye FPS, RAM residente y uso de CPU de los procesos.
- El instalador x64 se puede ejecutar sobre la versión anterior.

Cambios en 0.6.4
El botón Usar perfil 720p60 ajusta el video a H.264, 12 Mbps VBR y selección
automática del codificador. Puedes revisar los valores antes de guardarlos.
En Ajustes > Audio, reproduce sonido y usa Probar audio para medir el pico
en la salida seleccionada con el volumen configurado.
El botón Copiar reporte incluye FPS guardados, el intervalo más largo entre
fotogramas y el número de pausas de más de dos fotogramas al FPS objetivo.
Si el archivo reordena fotogramas, el reporte usa su orden de presentación.
Recuperar clips intenta guardar las grabaciones normales interrumpidas como
archivos con sufijo _recuperado.mp4. Los fragmentos ya escritos y el audio
disponible se copian al MP4. Se conservan los archivos temporales originales.

Prueba de 15 minutos
Elige Usar perfil 720p60 en Video, después elige Intel Quick Sync si lo usas.
En Audio, prueba la salida mientras el juego suena y guarda los ajustes.
Graba con F9 y revisa el MP4 en la carpeta. Copia el reporte y escucha el
inicio y el final para comparar el sonido con lo que se ve. Compara la
fluidez de la misma escena dentro del juego con y sin grabación.

Cambios en 0.6.2
Si el dispositivo de sonido se interrumpe, la grabación de video continúa.
El MP4 conserva el audio que se pudo recuperar. Se muestra un aviso si la
pista se interrumpió o si el video tuvo que guardarse sin audio.
El historial del búfer se actualiza al llegar cada segmento, lo que reduce
las lecturas y comprobaciones de archivos durante sesiones largas.

Cambios en 0.6.3
En Ajustes > General puedes buscar actualizaciones. Si una versión pública
tiene un instalador, el botón Versiones en GitHub abre su página oficial.
Detén la grabación y cierra AltCapture antes de instalar una actualización.
El instalador rechaza la instalación mientras detecta la aplicación abierta.
La actualización conserva tus ajustes, clips y preferencia de acceso directo.
La aplicación guarda una copia de los últimos ajustes válidos y la usa si
los ajustes actuales están dañados. Los clips se quedan en su propia carpeta.

Para volver a una versión compatible si aparece un fallo, cierra AltCapture
y abre el instalador de esa versión. Conserva una copia del último instalador
que haya funcionado en tu equipo. Los lanzamientos anteriores están en
https://github.com/ItsDam0/AltCapture/releases.

Instalación
Abre AltCapture-0.7.0-Beta-Setup.exe. El asistente permite elegir idioma,
carpeta de la aplicación, carpeta de videos y acceso al escritorio.
La ubicación de videos por defecto es Videos\AltCapture. También puedes
cambiarla en Ajustes > General. El instalador es una beta sin firma digital.

AltCapture se abre desde el escritorio (si lo elegiste) o el menú Inicio,
como una aplicación de Windows sin consola. El motor de video y el runtime
privado vienen incluidos. La instalación y el uso funcionan sin descargas
posteriores. Los clips, el búfer temporal y los ajustes se guardan localmente.

F9 inicia y detiene la grabación o el búfer, según el modo de la pantalla
principal. F10 guarda una repetición cuando el búfer está activo. Si Windows
dice que F9 o F10 están ocupadas, se pueden usar los botones de la app.
En el búfer, AltCapture escribe segmentos temporales de unos 2 segundos
en la carpeta de videos. El límite regula el historial ya cerrado. Guarda
los segmentos completos y puede vaciar ese historial después de guardarlo.
Por eso el clip puede terminar hasta unos segundos antes del momento de F10.
El búfer guarda el audio de la salida que hayas seleccionado.

Ajustes de video: resolución, objetivo de FPS, CBR o VBR, bitrate, H.264 o
HEVC y codificador Intel, NVIDIA, AMD o CPU. HEVC requiere un codificador
compatible. Automático prueba el hardware. En H.264 puede usar el modo CPU
si el hardware no funciona; ese modo baja a 540p y 30 FPS como objetivo.
Ajustes de audio: salida del PC, volumen y corrección de retraso. Incluye
lo que suene en esa salida. Ajustes de búfer: duración y tamaño máximo.
La intro usa solo la imagen original de la hoja, el nombre y un fundido.

Verificación
Se simula una pausa entre fotogramas y el cierre forzado de FFmpeg.
Se comprueban el MP4 recuperado, una pista parcial de audio, el historial
de repeticiones y los cambios de ajustes y actualizaciones de la beta.

Antes de publicar una estable
Probar instalación limpia, actualización y vuelta a una versión anterior
en Windows 10 y 11. Confirmar que se conservan ajustes y clips.
Medir el video guardado y la sincronización del audio durante una sesión
larga en Intel, NVIDIA y AMD, y comprobar el modo CPU.
Comprobar la recuperación del video con poco espacio y ante un cierre
inesperado. Firmar el instalador antes de una distribución general.
