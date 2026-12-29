"""Rolling on-disk video chunks and synchronized PCM for offline replays."""
import csv
import os
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from recorder import CREATE_NO_WINDOW


class RingPCM:
    def __init__(self, folder, rate, channels, seconds):
        self.folder = folder
        self.chunk = rate * channels * 2
        self.keep = seconds
        self.index = 0
        self.used = 0
        self.stream = None

    def __enter__(self):
        self.folder.mkdir(exist_ok=True)
        return self

    def finish_chunk(self):
        if self.stream is None:
            return
        self.stream.close()
        self.stream = None
        name = self.folder / f'{self.index}.part'
        name.replace(name.with_suffix('.pcm'))
        (self.folder / f'{self.index - self.keep}.pcm').unlink(missing_ok=True)
        self.index += 1
        self.used = 0

    def writeframesraw(self, data):
        block = memoryview(data)
        while block:
            if self.stream is None:
                self.stream = (self.folder / f'{self.index}.part').open('wb')
            n = min(len(block), self.chunk - self.used)
            self.stream.write(block[:n])
            block = block[n:]
            self.used += n
            if self.used == self.chunk:
                self.finish_chunk()

    def __exit__(self, *args):
        self.finish_chunk()


@dataclass(frozen=True)
class Segment:
    path: Path
    start: float
    end: float
    size: int


class SegmentHistory:
    """Read new entries from FFmpeg's append-only segment list."""

    def __init__(self, folder, manifest):
        self.folder = folder
        self.manifest = manifest
        self.offset = 0
        self.segments = []

    def read(self):
        try:
            with self.manifest.open('rb') as stream:
                stream.seek(self.offset)
                while line := stream.readline():
                    if not line.endswith(b'\n'):
                        break
                    self.offset = stream.tell()
                    row = next(csv.reader([line.decode('utf-8', errors='replace')]))
                    if len(row) != 3:
                        continue
                    name, start, end = row
                    path = self.folder / Path(name).name
                    if not path.name.startswith('part-') or path.suffix != '.mp4':
                        continue
                    try:
                        first, last = float(start), float(end)
                        size = path.stat().st_size
                        if 0 <= first < last and size:
                            self.segments.append(Segment(path, first, last, size))
                    except (OSError, ValueError):
                        continue
        except OSError:
            pass
        return self.segments

    def retain(self, kept):
        paths = {segment.path for segment in kept}
        for segment in self.segments:
            if segment.path not in paths:
                segment.path.unlink(missing_ok=True)
        self.segments = kept


def completed_segments(folder, manifest):
    return SegmentHistory(folder, manifest).read()


def keep_recent(segments, seconds, limit_bytes):
    if not segments:
        return []
    tail = segments[-1].end
    used = 0
    kept = []
    for segment in reversed(segments):
        if tail - segment.end >= seconds or used + segment.size > limit_bytes:
            break
        kept.append(segment)
        used += segment.size
    return list(reversed(kept))


def snapshot(segments, destination):
    destination.mkdir()
    for i, segment in enumerate(segments):
        path = destination / f'clip-{i:03d}.mp4'
        try:
            os.link(segment.path, path)
        except OSError:
            shutil.copyfile(segment.path, path)
    manifest = destination / 'join.txt'
    manifest.write_text(''.join(f"file 'clip-{i:03d}.mp4'\n" for i in range(len(segments))),
                        encoding='ascii')
    return manifest


def audio_snapshot(folder, wave_path, info, start, end):
    rate = info['rate']
    width = info['channels'] * 2
    sample = round(start * rate)
    limit = max(sample + 1, round(end * rate))
    with wave.open(str(wave_path), 'wb') as writer:
        writer.setparams((info['channels'], 2, rate, 0, 'NONE', 'not compressed'))
        while sample < limit:
            index, offset = divmod(sample, rate)
            count = min(rate - offset, limit - sample)
            data = b''
            for ext in ('pcm', 'part'):
                try:
                    with (folder / f'{index}.{ext}').open('rb') as pcm:
                        pcm.seek(offset * width)
                        data = pcm.read(count * width)
                    break
                except OSError:
                    pass
            writer.writeframesraw(data.ljust(count * width, b'\0'))
            sample += count


def concat_video(ffmpeg, manifest, output, log):
    args = [ffmpeg, '-hide_banner', '-nostdin', '-y', '-f', 'concat', '-safe', '1',
            '-i', str(manifest), '-map', '0:v:0', '-c:v', 'copy', '-movflags', '+faststart', str(output)]
    subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log,
                   creationflags=CREATE_NO_WINDOW, check=True, timeout=90)
