# <img src="icons/icon.png" height='48px' style='vertical-align: bottom'> tomino

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A lightweight and intuitive TeX editor for the everyday physicist. **tomino** is a native
desktop app built with Python and PyQt6, with a three-panel layout: a file browser and
table-of-contents on the left, a tabbed editor in the center, and a live PDF viewer on the right.

Versions older than v1 were built using [Vue3](https://vuejs.org), [Vite](https://vitejs.dev) and [Tauri](https://tauri.app), and supersededed the older predecessor [ToM](https://github.com/mbruno46/ToM).

- **Website:** https://mbruno46.github.io/tomino/
- **Source code:** https://github.com/mbruno46/tomino/
- **Bug reports:** https://github.com/mbruno46/tomino/issues

### Features

- File browser and auto-generated table of contents for the current LaTeX project
- Tabbed editor with syntax highlighting, line numbers, indentation-aware editing and line commenting
- Autocomplete for LaTeX commands, math symbols, environments, cross-references, citations,
  and file paths (`\input`, `\bibliography`, `\includegraphics`)
- Background LaTeX compilation via `latexmk`, with inline log view on compile errors
- PDF viewer with zoom/fit controls, preserving scroll position across recompiles
- SyncTeX support: double-click in the editor jumps to the matching PDF location, and
  double-click in the PDF jumps back to the matching source line

### Authors

Copyright (C) 2023-2026, Mattia Bruno

## Requirements

 - `python3` (3.9 or newer) and `git`. On macOS, Python can be installed from [python.org](https://www.python.org/downloads/macos/) and git with `xcode-select --install`
 - `latexmk` for the compilation of LaTeX files. Instructions to install it on your system can be found [here](https://mg.readthedocs.io/latexmk.html)
 - `synctex` (bundled with most TeX Live/MiKTeX installs) for double-click navigation between the editor and PDF viewer

## Installation

tomino is pure Python: it runs directly from its source code, inside its own Python environment.

### macOS

Open the Terminal and run

```bash
curl -fsSL https://raw.githubusercontent.com/mbruno46/tomino/release/install-macos.sh | sh
```

The installer asks two questions:

1. **Install `tomino.app` in `~/Applications`?** The app contains its own copy of tomino and
   of its Python environment, and shows up in Spotlight, Launchpad and the Dock. You also choose
   which branch it follows: `release` (stable, recommended) or `develop` (latest changes).
2. **Install the `tomino` terminal command?** You choose the folder (default `~/.local/bin`);
   then `tomino` starts the editor and `tomino path/to/folder` (or `tomino .`) opens a folder directly.

Nothing needs to be downloaded by hand. To update tomino later, use **Check for updates…** in
the tomino menu; running the installer again also updates an existing installation, or switches
its branch. When started from the Dock or with the `tomino` command,
tomino's output (e.g. error messages) is written to `~/Library/Logs/tomino.log`.

The installer can also be run from a downloaded copy of the repository, with `sh install-macos.sh`.
In that case the `tomino` command can be installed without the app, running tomino from that
folder (which then must not be moved or deleted).

### Running from a copy of the repository (macOS and Linux)

```bash
git clone https://github.com/mbruno46/tomino.git
cd tomino
./tomino                         # optionally followed by a folder to open
```

On first use `./tomino` offers to create the Python environment (`./pyenv`). **Check for
updates…** (File menu, or the tomino menu on macOS) works here too, as long as the copy has no
local changes. tomino then runs
independently of the terminal, which can be closed; its output goes to `~/Library/Logs/tomino.log`
(macOS) or `~/.local/state/tomino.log` (Linux). `./tomino` can be linked into a folder in your
PATH, e.g. `ln -s "$PWD/tomino" ~/.local/bin/tomino`.

To remove tomino, delete `~/Applications/tomino.app` and the `tomino` command.

### Autocomplete packages

tomino suggests the commands of LaTeX itself, amsmath and amsfonts. Suggestions for other
packages can be added with `latexdb`, from a copy of the repository:

```bash
./latexdb -i amssymb             # add the commands and environments of amssymb
./latexdb -l                     # list the available packages
./latexdb -t amssymb             # show what a package suggests
./latexdb -a mymacros math '\Tr' # add your own command (math, text or environments)
```

The lists are downloaded from [TeXstudio](https://github.com/texstudio-org/texstudio/tree/master/completion)
(the package name must match one of its `.cwl` files) and saved in
`~/.local/share/tomino/packages/`. They are loaded when tomino starts. To remove a package,
delete its file from that folder.

### Linux

Run tomino from a copy of the repository, as described above.

### Standalone bundle (optional)

`tomino.spec` builds a self-contained app bundle with [PyInstaller](https://pyinstaller.org),
for macOS or Linux; see the instructions at the top of that file.
