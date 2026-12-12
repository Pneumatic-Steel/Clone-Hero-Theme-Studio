\# Clone Hero Theme Studio



A standalone Windows desktop editor for customizing \*\*Clone Hero v1.1\*\* menus, backgrounds, logos, splash text, shader VFX, and menu SFX—with a live preview and automatic stock backups. No MelonLoader, BepInEx, or manual Unity asset editing required.



\## Features

\* \*\*Live Interactive Preview:\*\* Switch between Title Screen, Main Menu, and Song List views, and drag the logo or splash text directly into position.

\* \*\*Full UI \& Settings Tinting:\*\* Recolor and adjust opacity across the Main Menu, Song List, and Settings menu (including General, Audio, Video, and Gameplay sub-menus), with split Main Menu / Song List styling.

\* \*\*Custom Backgrounds \& Videos:\*\* Use custom gradients, static images, or looping background videos with dim and fit controls.

\* \*\*Logo Editor \& Shader VFX:\*\* Keep the stock logo, tint it to your accent color, or drop in a custom PNG (auto-trimmed) with scale, offset, glow, and animated shader VFX—plus automatic Unity boot-splash replacement.

\* \*\*Custom Splash Text \& VFX:\*\* Keep stock, hide, or add up to 5 custom splash lines with per-line colors and animated shader VFX (like RGB).

\* \*\*Custom Menu SFX \& Theme Cycle:\*\* Swap menu sound effects and rotate automatically through your favorite presets.

\* \*\*Safe One-Click Restore:\*\* Automatically backs up your original game files to `Clone Hero\_Data\\\_stock\_backup\\` on first apply so \*\*Restore Stock\*\* always returns you to vanilla.

\* \*\*Built-In Showcase Preset:\*\* Includes a locked `Mario` example preset out of the box so you can see custom visuals, RGB splash lines, logo VFX, and SFX working immediately.



\## Quick Start

1\. Download `Clone-Hero-Theme-Studio-v1.0.zip` from the \*\*\[Releases](../../releases)\*\* page and extract it anywhere.

2\. Close Clone Hero completely.

3\. Run `Clone Hero Theme Studio.exe` and point \*\*Game Data\*\* to your `Clone Hero\_Data` folder if it is not detected automatically.

4\. Pick a preset (try \*\*Mario\*\* at the bottom of the dropdown) or build your own, then click \*\*Apply Theme to Clone Hero\*\*.



> \*\*Windows SmartScreen Note:\*\* Because this is an unsigned community-built `.exe`, Windows Defender SmartScreen may show a warning on first run. Click \*\*More info → Run anyway\*\*. All Python source files are included in this repository so you can inspect or build it yourself.

## Good to Know

* **Clone Hero v1.1 (Windows) only:** Built for Clone Hero v1.1 on Windows. Your songs, scores, and profiles live in a separate folder and are never touched.
* **Set it and forget it:** Apply your theme, close Theme Studio, and launch Clone Hero normally—nothing runs in the background.
* **Automatic update protection:** If Clone Hero gets an update or hotfix, Theme Studio detects the version change automatically so outdated backups never overwrite new game files.
* **Installed in `Program Files`?** Windows locks down `C:\Program Files\Clone Hero`. If clicking Apply gives a permission error, right-click `Clone Hero Theme Studio.exe` and choose **Run as administrator**.
* **Portable installs:** If you use a looping video background on a Portable install, you may need to turn menu videos on manually inside Clone Hero's in-game settings.
* **Windows "Protected your PC" popup:** Because this is a free, unsigned indie tool, Windows SmartScreen may warn you on first launch. Click **More info → Run anyway** (or inspect and run the open Python source code right from this repo).

\## Requirements

\* Windows 10 / 11 (64-bit)

\* Clone Hero v1.1 (tested on `v1.1.0.6161-final`)

