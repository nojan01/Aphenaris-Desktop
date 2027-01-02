<div align="center">
  <img src="assets/aphenaris.png" width="104" alt="Aphenaris logo">
  <h1>Aphenaris Desktop</h1>
  <p><strong>A customizable desktop for Debian 13 and GNOME 48</strong></p>
  <p><a href="https://github.com/nojan01/Aphenaris-Desktop/releases/tag/v1.0.4">1.0.4</a> · <a href="#getting-started">Getting started</a> · <a href="Docs/guide.en">User guide</a> · <a href="Docs/guide.de">German guide</a></p>
</div>

Aphenaris brings a configurable dock, desktop search and workspace profiles to your existing GNOME session. Choose the features you want during setup and manage them later in **Aphenaris Control**. You can start with just the dock and top bar, then add a file manager, an alarm clock or a system monitor.

![Aphenaris desktop with the Aurora wallpaper, a centered dock and Orbit converting kilometres to miles](Docs/screenshots/orbit.png)

## Make the desktop your own

- **Dock and top bar** — Choose the GNOME app grid or a classic menu. Drag apps and dividers into place, preview windows and keep an eye on CPU, memory and network activity.
- **Orbit** — Search apps, files and settings from the desktop. Try `= 15 km to mi` for a conversion or `?Bluetooth` to find a setting.
- **Profiles** — Switch between layouts for work, presentations and personal use from the top bar, a screen edge or a keyboard shortcut.
- **Wallpapers** — Pick a still or animated scene. Rotate through your selection across all monitors with a customizable crossfade.
- **Mission Control** — Open Aphenaris → Workspaces → Mission Control or press Super+Alt+M. Drag window previews between workspaces and monitors. Choose dynamic or fixed workspaces in Control → Desktop.
- **Notification center** — Search recent notifications, pause recording or clear the history. Locking clears the in-memory history.
- **Accessibility** — Adjust text size, contrast and animations. Hold **Ctrl+Alt** and press **Tab** to move keyboard focus to Orbit.

### A quick look at your day

Press **Super+Alt+N** to open Nova. It brings together today's calendar events, weather from GNOME Weather, system usage and available updates. Press **Esc** to return to your work.

### Browse folders side by side

Voyager lets you choose a different view for each pane. Browse thumbnails in Pictures while checking file sizes and modification dates in Documents.

![Aphenaris Voyager showing Pictures and Documents side by side on the Orbital wallpaper](Docs/screenshots/voyager.png)

## Optional components

| Component | What it adds |
| --- | --- |
| Voyager | A multi-pane file manager with tabs, previews, folder synchronization and queued transfers. You can make it the default for folders. |
| Pulsar | A desktop alarm clock with custom sounds, snooze and startup options. |
| Aphenaris Atlas | Combines the former System Monitor with hardware and firmware inventories, live charts, sensors and kernel diagnostics. |
| Desktop Icons NG | Files, folders and shortcuts on the desktop. |
| Login and boot themes | Separate options for the GDM login screen, GRUB menu and Plymouth splash screen. |

## Getting started

**1.0.4** · Debian 13 · GNOME 48 · x86-64 · English and German

1. Open the [1.0.4 release](https://github.com/nojan01/Aphenaris-Desktop/releases/tag/v1.0.4) and download the `aphenaris-installer` package ending in `_all.deb`. The assistant includes the five optional Aphenaris packages. Debian repositories supply dependencies and Desktop Icons NG.
2. Open the verified package in your package manager. Installing it adds the setup assistant. Press **Super**, search for **Set up Aphenaris** and open it with your regular user account.
3. Choose your desktop features and review the selection before installing. The boot theme changes GRUB and rebuilds the initial RAM disk, so leave it unchecked if you want to keep your current boot configuration.
4. Save your work, sign out and sign back in. Open **Aphenaris Control** from the top-left logo or search for it in the application overview.

### Where is the setup assistant after installation?

After initial setup, **Set up Aphenaris** disappears from the application menu and GNOME search for your account. The assistant is still installed. Click the top-left logo or press **Super** and search for **Aphenaris Control**.

- To change desktop components, open **Installation → Update desktop**.
- To manage system-wide packages, open **Installation → System packages for all users**.

### Updates and removal

The built-in updater verifies the release catalog with Ed25519 and checks each package against its SHA-256 digest. Click the update indicator to review available packages. Sign out and back in after a desktop extension update.

Use **Aphenaris Control → Installation** to manage components, back up settings or remove Aphenaris. Keep a separate backup of important files before changing system components.

### Moving from the previous test repository

For 0.6.x, install 1.0.4 manually once and run setup again to refresh your profile. RC1 and RC2 clients can use Aphenaris Updates. Public downloads require no GitHub account.

## Documentation and source

- [English user guide](Docs/guide.en) and [German user guide](Docs/guide.de)
- [Release history and matching source archives](https://github.com/nojan01/Aphenaris-Desktop/releases)
- [Build instructions](PUBLIC-BUILD.md) and [translation guide](i18n/README.md)

## Licensing

Original Aphenaris code is licensed under [GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt). Component-specific terms apply, including MIT for [Pulsar](Pulsar/src/LICENSE). Original wallpapers and documentation use [CC BY 4.0](LICENSES/CC-BY-4.0.txt). The logo has separate terms. See the [license overview](LICENSE) and [third-party notices](RECHTE.md).

© 2026 N. Jander

## Translations

Download the [translation template](i18n/templates/Aphenaris.json) for this version or use the copy bundled with Aphenaris Control. See the [English guide](Docs/guide.en) for language settings.
