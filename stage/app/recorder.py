"""Build and manage a minimal FFmpeg window recording session."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Window:
    handle: int
    title: str


@dataclass(frozen=True)
class QualityProfile:
    label: str
    preset: str
    b_frames: int
    # Target and ceiling in Mbps for 540p, 720p, and 1080p.
    rates: tuple[tuple[int, int], ...]

    def bitrate(self, height: int) -> tuple[int, int]:
        return self.rates[(540, 720, 1080).index(height)]


PROFILES = {
    'Equilibrado': QualityProfile('Equilibrado', 'fast', 0, ((7, 10), (12, 18), (18, 26))),
    'Más detalle': QualityProfile('Más detalle', 'medium', 2, ((9, 14), (16, 24), (24, 36))),
    'Ligero': QualityProfile('Ligero', 'veryfast', 0, ((4, 4), (6, 6), (10, 10))),
}

ENCODERS = {
    'h264_qsv': 'Intel Quick Sync',
    'h264_nvenc': 'NVIDIA NVENC',
    'h264_amf': 'AMD AMF',
    'libx264': 'CPU (x264)',
    'hevc_qsv': 'Intel Quick Sync',
    'hevc_nvenc': 'NVIDIA NVENC',
    'hevc_amf': 'AMD AMF',
}
CPU_MODE = (30, 540, 'Ligero')
CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0

SDR_COLOR_ARGS = ('-color_range', 'tv', '-colorspace', 'bt709',
                  '-color_primaries', 'bt709', '-color_trc', 'bt709')
RECOVERABLE_MP4 = ('-movflags', '+empty_moov+default_base_moof+frag_keyframe',
                   '-frag_duration', '1500000', '-flush_packets', '1')


def video_filter(height: int, scaled_on_gpu: bool = False, encoder: str = 'h264_qsv',
                 vivid: bool = False) -> str:
    # Captures are full-range RGB. Apply the same matrix/range that we signal in the MP4.
    dimensions = 'w=iw:h=ih'
    if not scaled_on_gpu:
        factor = f'min(1,min({height}/ih,4096/iw))'
        dimensions = f"w='max(2,trunc(iw*{factor}/2)*2)':h='max(2,trunc(ih*{factor}/2)*2)'"
    scaler = 'bicubic' if vivid else 'bilinear'
    pixel_format = 'yuv420p' if encoder == 'libx264' else 'nv12'
    grade = 'format=yuv420p,eq=saturation=1.08:contrast=1.03,' if vivid else ''
    return (f'scale={dimensions}:flags={scaler}:in_range=pc:out_range=tv:'
            f'out_color_matrix=bt709,{grade}format={pixel_format},'
            'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709')


def visible_windows() -> list[Window]:
    if sys.platform != "win32":
        return []
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    windows: list[Window] = []

    @callback_type
    def callback(hwnd: int, unused: int) -> bool:
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length < 1:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        if title.value.strip():
            windows.append(Window(int(hwnd), title.value.strip()))
        return True

    user32.EnumWindows(callback, 0)
    return sorted(windows, key=lambda window: window.title.casefold())


def find_ffmpeg(base: Path) -> str | None:
    local = base / "ffmpeg.exe"
    return str(local) if local.is_file() else shutil.which("ffmpeg")


def encoder_options(encoder: str, fps: int, height: int, profile: str,
                    rate_control: str = 'auto', bitrate_mbps: int = 0, replay: bool = False) -> list[str]:
    quality = PROFILES[profile]
    bitrate, ceiling = quality.bitrate(height)
    if bitrate_mbps:
        bitrate = bitrate_mbps
    if rate_control != 'auto' or bitrate_mbps:
        ceiling = bitrate if rate_control == 'cbr' else max(bitrate + 1, round(bitrate * 1.5))
    cbr = bitrate == ceiling
    b_frames = 0 if replay else quality.b_frames
    if encoder.endswith('_qsv'):
        tuning = ['-preset', quality.preset, '-bf', str(b_frames)]
    elif encoder.endswith('_nvenc'):
        preset = {'veryfast': 'p1', 'fast': 'p3', 'medium': 'p4'}[quality.preset]
        tuning = ['-preset', preset, '-rc', 'cbr' if cbr else 'vbr', '-bf', str(b_frames)]
    elif encoder.endswith('_amf'):
        preset = 'balanced' if quality.preset == 'medium' else 'speed'
        tuning = ['-usage', 'transcoding', '-quality', preset, '-rc', 'cbr' if cbr else 'vbr_peak', '-bf', '0']
    elif encoder == 'libx264':
        tuning = ['-preset', 'ultrafast', '-tune', 'zerolatency', '-threads', '2', '-bf', '0']
    else:
        raise ValueError('Codificador no válido.')
    return ['-c:v', encoder, *tuning, '-g', str(fps), '-b:v', f'{bitrate}M', '-maxrate', f'{ceiling}M',
            '-bufsize', f'{ceiling * 2}M', *SDR_COLOR_ARGS, '-pix_fmt', 'yuv420p' if encoder == 'libx264' else 'nv12']


def probe_encoder(ffmpeg: str, encoder: str, fps: int, height: int, profile: str,
                  rate_control='auto', bitrate_mbps=0, replay=False) -> tuple[bool, str]:
    source = f'color=c=black:s={height * 16 // 9}x{height}:r={fps}'
    args = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-f', 'lavfi', '-i', source,
            '-frames:v', '6', *encoder_options(encoder, fps, height, profile, rate_control, bitrate_mbps, replay), '-f', 'null', '-']
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, timeout=7, creationflags=CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        return False, 'El codificador no respondió dentro de 7 segundos.'
    return result.returncode == 0, result.stderr.decode('utf-8', errors='replace').strip()


def choose_encoder(ffmpeg, requested, fps, height, profile, cache, report, log,
                   codec='h264', rate_control='auto', bitrate=0, replay=False):
    if requested == 'libx264' and codec != 'h264':
        raise RuntimeError('HEVC requires hardware encoding. Select H.264 for CPU mode.')
    if requested:
        candidates = (requested,)
    else:
        candidates = tuple(f'{codec}_{vendor}' for vendor in ('qsv', 'nvenc', 'amf'))
        if codec == 'h264':
            candidates += ('libx264',)
    for encoder in candidates:
        config = CPU_MODE if encoder == 'libx264' else (fps, height, profile)
        rate = ('cbr', 4) if encoder == 'libx264' else (rate_control, bitrate)
        key = (ffmpeg, encoder, *config, *rate, replay)
        if key not in cache:
            report(ENCODERS[encoder])
            available, diagnostic = probe_encoder(ffmpeg, encoder, *config, *rate, replay)
            if available:
                cache[key] = available, diagnostic
        else:
            available, diagnostic = cache[key]
        log.write(f'{ENCODERS[encoder]} ({config[1]}p, {config[0]} FPS): '
                  f'{"OK" if available else diagnostic or "unavailable"}\n')
        log.flush()
        if available:
            return (encoder, *config, *rate)
    raise RuntimeError('The selected encoder or codec is unavailable. Try Automatic and H.264.')


def command(ffmpeg: str, window: Window | None, fps: int, height: int, output: Path,
            monitor: int | None = None, cursor: bool = False, wgc: bool = False,
            profile: str = 'Equilibrado', encoder: str = 'h264_qsv', vivid: bool = False,
            rate_control='auto', bitrate_mbps=0, replay_list: Path | None = None,
            recoverable=False) -> list[str]:
    if fps not in (24, 30, 48, 60) or height not in (540, 720, 1080):
        raise ValueError("Configuración de grabación no válida")
    if wgc:
        if monitor is None and (window is None or window.handle <= 0):
            raise ValueError("Selecciona una ventana")
        target = f"monitor_idx={monitor}" if monitor is not None else f"hwnd={window.handle}"
        width = height * 16 // 9
        graph = (f"gfxcapture={target}:max_framerate={fps}:capture_cursor={int(cursor)}:"
                 f"width={width}:height={height}:resize_mode=scale_aspect:scale_mode={'bicubic' if vivid else 'bilinear'},"
                 "hwdownload,format=bgra")
        source = ["-f", "lavfi", "-use_wallclock_as_timestamps", "1", "-i", graph]
    elif monitor is None:
        if window is None or window.handle <= 0:
            raise ValueError("Selecciona una ventana")
        source = ["-f", "gdigrab", "-draw_mouse", str(int(cursor)), "-framerate", str(fps),
                  "-i", f"hwnd={window.handle}"]
    else:
        graph = f"ddagrab=output_idx={monitor}:framerate={fps}:draw_mouse={int(cursor)},hwdownload,format=bgra"
        source = ["-f", "lavfi", "-use_wallclock_as_timestamps", "1", "-i", graph]
    replay = replay_list is not None
    output_args = [*(RECOVERABLE_MP4 if recoverable else ('-movflags', '+faststart')), str(output)]
    if replay:
        output_args = ["-force_key_frames", "expr:gte(t,n_forced*2)", "-f", "segment",
                       "-segment_time", "2", "-reset_timestamps", "1", "-segment_list",
                       str(replay_list), "-segment_list_type", "csv", str(output)]
    return [
        ffmpeg, "-hide_banner", "-y", "-loglevel", "info", "-stats_period", "2",
        *source, "-an", "-vf", video_filter(height, wgc, encoder, vivid), "-fps_mode", "vfr",
        *encoder_options(encoder, fps, height, profile, rate_control, bitrate_mbps, replay), *output_args,
    ]


def next_output(directory: Path, now: datetime | None = None) -> Path:
    stamp = (now or datetime.now()).strftime("%Y-%m-%d_%H-%M-%S")
    base = directory / f"AltCapture_{stamp}.mp4"
    candidate = base
    number = 2
    while candidate.exists() or candidate.with_suffix('.trabajo').exists():
        candidate = directory / f"AltCapture_{stamp}_{number}.mp4"
        number += 1
    return candidate


class Recorder:
    def __init__(self, on_finish: Callable[[int, Path, Path], None]):
        self.process: subprocess.Popen | None = None
        self.output: Path | None = None
        self.log: Path | None = None
        self.on_finish = on_finish
        self._log_stream = None

    def start(self, args: list[str], output: Path) -> None:
        if self.process and self.process.poll() is None:
            raise RuntimeError("Ya se está grabando")
        output.parent.mkdir(parents=True, exist_ok=True)
        log = output.with_suffix(".log")
        stream = log.open("w", encoding="utf-8")
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            process = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                stderr=stream, creationflags=flags,
            )
        except Exception:
            stream.close()
            raise
        self.process, self.output, self.log, self._log_stream = process, output, log, stream
        threading.Thread(target=self._watch, args=(process, output, log, stream), daemon=True).start()

    def _watch(self, process: subprocess.Popen, output: Path, log: Path, stream) -> None:
        code = process.wait()
        stream.close()
        self.on_finish(code, output, log)

    def stop(self) -> None:
        process = self.process
        if not process or process.poll() is not None:
            return
        if process.stdin:
            try:
                process.stdin.write(b"q\n")
                process.stdin.flush()
            except (BrokenPipeError, OSError):
                pass

