# AltCapture
Grabador de partidas y repeticiones para Windows x64. Desarrollado por AltF4.

## Descargar 0.7.0 Beta

- [Instalador para Windows x64](https://github.com/ItsDam0/AltCapture/releases/download/v0.7.0-beta/AltCapture-0.7.0-Beta-Setup.exe)
- [Notas de la versión y código fuente](https://github.com/ItsDam0/AltCapture/releases/tag/v0.7.0-beta)
- [Página de AltCapture](https://itsdam0.github.io/AltCapture/)

## Cambios en la 0.7.0

- Guarda el video si falla la salida de audio o queda poco espacio.
- Limita el relleno de audio a la duración del video al guardar.
- Incluye FPS, RAM y CPU en **Copiar reporte** después de guardar un clip.

Para actualizar, abre **Ajustes → General → Buscar actualización**. Cierra AltCapture antes de abrir el instalador.

## Comunidad oficial

- [Discord](https://discord.gg/FQMBavdmD)
- [Grumble](https://chat.grumble.gg/invite/y4Whv5hQ)

## Código y desarrollo

El código de la aplicación está en [stage/app](stage/app/), el lanzador en [launcher](launcher/) y el instalador en [installer](installer/). Consulta [BUILD.txt](BUILD.txt) para preparar las dependencias de compilación.

Las pruebas están en [test](test/). Para ejecutarlas con Python 3.13 y FFmpeg/FFprobe disponibles, configura `PYTHONPATH=stage/app` y ejecuta `python test/update_smoke.py`, `python test/smoke.py` y `python test/capture_smoke.py`. La prueba de interfaz `test/ui_smoke.py` requiere una sesión gráfica con Tkinter.

[GitHub Actions](https://github.com/ItsDam0/AltCapture/actions/workflows/ci.yml) comprueba la compilación y las actualizaciones en Windows y Linux, y ejecuta las pruebas de grabación y recuperación en Linux.

