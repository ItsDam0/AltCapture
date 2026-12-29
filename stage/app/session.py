"""Record video and WASAPI audio, then copy video into the final MP4."""
import json
import math
import queue
import re
import shutil
import subprocess
import struct
import sys
import threading
import time
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from config import VERSION
from recorder import ENCODERS, choose_encoder, command, next_output
from mp4info import movie_duration, video_timing
from replay import SegmentHistory, audio_snapshot, concat_video, keep_recent, snapshot
from resource_usage import ResourceUsage

FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
WORK_NAME = re.compile(r'AltCapture_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(?:_\d+)?\.trabajo')


DISK_RESERVE = 96 * 1024 * 1024


def audio_filter(offset, gain=100, duration=None):
    if offset >= 0:
        align = f'atrim=start={offset:.6f},asetpts=PTS-STARTPTS'
    else:
        align = f'adelay={round(-offset * 1000)}:all=1'
    filters = [align, f'volume={gain / 100:.2f}']
    if duration:
        filters.extend((f'apad=whole_dur={duration:.6f}', f'atrim=duration={duration:.6f}'))
    return ','.join(filters)


def input_duration(ffmpeg, video):
    try:
        duration = movie_duration(video)
        if duration:
            return duration
        # FFmpeg indexes complete fragments when the MP4 header has no duration.
        result = subprocess.run([ffmpeg, '-hide_banner', '-nostdin', '-i', str(video),
                                 '-map', '0:v:0', '-c:v', 'copy', '-t', '0', '-f', 'null', '-'],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, creationflags=FLAGS, timeout=15)
        match = re.search(rb'Duration: (\d+):(\d+):(\d+\.\d+)', result.stderr)
        if match:
            hours, minutes, seconds = map(float, match.groups())
            return hours * 3600 + minutes * 60 + seconds
    except (OSError, struct.error, subprocess.SubprocessError):
        pass
    return None


def merge_command(ffmpeg, video, wav, output, offset, gain=100):
    duration = input_duration(ffmpeg, video)
    return [ffmpeg, '-hide_banner', '-y', '-fflags', '+discardcorrupt', '-i', str(video), '-i', str(wav),
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
            '-b:a', '192k', '-af', audio_filter(offset, gain, duration),
            '-movflags', '+faststart', str(output)]


def save_video(ffmpeg, video, output, log, wav=None, offset=0, gain=100, timeout=180,
               remux=False, temporary=None):
    """Keep the video if the recorded WAV cannot be read or multiplexed."""
    final = temporary or video.with_name('final.mp4')
    if wav is not None:
        try:
            with wave.open(str(wav), 'rb') as sound:
                if sound.getnframes() <= round(max(0, offset) * sound.getframerate()):
                    raise wave.Error('The audio capture contains no samples after alignment.')
            subprocess.run(merge_command(ffmpeg, video, wav, final, offset, gain),
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log,
                           creationflags=FLAGS, check=True, timeout=timeout)
            final.replace(output)
            return True
        except (OSError, EOFError, wave.Error, subprocess.SubprocessError) as exc:
            log.write(f'Audio could not be added. Video saved without audio. {exc}\n')
    if remux:
        args = [ffmpeg, '-hide_banner', '-y', '-fflags', '+discardcorrupt', '-i', str(video),
                '-map', '0:v:0', '-c:v', 'copy', '-movflags', '+faststart', str(final)]
        subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log,
                       creationflags=FLAGS, check=True, timeout=timeout)
        final.replace(output)
    else:
        video.replace(output)
    return False


def saved_timing(clip, target=None):
    try:
        return video_timing(clip, target)
    except (OSError, struct.error):
        return None


def end_process(process, limit=20):
    if process is None:
        return 0
    if process.poll() is None:
        try:
            process.stdin.write(b'q\n')
            process.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
    try:
        return process.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise RuntimeError('Un componente no respondio al detenerlo. Se conservaron los archivos temporales.')
    finally:
        if process.stdin:
            process.stdin.close()


def worker_python():
    exe = Path(sys.executable)
    console = exe.with_name('python.exe')
    return str(console) if sys.platform == 'win32' and console.is_file() else str(exe)


@dataclass(frozen=True)
class Options:
    folder: Path
    window: object = None
    monitor: int | None = 0
    wgc: bool = False
    cursor: bool = False
    fps: int = 60
    height: int = 720
    profile: str = 'Equilibrado'
    codec: str = 'h264'
    encoder: str | None = None
    rate_control: str = 'vbr'
    bitrate: int = 12
    vivid: bool = False
    sound: bool = True
    device: int | None = None
    gain: int = 100
    delay_ms: int = 0
    replay: bool = False
    seconds: int = 30
    max_mib: int = 256
    clear: bool = True


def first_frame_epoch(log, fallback):
    with log.open(encoding='utf-8', errors='replace') as stream:
        match = re.search(r'Duration: N/A, start: ([0-9]+\.[0-9]+)', stream.read(65536))
    value = float(match.group(1)) if match else fallback
    return value if abs(value - fallback) < 30 else fallback


def recover_audio(work):
    try:
        config = json.loads((work / 'recovery.json').read_text(encoding='utf-8'))
        launched = float(config['launched'])
        delay = float(config['delay_ms']) / 1000
        origin = float(config['audio_origin'])
        gain = int(config['gain'])
        if all(math.isfinite(value) for value in (launched, delay, origin)) and 0 <= gain <= 100:
            stamp = first_frame_epoch(work.with_suffix('.log'), launched)
            offset = stamp - origin - delay
            if abs(offset) < 60:
                return work / 'audio.wav', offset, gain
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        pass
    return None, 0, 100


def has_disk_space(folder, recording=None):
    try:
        size = recording.stat().st_size if recording is not None else 0
    except FileNotFoundError:
        size = 0
    # Finalization writes a second copy and an encoded audio track.
    return shutil.disk_usage(folder).free >= DISK_RESERVE + size * 115 // 100


def recover_recordings(ffmpeg, folder):
    recovered = []
    failed = 0
    for work in sorted(folder.glob('AltCapture_*.trabajo')):
        if not WORK_NAME.fullmatch(work.name) or work.is_symlink() or not work.is_dir():
            continue
        source = work / 'video.mp4'
        original = work.with_suffix('.mp4')
        output = folder / f'{work.stem}_recuperado.mp4'
        if not source.is_file() or source.is_symlink() or output.exists():
            continue
        if original.is_file() and saved_timing(original) is not None:
            continue
        try:
            initial = source.stat()
            wav, offset, gain = recover_audio(work)
            with tempfile.TemporaryDirectory(prefix='recover-', dir=work) as temp:
                # Use a fresh finalization path while keeping the interrupted capture intact.
                remuxed = Path(temp) / 'recovered.mp4'
                with (work / 'recovery.log').open('a', encoding='utf-8') as log:
                    save_video(ffmpeg, source, remuxed, log, wav, offset, gain, remux=True,
                               temporary=Path(temp) / 'final.mp4')
                current = source.stat()
                if (initial.st_size, initial.st_mtime_ns) != (current.st_size, current.st_mtime_ns):
                    raise RuntimeError('The source is still being written.')
                if saved_timing(remuxed) is None:
                    raise RuntimeError('The interrupted file has no complete video frames.')
                remuxed.rename(output)
            recovered.append(output)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            failed += 1
    return recovered, failed


class Session:
    def __init__(self):
        self.events = queue.Queue()
        self.stop_requested = threading.Event()
        self.save_requested = threading.Event()
        self.busy = False
        self.encoder_cache = {}

    def start(self, ffmpeg, options):
        if not self.busy:
            self.busy = True
            self.stop_requested.clear()
            self.save_requested.clear()
            threading.Thread(target=self._run, args=(ffmpeg, options), daemon=True).start()

    def stop(self):
        self.stop_requested.set()

    def save_replay(self):
        self.save_requested.set()

    def recover(self, ffmpeg, folder):
        if not self.busy:
            self.busy = True
            threading.Thread(target=self._recover, args=(ffmpeg, folder), daemon=True).start()

    def _recover(self, ffmpeg, folder):
        result = ('recovery_done', ([], 0))
        try:
            result = ('recovery_done', recover_recordings(ffmpeg, folder))
        except OSError as exc:
            result = ('error', str(exc))
        finally:
            self.busy = False
            self.events.put(result)

    def _audio(self, target, ready, log, cfg):
        args = [worker_python(), str(Path(__file__).with_name('audio_capture.py')), str(target), str(ready),
                str(cfg.device) if cfg.device is not None else 'default', str(cfg.seconds + 14 if cfg.replay else 0)]
        proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log, creationflags=FLAGS)
        try:
            until = time.monotonic() + 12
            while time.monotonic() < until and not self.stop_requested.is_set() and proc.poll() is None:
                try:
                    return proc, json.loads(ready.read_text(encoding='utf-8'))
                except (ValueError, FileNotFoundError, PermissionError):
                    time.sleep(.05)
            raise RuntimeError('The Windows audio device did not open.')
        except Exception:
            end_process(proc, 4)
            raise

    def _run(self, ffmpeg, cfg):
        video_proc = audio_proc = work = None
        video_log = audio_log = None
        audio_interrupted = False
        result = ('idle', None)
        try:
            cfg.folder.mkdir(parents=True, exist_ok=True)
            if not has_disk_space(cfg.folder):
                raise RuntimeError('Not enough free disk space to start recording (96 MiB required).')
            output = next_output(cfg.folder)
            work = output.with_suffix('.trabajo')
            work.mkdir()
            log = output.with_suffix('.log')
            video_log = log.open('w', encoding='utf-8')
            encoder, fps, height, profile, rate, bitrate = choose_encoder(
                ffmpeg, cfg.encoder, cfg.fps, cfg.height, cfg.profile, self.encoder_cache,
                lambda vendor: self.events.put(('probe', vendor)), video_log,
                cfg.codec, cfg.rate_control, cfg.bitrate, cfg.replay)
            if self.stop_requested.is_set():
                video_log.close()
                shutil.rmtree(work)
                return
            method = 'WGC' if cfg.wgc else 'DXGI' if cfg.monitor is not None else 'GDI'
            report = f'{ENCODERS[encoder]} | {cfg.codec.upper()} | {method} | {height}p / {fps} FPS | {rate.upper()} {bitrate} Mbps'
            video_log.write(report + '\n')
            video_log.flush()
            wav = work / ('pcm' if cfg.replay else 'audio.wav')
            audio_info = None
            ready = work / 'audio.json'
            if cfg.sound:
                self.events.put(('audio', None))
                audio_log = (work / 'audio.log').open('w', encoding='utf-8')
                try:
                    audio_proc, audio_info = self._audio(wav, ready, audio_log, cfg)
                except (OSError, RuntimeError) as exc:
                    audio_interrupted = True
                    audio_log.write(f'Audio device could not start: {exc}\n')
                    audio_log.flush()
            if self.stop_requested.is_set():
                if audio_proc:
                    end_process(audio_proc, 8)
                if audio_log:
                    audio_log.close()
                video_log.close()
                shutil.rmtree(work, ignore_errors=True)
                return

            video = work / ('part-%08d.mp4' if cfg.replay else 'video.mp4')
            segments = work / 'segments.csv' if cfg.replay else None
            history = SegmentHistory(work, segments) if cfg.replay else None
            launched = time.time()
            if not cfg.replay and audio_info:
                (work / 'recovery.json').write_text(json.dumps({
                    'launched': launched, 'audio_origin': audio_info['origin'],
                    'delay_ms': cfg.delay_ms, 'gain': cfg.gain,
                }), encoding='utf-8')
            args = command(ffmpeg, cfg.window, fps, height, video, cfg.monitor, cfg.cursor, cfg.wgc,
                           profile, encoder, cfg.vivid and encoder != 'libx264', rate, bitrate, segments,
                           recoverable=not cfg.replay)
            video_proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=video_log,
                                          creationflags=FLAGS)
            usage = ResourceUsage(video_proc, audio_proc)
            usage.sample()
            self.events.put(('active', (cfg.replay, report)))
            if audio_interrupted:
                self.events.put(('audio_interrupted', None))
            low_space = False
            next_space_check = next_replay_check = time.monotonic()
            while not self.stop_requested.wait(.18) and video_proc.poll() is None:
                usage.sample()
                now = time.monotonic()
                if now >= next_space_check:
                    next_space_check = now + 1
                    if not has_disk_space(cfg.folder, video if not cfg.replay else None):
                        low_space = True
                        self.events.put(('low_space', None))
                        break
                if audio_proc and not audio_interrupted and (code := audio_proc.poll()) is not None:
                    audio_interrupted = True
                    video_log.write(f'Audio capture stopped ({code}). Video capture is continuing.\n')
                    video_log.flush()
                    self.events.put(('audio_interrupted', None))
                if history is not None and (self.save_requested.is_set() or now >= next_replay_check):
                    next_replay_check = now + 1
                    self._replay_step(ffmpeg, cfg, work, history, log, launched, audio_info,
                                      report, audio_interrupted, fps, usage)

            self.events.put(('finalizing', None))
            code = end_process(video_proc)
            video_log.close()
            if audio_proc:
                audio_error = None
                try:
                    audio_code = end_process(audio_proc, 8)
                    if audio_code:
                        audio_error = f'Audio capture exited with code {audio_code}.'
                except (OSError, RuntimeError) as exc:
                    audio_error = str(exc)
                if audio_error:
                    if not audio_interrupted:
                        audio_interrupted = True
                        self.events.put(('audio_interrupted', None))
                    with log.open('a', encoding='utf-8') as stream:
                        stream.write(audio_error + '\n')
            if audio_log:
                audio_log.close()
                with (work / 'audio.log').open(encoding='utf-8', errors='replace') as notes:
                    with log.open('a', encoding='utf-8') as stream:
                        shutil.copyfileobj(notes, stream)
            if (not cfg.replay and not video.is_file()) or (cfg.replay and code):
                raise RuntimeError(f'FFmpeg stopped ({code}). Log: {log}')
            if history is not None:
                if self.save_requested.is_set() or low_space:
                    self.save_requested.set()
                    saved = self._replay_step(ffmpeg, cfg, work, history, log, launched, audio_info,
                                              report, audio_interrupted, fps, usage)
                    if saved is False:
                        return
            else:
                start = 0
                if audio_info:
                    start = first_frame_epoch(log, launched) - audio_info['origin'] - cfg.delay_ms / 1000
                with log.open('a', encoding='utf-8') as stream:
                    has_audio = save_video(ffmpeg, video, output, stream,
                                           wav if audio_info else None, start, cfg.gain, remux=True)
                if audio_info and not has_audio and not audio_interrupted:
                    audio_interrupted = True
                    self.events.put(('audio_interrupted', None))
                timing = saved_timing(output, fps)
                if timing is None:
                    output.unlink(missing_ok=True)
                    raise RuntimeError(f'No complete video frames were saved. Log: {log}')
                note = (' | Stopped: low disk space' if low_space else
                        f' | FFmpeg exited ({code}), partial video saved' if code else '')
                result = ('done', self._report(output, report, fps, audio_interrupted, usage, timing, note))
            shutil.rmtree(work, ignore_errors=True)
        except Exception as exc:
            result = ('error', f'{exc}\n{work or cfg.folder}')
        finally:
            for process in (video_proc, audio_proc):
                if process and process.poll() is None:
                    try:
                        end_process(process, 4)
                    except Exception:
                        pass
            for stream in (video_log, audio_log):
                if stream is not None and not stream.closed:
                    stream.close()
            self.busy = False
            self.events.put(result)

    def _report(self, path, report, target, audio_interrupted, usage, timing=None, note=''):
        timing = timing or saved_timing(path, target)
        measured = timing.fps if timing else None
        count = f'{measured:.1f} FPS' if measured is not None else 'FPS: —'
        audio = ' | Audio interrupted' if audio_interrupted else ''
        cadence = ''
        if timing and timing.gaps is not None:
            cadence = f' | Frame gaps > {2000 / target:.1f} ms: {timing.gaps} | Longest gap: {timing.longest_ms:.1f} ms'
        resources = usage.summary()
        details = f'{path.stat().st_size / 1_000_000:.1f} MB{audio}{resources}{note}'
        return path, measured, f'AltCapture {VERSION} | {report} | {count}{cadence} | {details}'

    def _replay_step(self, ffmpeg, cfg, work, history, log, launched, audio_info,
                     report, audio_interrupted, fps, usage):
        chunks = history.read()
        pcm = work / 'pcm'
        audio_size = 0
        for item in pcm.glob('*.pcm'):
            try:
                audio_size += item.stat().st_size
            except OSError:
                pass
        kept = keep_recent(chunks, cfg.seconds, max(0, cfg.max_mib * 1048576 - audio_size))
        history.retain(kept)

        if not self.save_requested.is_set():
            return
        self.save_requested.clear()
        if not kept:
            self.events.put(('replay_empty', None))
            return
        output = next_output(cfg.folder)
        try:
            with tempfile.TemporaryDirectory(prefix='save-', dir=work) as temp:
                temp = Path(temp)
                join = snapshot(kept, temp / 'parts')
                video = temp / 'replay.mp4'
                with output.with_suffix('.log').open('w', encoding='utf-8') as report_log:
                    concat_video(ffmpeg, join, video, report_log)
                    wav = None
                    if audio_info:
                        origin = first_frame_epoch(log, launched) - audio_info['origin'] - cfg.delay_ms / 1000
                        wav = temp / 'audio.wav'
                        try:
                            audio_snapshot(pcm, wav, audio_info, origin + kept[0].start, origin + kept[-1].end)
                        except (OSError, wave.Error) as exc:
                            report_log.write(f'Could not read replay audio: {exc}\n')
                            wav = None
                    has_audio = save_video(ffmpeg, video, output, report_log, wav, gain=cfg.gain, timeout=90)
                if audio_info and not has_audio and not audio_interrupted:
                    audio_interrupted = True
                    self.events.put(('audio_interrupted', None))
                if cfg.clear:
                    history.retain([])
            self.events.put(('replay_saved', self._report(output, report, fps, audio_interrupted, usage)))
            return True
        except (OSError, subprocess.SubprocessError) as exc:
            self.events.put(('replay_failed', str(exc)))
            return False
