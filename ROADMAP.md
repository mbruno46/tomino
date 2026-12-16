# Roadmap

Planned features, not yet implemented. Changes that have been made are
recorded in [CHANGELOG.md](CHANGELOG.md).

- Find/replace in the `Finder` bar (currently only "find" is supported)
- Right-click context menu in the file browser (Set Main / Preview / Delete / Rename);
  "Set Main" is currently only possible by double-clicking a `.tex` file
- Tab jumps to the next empty pair of braces after an autocompleted command, e.g. from
  the numerator to the denominator of `\frac{}{}`

## Settings

A settings pane whose choices survive updates and reinstalls.

- Stored in a single, human-editable `~/.config/tomino/settings.json`
  (`$XDG_CONFIG_HOME/tomino` if set), on macOS and Linux; never inside the repo, so
  `git pull` and the installer leave it alone
- Font and theme customization
- Changes take effect immediately, without restarting tomino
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
