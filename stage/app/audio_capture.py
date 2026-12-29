"""Isolated WASAPI worker: records the default output, never the microphone."""
import json
import queue
import sys
import threading
import time
import wave
from array import array
from pathlib import Path
from replay import RingPCM

sys.path.insert(0, str(Path(__file__).parent / 'dependencias'))


class Timeline:
    """Place PCM blocks on a sample timeline, including silent gaps."""
    def __init__(self, sink, rate, channels, jitter_seconds=0):
        self.sink, self.rate, self.width = sink, rate, channels * 2
        self.frames = 0
        self.jitter = round(jitter_seconds * rate)

    def write(self, seconds, data, discontinuity=False):
        position = round(seconds * self.rate)
        if data and not discontinuity and self.frames and abs(position - self.frames) <= self.jitter:
            position = self.frames
        frames = len(data) // self.width
        if position < self.frames:
            skipped = min(frames, self.frames - position)
            data = data[skipped * self.width:]
            position += skipped
        gap = max(0, position - self.frames)
        while gap:
            size = min(gap, self.rate)
            self.sink.writeframesraw(bytes(size * self.width))
            self.frames += size
            gap -= size
        self.sink.writeframesraw(data)
        self.frames += len(data) // self.width


def outputs():
    import pyaudiowpatch as pa
    with pa.PyAudio() as manager:
        return [(int(device['index']), device['name'])
                for device in manager.get_loopback_device_info_generator()]


def output_format(manager, index):
    device = (manager.get_default_wasapi_loopback() if index is None
              else manager.get_device_info_by_index(index))
    if index is not None and not device.get('isLoopbackDevice'):
        raise RuntimeError('La salida elegida ya no está disponible.')
    rate = int(device['defaultSampleRate'])
    channels = min(2, int(device['maxInputChannels']))
    if channels < 1:
        raise RuntimeError('La salida de sonido no admite captura.')
    return device, rate, channels


def peak_level(device_index, seconds=2):
    import pyaudiowpatch as pa

    peak = 0

    def callback(data, count, timing, status):
        nonlocal peak
        if data:
            samples = array('h')
            samples.frombytes(data)
            peak = max(peak, max(samples), -min(samples))
        return None, pa.paContinue

    with pa.PyAudio() as manager:
        device, rate, channels = output_format(manager, device_index)
        with manager.open(format=pa.paInt16, channels=channels, rate=rate, input=True,
                          input_device_index=device['index'], frames_per_buffer=1024,
                          stream_callback=callback) as stream:
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                if not stream.is_active():
                    raise RuntimeError('Se interrumpió la prueba de audio.')
                time.sleep(.05)
    return max(1, round(100 * peak / 32768)) if peak else 0


def record(wav_path, ready_path, device_index=None, ring_seconds=0):
    import pyaudiowpatch as pa
    pcm = queue.Queue(maxsize=256)
    stop = threading.Event()
    warnings = set()
    manager = pa.PyAudio()
    stream = None
    signal = False
    try:
        device, rate, channels = output_format(manager, device_index)
        gap_pending = False

        def callback(data, count, timing, status):
            nonlocal gap_pending
            overflow = bool(status & pa.paInputOverflow)
            if overflow:
                warnings.add('El dispositivo de sonido perdió muestras.')
            elapsed = time.monotonic() - monotonic_origin
            adc = timing.get('input_buffer_adc_time', 0)
            stamp = adc - device_origin if adc > 0 else elapsed - count / rate
            if abs(stamp - elapsed) > 1:
                stamp = elapsed - count / rate
            try:
                pcm.put_nowait((stamp, data, overflow or gap_pending))
                gap_pending = False
            except queue.Full:
                gap_pending = True
                warnings.add('La cola de audio se llenó.')
            return None, pa.paContinue

        stream = manager.open(format=pa.paInt16, channels=channels, rate=rate,
                              input=True, input_device_index=device['index'],
                              frames_per_buffer=1024, stream_callback=callback, start=False)
        origin = time.time()
        monotonic_origin = time.monotonic()
        device_origin = stream.get_time()
        sink = RingPCM(wav_path, rate, channels, ring_seconds) if ring_seconds else wave.open(str(wav_path), 'wb')
        with sink as wav:
            if not ring_seconds:
                wav.setnchannels(channels)
                wav.setsampwidth(2)
                wav.setframerate(rate)
            timeline = Timeline(wav, rate, channels, jitter_seconds=0.05)
            stream.start_stream()
            ready = {'origin': origin, 'device': device['name'], 'rate': rate, 'channels': channels}
            ready_path.write_text(json.dumps(ready), encoding='utf-8')
            def wait_stop():
                sys.stdin.readline()
                stop.set()
            threading.Thread(target=wait_stop, daemon=True).start()
            interrupted = False
            wave_checkpoint = rate * 2
            while not stop.is_set():
                if not stream.is_active():
                    interrupted = True
                    break
                try:
                    stamp, data, discontinuity = pcm.get(timeout=0.1)
                except queue.Empty:
                    continue
                signal = signal or any(data)
                timeline.write(stamp, data, discontinuity)
                if not ring_seconds and timeline.frames >= wave_checkpoint:
                    # Write the current WAV lengths so an interrupted file retains usable samples.
                    wav.writeframes(b'')
                    wave_checkpoint = timeline.frames + rate * 2
            if not interrupted:
                try:
                    stream.stop_stream()
                except OSError:
                    interrupted = True
            while not pcm.empty():
                stamp, data, discontinuity = pcm.get_nowait()
                signal = signal or any(data)
                timeline.write(stamp, data, discontinuity)
            # A silent output device can produce no callbacks; still preserve time.
            timeline.write(time.monotonic() - monotonic_origin, b'')
        for warning in sorted(warnings):
            print(warning, file=sys.stderr, flush=True)
        ready.update(signal=signal, warnings=sorted(warnings))
        ready_path.write_text(json.dumps(ready), encoding='utf-8')
        if interrupted:
            raise RuntimeError('Se interrumpió la captura de sonido.')
    finally:
        if stream is not None:
            stream.close()
        manager.terminate()


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--outputs']:
            print(json.dumps(outputs()))
        elif len(sys.argv) == 3 and sys.argv[1] == '--test-output':
            device = None if sys.argv[2] == 'default' else int(sys.argv[2])
            print(json.dumps(peak_level(device)))
        else:
            device = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != 'default' else None
            ring = int(sys.argv[4]) if len(sys.argv) > 4 else 0
            record(Path(sys.argv[1]), Path(sys.argv[2]), device, ring)
    except Exception as exc:
        print(f'No se pudo capturar el audio: {exc}', file=sys.stderr, flush=True)
        sys.exit(1)
