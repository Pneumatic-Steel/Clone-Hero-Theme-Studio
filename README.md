# Clone Hero Theme Studio

Standalone Windows theme, logo, splash, VFX, and SFX editor for **Clone Hero v1.1**.

## Features

* **Colors & Opacity:** Customize background gradients, menu panels, accent/smoke colors, panel opacity, and background dimming—either synced across all screens or styled separately for the Main Menu and Song List.
* **Custom Backgrounds:** Apply static images or looping videos with Fill, Fit, and Stretch scaling.
* **Logo Editor & VFX:** Use the stock logo, tint it, or drop in a custom image with drag-to-position, scaling, glow, and animated VFX.
* **Custom Splash Text & VFX:** Keep stock, hide it, or add custom splash lines with per-line colors, positioning, scaling, and animated VFX.
* **Menu SFX:** Swap menu sounds using built-in SFX packs or your own custom audio files with volume control.
* **Live Preview:** Preview Title, Main Menu, and Song List changes before applying.
* **Presets & Theme Cycle:** Includes built-in presets (including **Mario**), preset Import/Export, and optional favorite cycling on launch.
* **One-Click Restore Stock:** Automatically backs up your original files before patching so you can revert to vanilla Clone Hero anytime.

## Quick Start

1. Download the latest `.exe` from the [Releases](https://github.com/Pneumatic-Steel/Clone-Hero-Theme-Studio/releases) page.
2. Close Clone Hero completely.
3. Run `Clone Hero Theme Studio.exe` and point **Game Data** to your `Clone Hero_Data` folder.
4. Pick a preset (try **Mario** at the bottom of the dropdown) or build your own, then click **Apply Theme to Clone Hero**.
5. Click **Restore Stock** anytime to return to vanilla Clone Hero.

> **Windows SmartScreen Note:** Because this is a free, unsigned community-built `.exe`, Windows may show a warning on first run. Click **More info → Run anyway**. All Python source files are right here in this repo if you want to inspect or build it yourself.

## Good to Know

* **Clone Hero v1.1 (Windows) only:** Built specifically for Clone Hero v1.1 on Windows. Your songs, scores, and profiles live in a separate folder and are never touched.
* **Set it and forget it:** Apply your theme, close Theme Studio, and launch Clone Hero normally—nothing runs in the background.
* **Automatic update protection:** If Clone Hero receives an update or hotfix, Theme Studio detects the version change automatically so outdated backups never overwrite new game files.
* **Installed in `Program Files`?** Windows locks down `C:\Program Files\Clone Hero`. If clicking Apply gives a permission error, right-click `Clone Hero Theme Studio.exe` and choose **Run as administrator**.
* **Portable installs:** If you use a looping video background on a Portable install, you may need to turn menu videos on manually inside Clone Hero's in-game settings.

## Requirements

* Windows 10 / 11 (64-bit)
* Clone Hero v1.1 (Windows)
