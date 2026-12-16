# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

**tomino** is a lightweight, desktop TeX/LaTeX editor for physicists, built with Python and PyQt6. The UI is a single `QMainWindow` split into three vertical panels:

- **Left** — `Browser` (`src/browser.py`): a toggleable side panel with a vertical toolbar switching between a file-system tree (`FileBrowserTree`) and a table of contents (`TOC`) generated from the parsed LaTeX document. The panel is shown/hidden with Cmd/Ctrl+B or by clicking the active toolbar icon (clicking any icon while hidden shows it on that tab); both go through `MainWindow.toggle_browser_visibility`, and `ToolBar.highlight()` highlights the active icon only while the panel is shown. Visibility checks use `isHidden()`, not `isVisible()` (false for every widget before the window is shown).
- **Center** — `FileEditor` (`src/editor.py`): a tabbed `QPlainTextEdit`-based editor with line numbers, syntax highlighting, and autocomplete, plus a `Finder` (`src/finder.py`) find/replace bar docked below it.
- **Right** — `Viewer` (`src/viewer.py`): a `QPdfView`-based PDF viewer with zoom/fit controls and a log/error panel that is shown when LaTeX compilation fails.

Only versions v1+ use this Python/PyQt6 stack. Older versions (pre-v1) were a Vue3/Vite/Tauri app; their GitHub releases (v0.x, `.dmg`/`.AppImage`/`.deb`) are the only ones with prebuilt binaries. Do not reuse Tauri-era assumptions.

## Commands

There is no test suite, linter, or formatter configured in this repo — don't invent one.

```bash
# one-time environment setup (creates ./pyenv venv and installs requirements.txt)
sh bootstrap.sh python3

# run the app (repo-root launcher: follows symlinks, offers to create ./pyenv if missing, passes args through;
# starts tomino detached with nohup, output to ~/Library/Logs/tomino.log or ~/.local/state/tomino.log)
./tomino

# or directly, in the foreground with output in the terminal (use this when debugging)
./pyenv/bin/python src/main.py

# run the app opening a folder directly (any existing directory as first argument)
./pyenv/bin/python src/main.py path/to/folder

# run the app in debug mode (auto-opens the folder hardcoded in main.py: MainWindow.__init__)
./pyenv/bin/python src/main.py -d

# macOS install (see "Distribution" below)
sh install-macos.sh

# optional standalone bundle (pyinstaller is not in requirements.txt)
./pyenv/bin/python -m pip install pyinstaller && ./pyenv/bin/pyinstaller -y tomino.spec
```

`latexmk` must be installed on the system for LaTeX compilation to work (invoked as a subprocess, see `latex.py`).

### latexdb helper script

`./latexdb` (repo root, standalone stdlib-only script, `#!/usr/bin/env python3` — not part of `src/`) manages the autocomplete packages: one JSON file per LaTeX package with three lists, `math` (bare name plus one entry per argument shape: `\alpha`, `\frac`, `\frac{}{}`, `\sqrt[]{}`; delimiter commands, TeXstudio class `K`/`M` such as `\left`/`\big`, only bare), `text` (arguments as empty `{}`/`[]`, `\section{}`, `\usepackage[]{}`) and `environments` (names after `\begin{`). By default it works on the user packages in `~/.local/share/tomino/packages` (`$XDG_DATA_HOME`); `--builtin` switches to the committed `src/packages`.

- `-l` lists packages, `-t PKG` shows one (the user file if it exists, as tomino loads it), `-a PKG KEY WORD` adds one entry.
- `-i PKG [PKG ...]` downloads TeXstudio completion word lists (`texstudio-org/texstudio/completion/<pkg>.cwl`; falls back to `curl` when Python's own HTTPS fails, e.g. python.org builds without certificates) and merges the missing entries: `\begin{env}` → `environments`, `#m` → `math`, everything else → `text`; skipped: hidden `S`, rare `*`, context-restricted `/...` (e.g. siunitx units), `@` commands, `#keyvals`/`#ifOption` blocks. It only adds, never removes, so hand-made entries survive and re-running is idempotent.
- Built-in packages are tex, amsmath, amsfonts (the ones every document can be assumed to have). They are curated by hand and content-wise predate the per-package layout: do not blindly `--builtin -i tex` (note: `--builtin` must come before `-i`, which takes all following words as package names), which would add hundreds of plain-TeX text commands. Other packages (amssymb, mathtools, physics, ...) are deliberately left out until the settings pane lets users enable them, see `ROADMAP.md`. The JSON files are committed, not fetched at install time.

## Architecture

### LaTeX document model (`src/latex.py`)

- `TexFile` parses a `.tex` file line-by-line with regex to find LaTeX commands (`\tag[square]{curly}`), builds a tree of `TexNode`s, and recursively follows `\input{...}` to build a tree of child `TexFile`s (and `BibFile`s for `\bibliography{...}`). Each `TexFile`/`BibFile` watches its own file via `QFileSystemWatcher` and re-parses itself on change, incrementally updating global autocomplete registries (`ref`, `cite` from `autocompleter.py`) and the TOC.
- `TexModel` (a `QAbstractItemModel`) is a **module-level singleton** (`latex.model`) that backs the `TOC` tree view in the browser panel. It's populated by section-like commands (`chapter`/`section`/`subsection`, see `latex_sections`) as files are parsed.
- `latex.init(filename)` is the entry point called when the user double-clicks a `.tex` file in the browser to set it as the "main" document; it resets `latex.model` and builds the `TexFile` tree from that file.
- `Compiler` is a `QThread` that shells out to `latexmk` (weak = normal recompile, hard = force + clean recompile), emitting a `success` signal consumed by `MainWindow.recompile` in `main.py` to load the resulting PDF or show the `.log` file as an error.

### Autocomplete (`src/autocompleter.py`)

- Keyword lists come from per-package JSON files (see latexdb above): `load_packages(names)` looks up `<name>.json` in `USER_DIR` (`~/.local/share/tomino/packages`) first, then `BUILTIN_DIR` (`src/packages`), and returns the three lists merged over packages but kept separate (`AutoCompleter.keywords`); `math` + `text` are combined only when fed to the basic completer (no math-mode detection yet), `environments` go to the `\begin{` one. `enabled_packages()` = `DEFAULT_PACKAGES` (tex, amsmath, amsfonts) + every user package, until the settings pane stores a selection; `AutoCompleter.load_packages()` (re)loads them, at startup and later on "Apply". The lists are sorted case-insensitively and the two completers use `CaseInsensitivelySortedModel` so `QCompleter` does binary search (the dynamic completers stay unsorted).
- `AutoCompleterBasic.onActivated` puts the cursor in the first empty `{}`/`[]`/`()` of the choice (`\section{|}`, `\usepackage[|]{}`, `\SI{|}{}`); bare entries (`\frac`) leave the cursor after them. The bare form sorts first, so `\fr` + Enter gives `\frac`; typing `\frac{` narrows the popup to `\frac{}{}`.
- `AutoCompleter` (constructed once as `editor.completer`, shared across all open tabs) dispatches to per-command-type `QCompleter` subclasses (`AutoCompleterBasic` for generic `\cmd`, `AutoCompleterEnvironments` for `\begin{...}` snippets, `AutoCompleterGeneric` for `\input`/`\bibliography`/`\includegraphics`, `AutoCompleterRef`/`AutoCompleterCite` for cross-references) based on regex-matching the command name before the cursor. Each key of `self.completers` is a trigger (`\key{` or `\key[...]{`); several keys can share one completer (`ref`, `eqref`, `pageref` → `ref`), so a new command taking a label or citation key is one dict entry.
- When it pops up: `Editor.keyPressEvent` calls `check_and_launch()` only for keys that type printable text or Backspace/Delete; other keys (arrows, Home/End, shortcuts) call `closeAll()`, bare modifiers do nothing. The basic completer additionally waits for `MIN_PREFIX` (= 2) characters after `\` (`\be` pops up, `\b` does not); the `\begin{`/`\ref{`/`\cite{`/... completers pop up right after the brace.
- `ref` and `cite` are dynamic `AutoCompleterMultiple` registries keyed by source filename, kept in sync by `TexFile`/`BibFile` as documents are parsed/edited so that label/citation suggestions update live as files change elsewhere in the project.
- Completers holding project-specific keywords set the class flag `dynamic = True` (`AutoCompleterGeneric`, `AutoCompleterMultiple`); `AutoCompleter.reset()` clears every completer with that flag, so new dynamic completers must set it rather than being listed by hand.
- Autocomplete keyword updates for files (input/bibliography/includegraphics completions) are driven by `FileBrowserTree`'s `QFileSystemModel` row insert/remove signals in `browser.py`, not by the editor itself.

### Editor (`src/editor.py`)

- `Editor` is a `QPlainTextEdit` subclass with a custom `NumberBar` gutter widget (paints line numbers, redraws on `updateRequest`) and a `Highlighter` (`src/highligher.py`, regex-based `QSyntaxHighlighter` for commands/brackets/comments).
- `FileEditor` is the `QTabWidget` holding all open `Editor` tabs; it dynamically installs undo/redo/cut/copy/paste/comment wrapper methods that forward to `self.currentWidget()`, and tracks modified/unmodified state in tab labels (prefixing `* ` when dirty).
- Indentation, commenting (`Ctrl+/`), and completer key handling (arrow keys/tab/enter get forwarded to the completer popup instead of the text edit when it's visible) all live in `Editor.keyPressEvent`.
- External changes: each `Editor` owns a `QFileSystemWatcher` on its file, handled by `FileEditor.on_disk_change`. It compares the disk content with the buffer (so tomino's own saves and duplicate notifications are ignored), re-adds the path after atomic replaces, then asks the user to switch (`FileEditor.reload`: `setPlainText` + restore cursor line/column and scroll; undo history is reset) or keep (tab marked dirty). `close_file` disconnects the editor's signals before `deleteLater()`, since an unhandled exception in a slot aborts a PyQt6 app.

### Settings & theming (`src/settings.py`, `src/style.py`)

- `settings.init()` builds `QPalette`/`QFont` dicts (`settings.app`, `settings.editor`, `settings.browser`, `settings.viewer`) from a single hardcoded `themes["dark"]` dict — there is currently only one theme, and no persisted user config despite `SettingsWindow` existing as a stub (only font-size spinbox, not yet wired up).
- `style.py` builds Qt stylesheet strings from the same theme dict for tab bars, browser toolbar, PDF viewer toolbar, finder bar, and splitter handles.
- SVG toolbar icons are recolored at runtime per-theme via `src/svg.py` (`create_icon`), which parses the SVG string with `QDomDocument` and rewrites `stroke`/`fill` attributes rather than shipping separate icon assets per color.

### Menu wiring (`src/main.py`)

- Menus are declared as data (`menus` dict: label → list of `(text, shortcut, action_path)`, with an optional 4th field `QAction.MenuRole`, e.g. `ApplicationSpecificRole` moves an entry into the macOS app menu), and `get_nested_attr` resolves dotted action paths (e.g. `'file_editor.save_file'`) against `self` at menu-build time — when adding a menu action, prefer extending this dict over writing bespoke `QAction` wiring.

### Updater (`src/updater.py`)

- "Check for updates…" (`updater.check`): tomino always runs from a git checkout (the installed app contains a clone), so updating is `git pull --ff-only` on the branch the copy follows, plus `pyenv/bin/python -m pip install -r requirements.txt` only when `requirements.txt` changed. `ROOT` is the repo root derived from `__file__`.
- `Check`/`Update` are `QThread`s that store `self.result`; `Updater.start` reads it on the thread's `finished` signal (not a custom signal emitted from `run`, so the thread object is never replaced while still running).
- git runs with `GIT_TERMINAL_PROMPT=0` and `ssh -o BatchMode=yes` plus timeouts, so it fails instead of hanging on a password/passphrase prompt (no terminal when started from the Dock).
- It refuses (with a message) when the copy is not a git checkout, has edits to tracked files, or has local commits. Before updating, `FileEditor.confirm_unsaved()` offers to save all modified tabs or cancel.
- Restart: on success it sets `updater.restart_requested`, closes the window and quits; the end of `main.py` then calls `os.execv(sys.executable, [sys.executable] + sys.argv)`, so the same process (same Dock identity, log redirection, folder argument) runs the new code.

### SyncTeX (`src/synctex.py`)

- `Synctex` shells out to the external `synctex` CLI (bundled with TeX Live/MiKTeX, same tier of dependency as `latexmk`) rather than parsing `.synctex.gz` directly — `forward()` wraps `synctex view` (source line/column → PDF page/point), `backward()` wraps `synctex edit` (PDF page/point → source file/line). Both parse the CLI's repeated `key:value` stdout blocks and return `None` on any failure (missing binary, no `.synctex.gz`, no match).
- `Editor.mouseDoubleClickEvent` (`src/editor.py`) computes the 1-indexed line/column under the cursor and calls `MainWindow.sync_to_pdf`; `PDFViewer.mouseDoubleClickEvent` (`src/viewer.py`) computes the clicked page/point (accounting for `pageSpacing()` and the current `zoomFactor()`) and calls `MainWindow.sync_to_source`. Both widgets reach `MainWindow` via a plain `app` reference threaded through their constructors, matching the convention `Browser`/`FileBrowserTree`/`TOC` already use for cross-panel navigation (direct `self.app.xxx` calls, not Qt signals).
- `MainWindow.main_tex_file` remains the single source of truth for the PDF path (`self.main_tex_file.replace('.tex', '.pdf')`), consistent with how `recompile` derives it.

## Roadmap and changelog

Planned features and known gaps are in `ROADMAP.md` (the single place for them, don't repeat them here); `CHANGELOG.md` only records changes that were made, with an `[Unreleased]` section on `develop`.

## Distribution

tomino is distributed as source and runs from its own venv; there is no CI build (the GitHub release workflow was removed).

- `install-macos.sh` (repo root, POSIX `sh`, meant to be run as `curl -fsSL https://raw.githubusercontent.com/mbruno46/tomino/release/install-macos.sh | sh`) asks two questions, reading answers from `/dev/tty` so it works when piped (no terminal → every question takes its default):
  1. install `~/Applications/tomino.app`: a hand-written bundle (`Info.plist`, `icon.icns`, a `Contents/MacOS/tomino` shell launcher logging to `~/Library/Logs/tomino.log`) that contains its own `git clone` of the repo plus `pyenv/` in `Contents/Resources/tomino`, following `release` (default) or `develop`. The bundle is built in a temp dir inside the target folder and only then swapped in; a replaced bundle is moved to `~/.Trash`, never `rm`'d. Re-running offers update (`git pull --ff-only`) / reinstall / skip.
  2. install a `tomino` command (default `~/.local/bin`): with the app it runs `open -n -a tomino.app --args <absolute folder>` (so it shows as tomino in the Dock; output goes to the log), otherwise it execs the local repo's `pyenv/bin/python src/main.py`.
- Dock/menu-bar identity: macOS names a process after the bundle whose `Contents/MacOS` holds its executable, so `pyenv/bin/python` shows up as "Python". For framework builds (python.org, Homebrew) the installer copies `<base_prefix>/Resources/Python.app/Contents/MacOS/Python` to `tomino.app/Contents/MacOS/python`, re-signs it ad hoc (`codesign --force --sign -`; the original signature is bound to Python.app and the copy is killed with SIGKILL otherwise), and the launcher runs it with `PYTHONPATH` = the venv's site-packages. Non-framework Pythons fall back to `pyenv/bin/python`. `main.py` also sets `icons/icon.png` as the window icon, so the Dock icon is right even when running as plain Python.
- Apps started from the Dock/Finder/`open` get launchd's minimal PATH (no `/Library/TeX/texbin`): `main.py`'s `extend_path_from_login_shell()` appends the login shell's PATH (`$SHELL -l -c`) on macOS, only when `latexmk` or `synctex` is not found, so terminal launches are unaffected.
- `Info.plist` sets `LSRequiresNativeExecution`: without it LaunchServices started the shell launcher under Rosetta on Apple Silicon, and the arm64-only PyQt6 wheels failed to load.
- Launchers the installer writes contain the marker line `# tomino-launcher (created by install-macos.sh)`; the installer refuses to overwrite a `tomino` file without it. An uninstall option is intentionally not implemented yet.
- pip is always invoked as `pyenv/bin/python -m pip` (also in `bootstrap.sh`): the venv is moved after creation, which breaks the absolute shebang in `pyenv/bin/pip`.
- `TOMINO_REPO_URL`, `TOMINO_APPS_DIR`, `TOMINO_BIN_DIR` override the installer's defaults, for testing without touching `~/Applications` or the real bin folder.
- The README's curl URL points at the `release` branch, so installer changes only reach users once merged into `release`.
- `tomino.spec` (PyInstaller) is kept for optional manual builds of a self-contained bundle (bundles `icons/`, `src/packages`, `src/assets`; macOS `.app` or Linux bundle depending on `os.uname().sysname`).
- `VERSION` (plain text, e.g. `v1.0`) is the single source of truth for the version, used in the installer's `Info.plist` and in the PyInstaller bundle metadata.

### Releasing

1. On `develop`: bump `VERSION`, turn `CHANGELOG.md` `[Unreleased]` into `[X.Y] - <date>` (leaving an empty `[Unreleased]` above), commit `vX.Y`.
2. On `release`: `git merge --no-ff develop -m "Merge branch 'develop' into release (vX.Y)"`, then an annotated tag `vX.Y` on that merge commit.
3. The user pushes `develop`, `release` and the tag (the agent never pushes).
4. GitHub release from the tag (`gh release create`, only with the user's go-ahead), notes = the changelog section; GitHub attaches the source zip/tarball. A downloaded zip is not a git checkout: `./tomino` works, "Check for updates…" does not (it needs git).

The old Tauri-era `main` branch is kept for history; `release` is the default branch.
