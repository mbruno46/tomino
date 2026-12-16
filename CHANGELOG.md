# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]


## [1.2] - 2026-12-16

### Added

- Many more autocomplete suggestions: the math commands and environments of LaTeX,
  amsmath and amsfonts (e.g. `\varepsilon`, `\iint`, `\mathbb`, `align`, `pmatrix`)
  and text commands such as `\eqref{}`
- Math commands are also suggested with their arguments, e.g. `\frac{}{}` next to `\frac`,
  with the cursor placed in the first pair of braces
- Label suggestions also after `\eqref{` and `\pageref{`
- Suggestions for other LaTeX packages can be added with `./latexdb -i <package>`
  (see README)
- Clicking the active side bar icon shows/hides the side bar, like Cmd/Ctrl+B

### Changed

- The autocomplete popup appears from the second character after `\` (e.g. `\be`)
  and only while typing; arrow keys and shortcuts close it

### Fixed

- `\%` no longer highlighted as a comment
- Greek letters, arrows and basic relations missing from autocomplete


## [1.1] - 2026-11-27

### Added

- "Check for updates…" (in the tomino menu on macOS, under File elsewhere): updates
  tomino with `git pull` and restarts it
- Detect changes to open files made outside tomino: choose to reload the new
  version (cursor position kept) or keep the current one
- macOS installer (`install-macos.sh`, runnable with `curl ... | sh`): installs
  `tomino.app` in `~/Applications` following the `release` or `develop` branch,
  and optionally a `tomino` terminal command
- `tomino <folder>` / `src/main.py <folder>` opens that folder at startup
- `./tomino` launcher in the repository, to run tomino from a downloaded copy
  (creates the Python environment on first use, runs detached from the terminal)

### Removed

- GitHub Actions app builds: tomino is now installed from source (see README)
- `pyinstaller` from `requirements.txt` (only needed for optional manual builds)

### Fixed

- Closed tabs are now fully released instead of lingering in memory
- `latexmk`/`synctex` not found when tomino is started from the Dock or Finder (macOS)
- PDF not shown after a compile error in a previous run (e.g. duplicate bibtex
  entries), although latexmk had nothing left to do


## [1.0] - 2026-07-14

Complete rewrite: **tomino** is now a native desktop app built with Python and PyQt6,
replacing the previous Vue3/Vite/Tauri stack. This is a full break from the `0.x`
releases below — no migration path, own versioning going forward.

### Added

- Three-panel desktop UI: file browser + table of contents, tabbed editor, PDF viewer
- Autocomplete for LaTeX commands, math symbols, environments, cross-references,
  citations, and file paths (`\input`, `\bibliography`, `\includegraphics`)
- Syntax highlighting, line numbers, indentation-aware editing, line commenting
- Find bar
- LaTeX compilation via `latexmk`, run in the background so the UI never freezes,
  with inline log view on compile errors
- PDF viewer with zoom/fit controls, preserving scroll position across recompiles
- SyncTeX support: double-click in the editor jumps to the matching PDF location
  and vice versa
- macOS and Linux app bundles via PyInstaller


## [0.4.2] - 2023-05-01

### Added

- New file browser engine, with new internal file system responding to file deletion/creation/modification
- Addded suggestion for bib and tex files, alongside figures

### Fixed

- Fixed scrolling bug in suggestions/autocomplete
- Fixed bug rebuilding pdf viewer on latex error; now focus page preserved


## [0.4.0] - 2023-03-20

### Added

- New rendering engine with better memory efficiency (only pages in viewport are rendered) and better zoom handling and several bug fixes
- Extended latex support also for math commands

### Fixed

- Fixed bug Cmd/Ctrl+R not working from editor
- Fixed bug comment not updating selection/caret
- Fixed bug wrong repainting pdf pages (canvas) on zoom
- Fixed bug rendering last page of document on scroll
- Changed pdf.js version to 2.14.305 from 2.12.313; `core-js` required

## [0.3.3] - 2023-03-04

### Changed

- Fixed latex compilation bug: `$PATH` env variable is now properly set when tomino launches `latexmk`
- Fixed PDF viewer bug: `pdfjsLib.GlobalWorkerOptions` is now properly initialized with pdfjsWorker

## [0.3.2] - 2023-03-03

- First stable release of tomino

### Added

- Menus with basic functionalities (File, Edit, Window, Help)
- Left side bar, with buttons to fold the browser, recompile and open Settings panel
- Settings panel
- Browser module to browse files of a project. Features add file and folders, automatic file system watcher.
- Main editor to edit .tex and .bib files. Features syntax highlighting, find/replace, autocomplete, undo/redo history
- PDF Viewer to display compiled pdf. Features zoom functionalities, scroll. The page view is preserved after recompilation.
