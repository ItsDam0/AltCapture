"""Read frame cadence from a saved MP4 without decoding the video."""

import struct
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import chain, repeat


@dataclass(frozen=True)
class VideoTiming:
    fps: float
    longest_ms: float | None = None
    gaps: int | None = None


def boxes(stream, start, end):
    cursor = start
    while cursor + 8 <= end:
        stream.seek(cursor)
        kind_size = stream.read(8)
        if len(kind_size) < 8:
            return
        size, kind = struct.unpack('>I4s', kind_size)
        head = 8
        if size == 1:
            data = stream.read(8)
            if len(data) < 8:
                return
            size, = struct.unpack('>Q', data)
            head = 16
        elif size == 0:
            size = end - cursor
        if size < head or cursor + size > end:
            return
        yield kind, cursor + head, cursor + size
        cursor += size


def find(stream, region, kind):
    for name, start, end in boxes(stream, *region):
        if name == kind:
            return start, end
    return None


def movie_duration(path):
    """Read the duration of a finalized MP4 without decoding video."""
    with path.open('rb') as stream:
        stream.seek(0, 2)
        movie = find(stream, (0, stream.tell()), b'moov')
        timing = find(stream, movie, b'mvhd') if movie else None
        if timing is None:
            return None
        start, end = timing
        stream.seek(start)
        version = stream.read(1)
        if version not in (b'\x00', b'\x01'):
            return None
        fields = start + (20 if version == b'\x01' else 12)
        fmt = '>IQ' if version == b'\x01' else '>II'
        size = struct.calcsize(fmt)
        if fields + size > end:
            return None
        stream.seek(fields)
        timescale, duration = struct.unpack(fmt, stream.read(size))
        return duration / timescale if timescale and duration else None


def timing_rows(stream, box, composition=False):
    stream.seek(box[0])
    signed = stream.read(1) == b'\x01' and composition
    stream.seek(box[0] + 4)
    rows, = struct.unpack('>I', stream.read(4))
    if box[0] + 8 + rows * 8 > box[1]:
        raise struct.error('Truncated MP4 timing table.')
    for _ in range(rows):
        yield struct.unpack('>Ii' if signed else '>II', stream.read(8))


def presentation_times(durations, offsets, minimum_offset):
    """Yield ordered PTS while retaining only frames that can still be reordered."""
    queued = []
    decode_time = 0
    for duration, offset in zip(durations, offsets):
        heappush(queued, decode_time + offset)
        decode_time += duration
        earliest_future = decode_time + minimum_offset
        while queued and queued[0] <= earliest_future:
            yield heappop(queued)
    while queued:
        yield heappop(queued)


def expanded(rows):
    return chain.from_iterable(repeat(value, count) for count, value in rows)


def reordered_gaps(stream, path, stts, ctts, frames, timescale, target_fps):
    minimum = maximum = None
    total = 0
    for count, offset in timing_rows(stream, ctts, composition=True):
        if count:
            total += count
            minimum = offset if minimum is None else min(minimum, offset)
            maximum = offset if maximum is None else max(maximum, offset)
    if total != frames:
        raise struct.error('Invalid MP4 composition sample count.')
    if minimum == maximum:
        return None

    with path.open('rb') as composition_stream:
        durations = expanded(timing_rows(stream, stts))
        offsets = expanded(timing_rows(composition_stream, ctts, composition=True))
        timestamps = presentation_times(durations, offsets, minimum)
        previous = next(timestamps, None)
        longest = gaps = intervals = 0
        for current in timestamps:
            elapsed = current - previous
            longest = max(longest, elapsed)
            gaps += elapsed * target_fps > 2 * timescale + target_fps
            intervals += 1
            previous = current
    if intervals != frames - 1:
        raise struct.error('Invalid MP4 decode sample count.')
    return 1000 * longest / timescale, gaps


def video_timing(path, target_fps=None):
    with path.open('rb') as stream:
        movie = find(stream, (0, path.stat().st_size), b'moov')
        for kind, start, end in boxes(stream, *movie) if movie else ():
            if kind != b'trak':
                continue
            track = find(stream, (start, end), b'mdia')
            if not track:
                continue
            handler = find(stream, track, b'hdlr')
            if not handler:
                continue
            stream.seek(handler[0] + 8)
            if stream.read(4) != b'vide':
                continue
            timing = find(stream, track, b'mdhd')
            info = find(stream, track, b'minf')
            table = find(stream, info, b'stbl') if info else None
            samples = (find(stream, table, b'stsz') or find(stream, table, b'stz2')) if table else None
            if not timing or not samples:
                continue
            stream.seek(timing[0])
            v = stream.read(1)
            stream.seek(timing[0] + (20 if v == b'\x01' else 12))
            fmt = '>IQ' if v == b'\x01' else '>II'
            timescale, duration = struct.unpack(fmt, stream.read(struct.calcsize(fmt)))
            stream.seek(samples[0] + 8)
            frames, = struct.unpack('>I', stream.read(4))
            if not timescale or not duration or not frames:
                continue
            fps = frames * timescale / duration
            stts = find(stream, table, b'stts')
            if not target_fps or not stts or frames < 2:
                return VideoTiming(fps)
            composition = find(stream, table, b'ctts')
            if composition:
                cadence = reordered_gaps(stream, path, stts, composition, frames, timescale, target_fps)
                if cadence is not None:
                    return VideoTiming(fps, *cadence)
            remaining = frames - 1
            longest = gaps = 0
            for count, duration in timing_rows(stream, stts):
                intervals = min(remaining, count)
                if not intervals:
                    continue
                longest = max(longest, duration)
                if duration * target_fps > 2 * timescale + target_fps:
                    gaps += intervals
                remaining -= intervals
                if remaining == 0:
                    return VideoTiming(fps, 1000 * longest / timescale, gaps)
            return VideoTiming(fps)
    return None


def average_fps(path):
    result = video_timing(path)
    return result.fps if result else None
