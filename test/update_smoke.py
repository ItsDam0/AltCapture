"""Exercise update selection, offline behavior, and settings recovery."""

import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import URLError

import config
import updates


with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    settings = folder / 'settings.json'
    backup = settings.with_suffix('.json.bak')
    (folder / 'install.ini').write_text('[install]\nlanguage=es\nfolder=D:\\Clips\n', encoding='utf-16')
    with patch.object(config, 'APP_DIR', folder), patch.object(config, 'SETTINGS', settings):
        base = config.load()
        assert base['language'] == 'es' and base['folder'] == 'D:\\Clips'
        base.update(language='pt', monitor=1, folder='E:\\Partidas', gain=73)
        config.save(base)
        payload = json.loads(settings.read_text(encoding='utf-8'))
        payload['future_option'] = {'enabled': True}
        settings.write_text(json.dumps(payload), encoding='utf-8')
        config.save({**base, 'monitor': 2})
        assert json.loads(backup.read_text(encoding='utf-8'))['monitor'] == 1
        assert json.loads(settings.read_text(encoding='utf-8'))['future_option']['enabled']

        settings.write_text(json.dumps({'monitor': 'bad', 'fps': 60.0, 'language': [], 'folder': None,
                                        'gain': 200, 'height': 1080, 'encoder': 'cpu', 'codec': 'hevc'}),
                            encoding='utf-8')
        repaired = config.load()
        assert (repaired['monitor'], repaired['fps'], repaired['folder'], repaired['gain']) == (1, 60, 'E:\\Partidas', 73)
        assert (repaired['language'], repaired['height'], repaired['codec']) == ('pt', 1080, 'h264')
        config.save(repaired)
        assert config.load() == repaired
        assert json.loads(backup.read_text(encoding='utf-8'))['monitor'] == 1
        settings.write_text('{"half_written":', encoding='utf-8')
        assert config.load()['folder'] == 'E:\\Partidas'
        assert config.load()['language'] == 'pt'
        settings.write_text('[]', encoding='utf-8')
        assert config.load()['gain'] == 73


def release(tag, *, draft=False, installer=True):
    version = tag[1:].removesuffix('-beta')
    suffix = '-Beta' if tag.endswith('-beta') else ''
    name = f'AltCapture-{version}{suffix}-Setup.exe'
    return {'tag_name': tag, 'draft': draft, 'prerelease': bool(suffix), 'assets': [{
        'name': name, 'state': 'uploaded',
        'browser_download_url': f'{updates.RELEASES_PAGE}/download/{tag}/{name}',
    }] if installer else []}


cases = [release('v5.0.0-beta', draft=True), release('v4.0.0-beta', installer=False),
         release('v1.0.0-beta'), release('v0.6.10-beta'), release('v0.6.2-beta')]
assert updates.select_update(cases, 'v0.6.3-beta') == 'v1.0.0-beta'
assert updates.select_update(cases, 'v0.6.3') is None
assert updates.select_update([release('v0.6.10-beta'), release('v0.6.9-beta')], 'v0.6.3-beta') == 'v0.6.10-beta'
assert updates.select_update([release('v0.6.3')], 'v0.6.3-beta') == 'v0.6.3'
assert updates.select_update([release('v0.6.2-beta')], 'v0.6.3-beta') is None
assert updates.select_update([release('v0.7.0-beta')], 'v0.6.4-beta') == 'v0.7.0-beta'
assert updates.select_update([dict(release('v0.8.0'), prerelease=True)], 'v0.7.0-beta') is None
replacement = release('v2.0.0')
replacement['assets'][0]['browser_download_url'] = 'https://example.invalid/setup.exe'
assert updates.select_update([replacement], 'v0.6.3-beta') is None


class Response(io.BytesIO):
    def geturl(self):
        return updates.RELEASES_API


with patch.object(updates, 'urlopen', return_value=Response(json.dumps(cases).encode())) as fetch:
    assert updates.check_for_update() == 'v1.0.0-beta'
    request = fetch.call_args.args[0]
    assert request.full_url == updates.RELEASES_API
    assert not request.has_header('Authorization') and fetch.call_args.kwargs['timeout'] == 8

with patch.object(updates, 'urlopen', side_effect=URLError('offline')):
    try:
        updates.check_for_update()
    except OSError:
        pass
    else:
        raise AssertionError('An offline check must report a connection error.')

print('PASS: settings backup and recovery, version ordering, beta filtering, official assets and offline update handling.')
