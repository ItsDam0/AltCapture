"""Check public AltCapture releases on demand."""

import json
import re
from urllib.request import Request, urlopen

from config import VERSION

REPOSITORY = 'ItsDam0/AltCapture'
RELEASES_PAGE = f'https://github.com/{REPOSITORY}/releases'
RELEASES_API = f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=20'
TAG = re.compile(r'v((?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5}))(-beta)?')
MAX_RESPONSE = 2 * 1024 * 1024


def version_key(match):
    return (*map(int, match[1].split('.')), match[2] is None)


def select_update(releases, current_tag):
    current = TAG.fullmatch(current_tag)
    if current is None or not isinstance(releases, list):
        raise ValueError('Invalid release information.')

    newest = None
    installed = version_key(current)
    for release in releases:
        if not isinstance(release, dict) or release.get('draft') is not False:
            continue
        tag = release.get('tag_name')
        match = TAG.fullmatch(tag) if isinstance(tag, str) else None
        if match is None or version_key(match) <= installed:
            continue
        is_beta = match[2] is not None
        if release.get('prerelease') is not is_beta:
            continue
        if current[2] is None and is_beta:
            continue
        suffix = '-Beta' if match[2] else ''
        name = f'AltCapture-{match[1]}{suffix}-Setup.exe'
        url = f'{RELEASES_PAGE}/download/{tag}/{name}'
        assets = release.get('assets')
        if not isinstance(assets, list) or not any(
            isinstance(asset, dict) and asset.get('name') == name and
            asset.get('state') == 'uploaded' and asset.get('browser_download_url') == url
            for asset in assets
        ):
            continue
        installed, newest = version_key(match), tag
    return newest


def check_for_update():
    request = Request(RELEASES_API, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': f'AltCapture/{VERSION}',
    })
    with urlopen(request, timeout=8) as response:
        if response.geturl() != RELEASES_API:
            raise ValueError('Unexpected release endpoint.')
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError('Release response is too large.')
    return select_update(json.loads(data), f'v{VERSION}-beta')
