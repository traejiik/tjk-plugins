<h1 align="center">traejiik's plugins</h1>

<p><img src="assets/readme-banner.svg" alt="AniDōki, Task Timeline and Metia" width="100%"></p>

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
