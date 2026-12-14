import unittest
from unittest import mock

from scripts import build_manifest

PACKAGE_ID = '8b48c06b-a6cb-40bf-a5d7-05ebb9ec0deb'


def shoko_release(tag, version, channel='Stable', released_at='2026-12-01T00:00:00Z'):
    return {'version': version, 'tag': tag, 'channel': channel, 'released_at': released_at,
            'archives': [{'runtime': 'any', 'url': f'https://example.test/{tag}.zip'}]}


def github_release(tag, prerelease=False, draft=False):
    return {'tag_name': tag, 'draft': draft, 'prerelease': prerelease,
            'assets': [{'name': 'manifest.json', 'browser_download_url': f'https://example.test/{tag}/manifest.json'}]}


class MergeShokoReleaseTests(unittest.TestCase):
    def test_stable_replaces_preview_of_the_same_version(self):
        history = [shoko_release('v1.0.0-rc.1', '1.0.0', 'Dev')]
        build_manifest.merge_shoko_release(history, shoko_release('v1.0.0', '1.0.0'))
        self.assertEqual([r['tag'] for r in history], ['v1.0.0'])

    def test_preview_never_replaces_stable(self):
        history = [shoko_release('v1.0.0', '1.0.0')]
        build_manifest.merge_shoko_release(history, shoko_release('v1.0.0-rc.2', '1.0.0', 'Dev', '2026-12-09T00:00:00Z'))
        self.assertEqual([r['tag'] for r in history], ['v1.0.0'])

    def test_new_version_is_added(self):
        history = [shoko_release('v1.0.0', '1.0.0')]
        build_manifest.merge_shoko_release(history, shoko_release('v1.1.0', '1.1.0'))
        self.assertEqual([r['tag'] for r in history], ['v1.0.0', 'v1.1.0'])


class BuildShokoPackageTests(unittest.TestCase):
    def run_build(self, branch_releases, published):
        """published: list of (GitHub release, attached package manifest)."""
        branch = {'id': PACKAGE_ID, 'name': 'Metia', 'releases': branch_releases}
        assets = {release['assets'][0]['browser_download_url']: manifest for release, manifest in published}

        def fake_fetch(url, token=None):
            if url.startswith('https://raw.githubusercontent.com/'):
                return branch
            return assets[url]

        with mock.patch.object(build_manifest, 'fetch', side_effect=fake_fetch), \
                mock.patch.object(build_manifest, 'releases', return_value=[release for release, _ in published]):
            return build_manifest.build_shoko_package({'repository': 'traejiik/shoko-metia', 'branch': 'development'}, None)

    def test_merges_published_releases_newest_version_first_and_keeps_previews(self):
        package, versions = self.run_build(
            [shoko_release('v1.0.0', '1.0.0')],
            [
                (github_release('v1.1.0-rc.1', prerelease=True),
                 {'id': PACKAGE_ID, 'name': 'Metia', 'releases': [shoko_release('v1.1.0-rc.1', '1.1.0', 'Dev')]}),
                (github_release('v1.0.0'), {'id': PACKAGE_ID, 'name': 'Metia', 'releases': [shoko_release('v1.0.0', '1.0.0')]}),
            ])
        self.assertEqual([r['tag'] for r in versions], ['v1.1.0-rc.1', 'v1.0.0'])
        self.assertIs(package['releases'], versions)

    def test_keeps_the_package_metadata_shoko_shows(self):
        # Shoko's plugin browser reads these from the feed; shoko-build only copies them from the branch manifest.
        metadata = {
            'authors': 'traejiik',
            'repository_url': 'https://github.com/traejiik/shoko-metia',
            'thumbnail_url': 'https://example.test/metia-catalog.svg',
            'icon_url': 'https://example.test/metia-icon.svg',
        }
        branch = dict({'id': PACKAGE_ID, 'name': 'Metia', 'releases': [shoko_release('v1.0.0', '1.0.0')]}, **metadata)

        def fake_fetch(url, token=None):
            return branch

        with mock.patch.object(build_manifest, 'fetch', side_effect=fake_fetch), \
                mock.patch.object(build_manifest, 'releases', return_value=[]):
            package, _ = build_manifest.build_shoko_package({'repository': 'traejiik/shoko-metia'}, None)
        self.assertEqual({key: package.get(key) for key in metadata}, metadata)

    def test_ignores_drafts_other_packages_and_releases_without_archives(self):
        empty = dict(shoko_release('v2.0.0', '2.0.0'), archives=[])
        _, versions = self.run_build(
            [],
            [
                (github_release('v3.0.0', draft=True),
                 {'id': PACKAGE_ID, 'name': 'Metia', 'releases': [shoko_release('v3.0.0', '3.0.0')]}),
                (github_release('v9.0.0'), {'id': 'another-plugin', 'name': 'Other', 'releases': [shoko_release('v9.0.0', '9.0.0')]}),
                (github_release('v2.0.0'), {'id': PACKAGE_ID, 'name': 'Metia', 'releases': [empty]}),
            ])
        self.assertEqual(versions, [])


    def test_drops_the_comment_github_puts_before_release_notes(self):
        release = shoko_release('v1.2.0', '1.2.0')
        release['release_notes'] = '<!-- Release notes generated using configuration in .github/release.yml at v1.2.0 -->\n\n## What\'s Changed'
        _, versions = self.run_build([release], [])
        self.assertEqual(versions[0]['release_notes'], "## What's Changed")


class JellyfinBuildTests(unittest.TestCase):
    def test_prereleases_stay_out_of_the_jellyfin_feed(self):
        plugin = {'guid': 'g', 'name': 'AniDoki', 'versions': []}
        published = [github_release('v2.0.0-rc.1', prerelease=True), github_release('v1.0.0')]
        assets = {
            published[1]['assets'][0]['browser_download_url']: [{'guid': 'g', 'versions': [{'version': '1.0.0.0'}]}],
        }

        def fake_fetch(url, token=None):
            return [plugin] if url.startswith('https://raw.githubusercontent.com/') else assets[url]

        with mock.patch.object(build_manifest, 'fetch', side_effect=fake_fetch), \
                mock.patch.object(build_manifest, 'releases', return_value=published):
            _, versions = build_manifest.build_jellyfin_plugin({'repository': 'traejiik/jellyfin-anidoki'}, None)
        self.assertEqual([v['version'] for v in versions], ['1.0.0.0'])

    def test_drops_the_comment_github_puts_before_a_changelog(self):
        plugin = {'guid': 'g', 'name': 'AniDoki', 'versions': [
            {'version': '1.0.0.0', 'changelog': '<!-- generated -->\n## What\'s Changed'},
            {'version': '0.9.0.0', 'changelog': "## What's Changed"}]}
        with mock.patch.object(build_manifest, 'fetch', return_value=[plugin]), \
                mock.patch.object(build_manifest, 'releases', return_value=[]):
            _, versions = build_manifest.build_jellyfin_plugin({'repository': 'traejiik/jellyfin-anidoki'}, None)
        self.assertEqual([v['changelog'] for v in versions], ["## What's Changed", "## What's Changed"])


if __name__ == '__main__':
    unittest.main()
