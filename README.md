<h1 align="center">traejiik's plugins</h1>

<p><img src="assets/readme-banner.svg" alt="AniDōki and Task Timeline" width="100%"></p>

One plugin repository for Jellyfin and Shoko Server. Each server has its own manifest, built from
the releases of every plugin below.

## Jellyfin

1. In Jellyfin, open **Dashboard → Plugins → Manage Repositories**, and click **New Repository**:

    Name: `TJK Plugins`  
    Repository URL:
    ```
    https://raw.githubusercontent.com/traejiik/tjk-plugins/main/jellyfin-manifest.json
    ```

2. The plugins then show up in the **Catalog**:

    | Plugin | Source |
    | --- | --- |
    | AniDoki | [traejiik/jellyfin-anidoki](https://github.com/traejiik/jellyfin-anidoki) |
    | Task Timeline | [traejiik/jellyfin-tasktimeline](https://github.com/traejiik/jellyfin-tasktimeline) |

A server that added the earlier address, `…/jellyfin-tjk-plugins/main/manifest.json`, keeps
working: `manifest.json` is still published with the same contents, and GitHub redirects the old
repository name. Switching to the address above is still worth it.

## Shoko Server

1. In the Shoko Web UI, open **Settings → Plugin Management → Repositories**, and click **Add Repository**:

    Name: `TJK Plugins`  
    Repository URL:
    ```
    https://raw.githubusercontent.com/traejiik/tjk-plugins/main/shoko-manifest.json
    ```

2. The plugins then show up under **Browse**:

    | Plugin | Source |
    | --- | --- |
    | Metia | [traejiik/shoko-metia](https://github.com/traejiik/shoko-metia) |

Previews are listed too, on Shoko's Dev channel; a server on the Stable channel only sees releases.

## How it works

`scripts/build_manifest.py` reads each repository in `sources.json`, where `platform` says which
server it is for (`jellyfin` or `shoko`). It takes the plugin's details from the `manifest.json` on
that repository's branch, and its versions from the `manifest.json` attached to every published
release. Jellyfin gets releases only; Shoko also gets previews, merged by the same rules as the
plugin's own feed (a stable release replaces a preview of its version, never the other way round).
A plugin with no releases yet is left out.

The **Update plugin manifests** workflow rebuilds `jellyfin-manifest.json`, `shoko-manifest.json`
and the legacy `manifest.json` every hour, on manual run, and on a `plugin-released` repository
dispatch, and commits them when something changed.

To add a plugin, add its repository and platform to `sources.json`.

To test and rebuild locally:

```sh
python3 -m unittest discover -s scripts/tests -v
GH_TOKEN=$(gh auth token) python3 scripts/build_manifest.py
```
