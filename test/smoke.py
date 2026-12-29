"""Exercise the replay mux, bitrate options and timing from real MP4 files."""
import itertools
import struct
import subprocess
import tempfile
import time
import wave
from functools import partial
from pathlib import Path
from unittest.mock import patch

from audio_capture import Timeline
from i18n import LANGUAGES, TEXT, translator
from mp4info import average_fps
from recorder import RECOVERABLE_MP4, choose_encoder, command
from replay import RingPCM, SegmentHistory, audio_snapshot, completed_segments, concat_video, keep_recent, snapshot
from session import Options, Session, merge_command
import io

for key, localized in TEXT.items():
    assert tuple(localized) == tuple(LANGUAGES), key
    for language in LANGUAGES:
        assert translator(language)(key)
for codec, vendor in itertools.product(('h264','hevc'), ('qsv','amf','nvenc')):
    sample = command('ffmpeg',None,60,720,Path('clip.mp4'),monitor=0,encoder=f'{codec}_{vendor}',
                     rate_control='cbr',bitrate_mbps=11)
    for key, expected in [('-b:v','11M'),('-maxrate','11M'),('-c:v',f'{codec}_{vendor}')]:
        assert sample[sample.index(key)+1] == expected
with patch('recorder.probe_encoder', side_effect=lambda _, encoder, *opts: (encoder=='libx264','')):
    result = choose_encoder('ffmpeg',None,60,720,'Equilibrado',{},lambda value: None,io.StringIO())
    assert result == ('libx264',30,540,'Ligero','cbr',4)
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    rows=folder/'segments.csv'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=320x180:r=30',
                    '-t','7','-c:v','libx264','-g','60','-bf','0','-force_key_frames','expr:gte(t,n_forced*2)',
                    '-f','segment','-segment_time','2','-reset_timestamps','1','-segment_list',str(rows),
                    '-segment_list_type','csv',str(folder/'part-%08d.mp4')],check=True)
    all_segments=completed_segments(folder,rows)
    assert len(all_segments)==4
    clips=keep_recent(all_segments,4,5000000)
    assert clips[0].start>0 and clips[-1].end==7
    with RingPCM(folder/'pcm',48000,2,12) as pcm:
        timeline=Timeline(pcm,48000,2)
        timeline.write(0,struct.pack('<hh',1024,1024)*48000*8)
    audio=folder/'audio.wav'
    audio_snapshot(folder/'pcm',audio,{'rate':48000,'channels':2},clips[0].start,clips[-1].end)
    with wave.open(str(audio)) as pcm:
        assert pcm.getnframes()==round((clips[-1].end-clips[0].start)*48000)
        assert struct.unpack('<hh',pcm.readframes(1))==(1024,1024)
    manifest=snapshot(clips,folder/'snapshot')
    intermediate=folder/'video.mp4'
    output=folder/'replay.mp4'
    with (folder/'out.log').open('w') as log:
        concat_video('ffmpeg',manifest,intermediate,log)
        subprocess.run(merge_command('ffmpeg',intermediate,audio,output,0),
                       stderr=log,stdout=subprocess.DEVNULL,check=True)
    assert abs(average_fps(output)-30)<.2
    tracks=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','csv=p=0',str(output)],text=True)
    assert tracks.splitlines()==['video','audio']
    assert keep_recent(clips,10,1)==[]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    source = folder / 'sessions.csv'
    parts = [folder / f'part-{i:08d}.mp4' for i in range(3)]
    for part in parts:
        part.write_bytes(b'MP4')
    source.write_bytes(f'{parts[0].name},0,2\r\n{parts[1].name},2,'.encode('ascii'))
    history = SegmentHistory(folder, source)
    assert [segment.path for segment in history.read()] == parts[:1]
    history.retain([])
    assert not parts[0].exists()
    with source.open('ab') as csv:
        csv.write(f'4\r\n{parts[2].name},4,6\r\n'.encode('ascii'))
    assert [segment.path for segment in history.read()] == parts[1:]
    assert [segment.path for segment in history.read()] == parts[1:]

with tempfile.TemporaryDirectory() as tmp:
    audio = Path(tmp) / 'jitter.wav'
    sample = struct.pack('<h', 1024)
    with wave.open(str(audio), 'wb') as pcm:
        pcm.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        timeline = Timeline(pcm, 48000, 1, jitter_seconds=.05)
        timeline.write(0, sample * 480)
        timeline.write(.011, sample * 480)
        timeline.write(.030, sample * 480, discontinuity=True)
    with wave.open(str(audio)) as pcm:
        assert pcm.readframes(1920) == sample * 960 + bytes(960) + sample * 480


class StoppedAudio:
    pid = 0
    stdin = None

    def poll(self):
        return 1

    def wait(self, timeout):
        return 1


def synthetic_video(ffmpeg, window, fps, height, output, *args, recoverable=False, duration='1.2'):
    return [ffmpeg, '-v', 'error', '-re', '-f', 'lavfi', '-i', f'testsrc2=s=320x180:r={fps}',
            '-t', duration, '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '2',
            *(RECOVERABLE_MP4 if recoverable else ()), str(output)]


def simulate_audio_loss(wav, ready, log, options, *, valid_audio):
    if valid_audio:
        with wave.open(str(wav), 'wb') as pcm:
            pcm.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
            pcm.writeframes(struct.pack('<h', 1024) * 24000)
    else:
        wav.write_bytes(b'incomplete WAV header')
    log.write('Simulated device disconnect\n')
    log.flush()
    return StoppedAudio(), {'origin': time.time(), 'rate': 48000, 'channels': 1}


for valid_audio in (True, False):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        session = Session()
        options = Options(folder=folder, fps=60)
        with patch('session.command', side_effect=synthetic_video), \
             patch('session.choose_encoder', return_value=('h264_qsv', 60, 720, 'Equilibrado', 'vbr', 12)), \
             patch.object(session, '_audio', side_effect=partial(simulate_audio_loss, valid_audio=valid_audio)):
            session._run('ffmpeg', options)
        events = []
        while not session.events.empty():
            events.append(session.events.get_nowait())
        assert [name for name, _ in events].count('audio_interrupted') == 1, events
        event, result = events[-1]
        assert event == 'done', events
        path, fps, report = result
        assert abs(fps - 60) < .1 and 'Audio interrupted' in report
        assert not list(folder.glob('*.trabajo'))
        log = path.with_suffix('.log').read_text()
        assert 'Video capture is continuing' in log and 'Simulated device disconnect' in log
        tracks = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type',
                                          '-of', 'csv=p=0', str(path)], text=True)
        assert tracks.splitlines() == (['video', 'audio'] if valid_audio else ['video'])
        if valid_audio:
            pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-vn', '-f', 's16le', '-'])
            assert any(pcm[:24000]), 'The WAV present before the interruption should be audible.'

with tempfile.TemporaryDirectory() as tmp:
    session = Session()
    with patch('session.command', side_effect=partial(synthetic_video, duration='2.4')), \
         patch('session.choose_encoder', return_value=('h264_qsv', 60, 720, 'Equilibrado', 'vbr', 12)), \
         patch.object(session, '_audio', side_effect=RuntimeError('Device unavailable')), \
         patch('session.has_disk_space', side_effect=[True, True, False]):
        session._run('ffmpeg', Options(folder=Path(tmp)))
    events = list(session.events.queue)
    assert [event for event, _ in events][-3:] == ['low_space', 'finalizing', 'done'], events
    path, fps, report = events[-1][1]
    assert path.is_file() and abs(fps - 60) < .1
    assert 'Audio interrupted' in report and 'Stopped: low disk space' in report
    assert 'RAM (peak RSS):' in report

print('PASS: five languages, replay timing, audio device loss and low-space finalization.')
