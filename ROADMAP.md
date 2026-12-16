# Roadmap

Planned features, not yet implemented. Changes that have been made are
recorded in [CHANGELOG.md](CHANGELOG.md).

- Find/replace in the `Finder` bar (currently only "find" is supported)
- Right-click context menu in the file browser (Set Main / Preview / Delete / Rename)
- Autocomplete with argument placeholders for math commands too: `\frac` completes to
  `\frac{}{}` with the cursor in the first pair of braces (text commands such as
  `\section{}` already do this)

## Settings

A settings pane whose choices survive updates and reinstalls.

- Stored in a single, human-editable `~/.config/tomino/settings.json`
  (`$XDG_CONFIG_HOME/tomino` if set), on macOS and Linux; never inside the repo, so
  `git pull` and the installer leave it alone
- Font and theme customization
- Per-project `.tomino` file for project-specific options (e.g. the main file)

### Suggestions

- Autocomplete lists are per-package JSON files (`math` / `text` / `environments`):
  built-in ones in `src/packages/` (committed, reviewed by hand, generated with
  `latexdb --builtin`), user ones in `~/.local/share/tomino/packages/` (imported with
  `latexdb -i <pkg>`)
- The pane shows one checkbox per package: tex, amsmath and amsfonts always on; optional
  ones (e.g. amssymb, shipped in `src/packages/`) and user-imported ones can be checked
- "Apply" stores the enabled packages in `settings.json` and reloads the completer
  (`AutoCompleter.load_packages`); unchecking just stops loading that file, no list is
  ever modified
- Package-aware mode: enable a package's suggestions only when the document loads it
  with `\usepackage`
