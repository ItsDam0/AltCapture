import configparser
import json
import os
import tempfile
from pathlib import Path

from i18n import LANGUAGES

VERSION = '0.7.0'
APP_DIR = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'AltCapture'
SETTINGS = APP_DIR / 'settings.json'
DEFAULTS = {
    'language': 'es', 'folder': str(Path.home() / 'Videos' / 'AltCapture'), 'mode': 'record',
    'capture': 'display', 'monitor': 0, 'height': 720, 'fps': 60, 'bitrate': 12,
    'control': 'vbr', 'codec': 'h264', 'encoder': 'auto', 'backend': 'auto',
    'cursor': False, 'vivid': False, 'sound': True, 'device': None, 'gain': 100, 'delay': 0,
    'seconds': 30, 'limit': 256, 'clear': True,
}
CHOICES = {
    'language': tuple(LANGUAGES), 'mode': ('record', 'replay'), 'capture': ('display', 'window'),
    'height': (540, 720, 1080), 'fps': (24, 30, 48, 60), 'control': ('vbr', 'cbr'),
    'codec': ('h264', 'hevc'), 'encoder': ('auto', 'qsv', 'nvenc', 'amf', 'cpu'),
    'backend': ('auto', 'compatible', 'wgc'),
}
RANGES = {
    'bitrate': (2, 60), 'gain': (0, 100), 'delay': (-500, 500),
    'seconds': (5, 120), 'limit': (32, 2048),
}
GAMEPLAY_PRESET = {
    'height': 720, 'fps': 60, 'control': 'vbr', 'bitrate': 12,
    'codec': 'h264', 'encoder': 'auto', 'backend': 'auto',
}


def valid_value(key, value):
    if key == 'device':
        return value is None or (type(value) is int and value >= 0)
    if type(value) is not type(DEFAULTS[key]):
        return False
    if key in CHOICES:
        return value in CHOICES[key]
    if key in RANGES:
        lower, upper = RANGES[key]
        return lower <= value <= upper
    if key == 'folder':
        return bool(value.strip()) and '\0' not in value
    return key != 'monitor' or value >= 0


def valid_settings(data):
    return {key: value for key, value in data.items() if key in DEFAULTS and valid_value(key, value)}


def read_settings(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load():
    settings = DEFAULTS.copy()
    try:
        raw = (APP_DIR / 'install.ini').read_bytes()
        parser = configparser.ConfigParser(interpolation=None)
        if raw.startswith(b'\xff\xfe'):
            parser.read_string(raw.decode('utf-16'))
        else:
            try:
                parser.read_string(raw.decode('utf-8-sig'))
            except UnicodeDecodeError:
                parser.read_string(raw.decode('mbcs' if os.name == 'nt' else 'cp1252'))
        settings.update(valid_settings(dict(parser.items('install'))))
    except (OSError, UnicodeError, configparser.Error):
        pass
    settings.update(valid_settings(read_settings(SETTINGS.with_suffix('.json.bak'))))
    settings.update(valid_settings(read_settings(SETTINGS)))
    if settings['encoder'] == 'cpu':
        settings['codec'] = 'h264'
    return settings


def write_settings(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='settings-', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save(options):
    APP_DIR.mkdir(exist_ok=True, parents=True)
    previous = read_settings(SETTINGS)
    valid_previous = valid_settings(previous)
    previous_ok = all(key not in DEFAULTS or key in valid_previous for key in previous)
    # Keep fields from newer versions if an older build changes known settings.
    data = {key: value for key, value in previous.items() if key not in DEFAULTS}
    data.update(valid_previous)
    data.update(valid_settings(options))
    if previous_ok and data == previous:
        return
    if valid_previous and previous_ok:
        write_settings(SETTINGS.with_suffix('.json.bak'), previous)
    write_settings(SETTINGS, data)
