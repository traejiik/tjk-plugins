#!/usr/bin/env python3
"""Merge the installation feeds of several plugin repositories into one manifest per server.

Each source in sources.json names a repository, its branch and the server it is for:
`jellyfin` (the default) or `shoko`. A source contributes its plugin metadata from the
manifest.json committed on its branch, and its versions from both that file and the
manifest.json asset attached to each published GitHub release.

Jellyfin plugins are written to jellyfin-manifest.json, and Shoko Server packages to
shoko-manifest.json.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = 'https://api.github.com'
JELLYFIN = 'jellyfin'
SHOKO = 'shoko'
# GitHub starts generated release notes with an HTML comment, which Shoko's upgrade dialog shows as text.
LEADING_COMMENTS = re.compile(r'\A\s*(?:<!--.*?-->\s*)+', re.DOTALL)


def is_transient(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code == 429 or error.code >= 500
    return isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError))


def fetch(url, token=None, attempts=4):
    headers = {'User-Agent': 'tjk-plugins', 'Accept': 'application/vnd.github+json'}
    if token and url.startswith(API):
        headers['Authorization'] = f'Bearer {token}'
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
                return json.load(response)
        except Exception as error:
            if attempt == attempts or not is_transient(error):
                raise
            delay = 2 ** attempt
            print(f'Retrying {url} in {delay}s after: {error}', file=sys.stderr)
            time.sleep(delay)


def releases(repository, token):
    page = 1
    while True:
        batch = fetch(f'{API}/repos/{repository}/releases?per_page=100&page={page}', token)
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def released_manifests(repository, token, include_prereleases):
    """Yields the manifest.json attached to each published release."""
    for release in releases(repository, token):
        if release['draft'] or (release['prerelease'] and not include_prereleases):
            continue
        asset = next((a for a in release['assets'] if a['name'] == 'manifest.json'), None)
        if asset is not None:
            yield fetch(asset['browser_download_url'])


def clean_notes(entry, field):
    """Drops the HTML comments GitHub puts before generated release notes, so every feed reads alike."""
    if isinstance(entry.get(field), str):
        entry[field] = LEADING_COMMENTS.sub('', entry[field])
    return entry


def version_key(entry):
    return tuple(int(part) for part in entry['version'].split('.'))


def branch_manifest(source):
    branch = source.get('branch', 'main')
    return fetch(f"https://raw.githubusercontent.com/{source['repository']}/{branch}/manifest.json")


def build_jellyfin_plugin(source, token):
    plugin = branch_manifest(source)[0]
    versions = {entry['version']: entry for entry in plugin.get('versions', [])}

    # Jellyfin has no release channels, so a prerelease would reach every server: only releases count.
    for released in released_manifests(source['repository'], token, include_prereleases=False):
        for entry in released:
            if entry.get('guid') != plugin['guid']:
                continue
            for version in entry.get('versions', []):
                versions[version['version']] = version

    plugin['versions'] = sorted((clean_notes(v, 'changelog') for v in versions.values()), key=version_key, reverse=True)
    return plugin, plugin['versions']


def merge_shoko_release(history, release):
    """Adds one release to a Shoko package's history, by the rules of shoko-metia's scripts/feed.py.

    A version is listed once. A stable release replaces a preview of the same version and is never
    replaced by one; otherwise the later release wins.
    """
    for index, previous in enumerate(history):
        if previous['version'] != release['version']:
            continue
        if previous.get('tag') == release.get('tag'):
            history[index] = release
        elif previous.get('channel') == 'Stable' and release.get('channel') != 'Stable':
            return
        elif previous.get('released_at', '') <= release.get('released_at', '') or release.get('channel') == 'Stable':
            history[index] = release
        return
    history.append(release)


def build_shoko_package(source, token):
    package = branch_manifest(source)
    history = list(package.get('releases', []))

    # Shoko servers choose their own release channel, so previews stay in the feed for those on Dev.
    published = []
    for released in released_manifests(source['repository'], token, include_prereleases=True):
        for entry in released if isinstance(released, list) else [released]:
            if entry.get('id') != package['id']:
                continue
            published.extend(release for release in entry.get('releases', []) if release.get('archives'))

    for release in sorted(published, key=lambda item: item.get('released_at', '')):
        merge_shoko_release(history, release)

    package['releases'] = sorted((clean_notes(r, 'release_notes') for r in history), key=version_key, reverse=True)
    return package, package['releases']


BUILDERS = {JELLYFIN: build_jellyfin_plugin, SHOKO: build_shoko_package}


def write(path, entries):
    path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--sources', type=Path, default=Path('sources.json'))
    parser.add_argument('--jellyfin-output', type=Path, default=Path('jellyfin-manifest.json'))
    parser.add_argument('--shoko-output', type=Path, default=Path('shoko-manifest.json'))
    args = parser.parse_args()

    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    manifests = {JELLYFIN: [], SHOKO: []}
    for source in json.loads(args.sources.read_text()):
        platform = source.get('platform', JELLYFIN)
        if platform not in BUILDERS:
            raise ValueError(f"{source['repository']}: unknown platform {platform!r}")
        entry, versions = BUILDERS[platform](source, token)
        if not versions:
            print(f"Skipping {entry['name']}: no released versions yet.", file=sys.stderr)
            continue
        print(f"{entry['name']} ({platform}): {len(versions)} versions", file=sys.stderr)
        manifests[platform].append(entry)

    write(args.jellyfin_output, manifests[JELLYFIN])
    write(args.shoko_output, manifests[SHOKO])


if __name__ == '__main__':
    main()
