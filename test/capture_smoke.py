"""Check saved cadence, audio metering, and recovery after an unclean stop."""
import json
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from audio_capture import peak_level
from mp4info import boxes, video_timing
from recorder import RECOVERABLE_MP4, command
from session import recover_recordings


class TestStream:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class TestAudio:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get_default_wasapi_loopback(self):
        return {'defaultSampleRate': 48000, 'maxInputChannels': 2, 'index': 11}

    def open(self, *, input_device_index, stream_callback, **opts):
        assert input_device_index == 11 and opts['input'] and opts['channels'] == 2
        stream_callback(struct.pack('<hhhh', 0, -16384, 8192, 0), 2, {}, 0)
        return TestStream()


with patch.dict(sys.modules, {'pyaudiowpatch': SimpleNamespace(PyAudio=TestAudio, paInt16=8, paContinue=0)}):
    assert peak_level(None, seconds=0) == 50


with TemporaryDirectory() as temp:
    folder = Path(temp)
    for b_frames in (0, 2):
        uneven = folder / f'uneven-{b_frames}.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=60:d=1',
                        '-vf', "select='not(between(n,12,17))'", '-fps_mode', 'vfr',
                        '-c:v', 'libx264', '-bf', str(b_frames), '-x264-params', 'b-adapt=0',
                        '-threads', '2', str(uneven)], check=True)
        timing = video_timing(uneven, 60)
        assert timing.gaps == 1 and 116 < timing.longest_ms < 118 and 53 < timing.fps < 55, timing

    work = folder / 'AltCapture_2026-12-28_11-00-00.trabajo'
    work.mkdir()
    partial = work / 'video.mp4'
    capture = command('ffmpeg', None, 60, 720, partial, monitor=0, recoverable=True)
    assert all(option in capture for option in RECOVERABLE_MP4)
    args = ['ffmpeg', '-v', 'error', '-re', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=60',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '2', '-g', '60', '-bf', '0',
            *RECOVERABLE_MP4, str(partial)]
    start = time.time()
    proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and proc.poll() is None:
            if partial.is_file():
                with partial.open('rb') as stream:
                    if sum(kind == b'mdat' for kind, _, _ in boxes(stream, 0, partial.stat().st_size)) >= 2:
                        break
            time.sleep(.06)
        else:
            raise AssertionError('Expected two complete fragments before stopping FFmpeg.')
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.communicate(timeout=3)

    (work / 'recovery.json').write_text(json.dumps({
        'launched': start, 'audio_origin': start, 'delay_ms': 0, 'gain': 100,
    }), encoding='utf-8')
    work.with_suffix('.log').write_text(f'Duration: N/A, start: {start:.6f}', encoding='utf-8')
    with wave.open(str(work / 'audio.wav'), 'wb') as pcm:
        pcm.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        pcm.writeframesraw(struct.pack('<h', 1024) * 48000)
        pcm.writeframes(b'')
        with wave.open(str(work / 'audio.wav'), 'rb') as checkpoint:
            assert checkpoint.getnframes() == 48000
    before = partial.read_bytes()
    damaged = folder / 'AltCapture_2026-12-28_11-01-00.trabajo'
    damaged.mkdir()
    (damaged / 'video.mp4').write_bytes(b'invalid')
    recovered, failed = recover_recordings('ffmpeg', folder)
    assert len(recovered) == failed == 1
    assert partial.read_bytes() == before
    assert recover_recordings('ffmpeg', folder) == ([], 1)
    tracks = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type',
                                      '-of', 'csv=p=0', str(recovered[0])], text=True)
    assert tracks.splitlines() == ['video', 'audio']
    result = video_timing(recovered[0], 60)
    assert abs(result.fps - 60) < .2 and result.gaps == 0, result

print('PASS: peak meter, variable frame cadence, audio checkpoint, and MP4 recovery after terminating FFmpeg.')
