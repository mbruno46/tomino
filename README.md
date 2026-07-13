# <img src="icons/icon.png" height='48px' style='vertical-align: bottom'> tomino

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Publish](https://github.com/mbruno46/tomino/actions/workflows/release.yml/badge.svg)](https://github.com/mbruno46/tomino/actions/workflows/release.yml)
[![Latest Release](https://img.shields.io/github/v/release/mbruno46/tomino)](https://github.com/mbruno46/tomino/releases/latest)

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

 - `latexmk` for the compilation of LaTeX files. Instructions to install it on your system can be found [here](https://mg.readthedocs.io/latexmk.html)
 - `synctex` (bundled with most TeX Live/MiKTeX installs) for double-click navigation between the editor and PDF viewer

## Installation

### macOS

*Note: the app is free software and not signed for macOS. As a consequence, 
macOS prevents its installation and execution.
To use tomino on macOS users should follow the instructions below.*

  * Download the lastest `.tar.gz` release from [here](https://github.com/mbruno46/tomino/releases/), unpack it and run the following command
```bash
xattr -dr com.apple.quarantine /path/to/tomino.app
```

### Linux

No prebuilt Linux release is published yet (CI currently only builds macOS bundles). To run tomino on Linux, build it from source:

```bash
git clone https://github.com/mbruno46/tomino.git
cd tomino
sh bootstrap.sh python3          # creates ./pyenv and installs dependencies
./pyenv/bin/pyinstaller -y tomino.spec   # optional: builds a standalone bundle in dist/
```

Or run it directly without building a bundle:

```bash
./pyenv/bin/python src/main.py
```

