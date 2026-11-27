#!/bin/sh
# tomino installer for macOS
#
#   curl -fsSL https://raw.githubusercontent.com/mbruno46/tomino/release/install-macos.sh | sh
#   or, from a downloaded copy of the repo:  sh install-macos.sh
#
# 1) installs ~/Applications/tomino.app, which contains its own git clone of
#    tomino (Contents/Resources/tomino) and Python environment
# 2) optionally installs a `tomino` terminal command
#
# For testing, TOMINO_REPO_URL, TOMINO_APPS_DIR and TOMINO_BIN_DIR override the defaults below.

set -eu

REPO_URL="${TOMINO_REPO_URL:-https://github.com/mbruno46/tomino.git}"
APPS_DIR="${TOMINO_APPS_DIR:-$HOME/Applications}"
APP="$APPS_DIR/tomino.app"
DEFAULT_BIN="${TOMINO_BIN_DIR:-$HOME/.local/bin}"
MARKER="# tomino-launcher (created by install-macos.sh)"

say()  { printf '%s\n' "$*"; }
ok()   { printf '   ✓ %s\n' "$*"; }
warn() { printf '   ⚠ %s\n' "$*"; }
die()  { printf '   ✗ %s\n' "$*" >&2; exit 1; }

# questions are read from the terminal, so they also work under `curl ... | sh`;
# without a terminal every question takes its default
if { : </dev/tty; } 2>/dev/null; then TTY=1; else TTY=0; fi

ask() {  # ask PROMPT DEFAULT  -> REPLY
    REPLY=
    if [ "$TTY" = 1 ]; then
        printf '%s' "$1" >/dev/tty
        read -r REPLY </dev/tty || REPLY=
    else
        say "$1$2"   # no terminal: show the question with its default answer
    fi
    [ -n "$REPLY" ] || REPLY="$2"
}

yesno() {  # yesno PROMPT  (default yes)
    ask "$1 [Y/n] " y
    case "$REPLY" in [Nn]*) return 1 ;; *) return 0 ;; esac
}

# local copy of the repo, when run as `sh install-macos.sh` (empty under curl | sh)
SRC_DIR=
case "$0" in
    *install-macos.sh)
        d=$(cd "$(dirname "$0")" && pwd)
        [ -f "$d/src/main.py" ] && SRC_DIR="$d"
        ;;
esac

# ---------------------------------------------------------------- checks
say ""
say "tomino installer"
[ "$(uname -s)" = Darwin ] || die "this installer is for macOS; see the README for Linux"

python3 -c 'import sys' >/dev/null 2>&1 \
    || die "python3 not found: install it from https://www.python.org/downloads/macos/"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' \
    || die "python3 $(python3 -c 'import platform; print(platform.python_version())') is too old, 3.9 or newer is needed"
ok "python3 $(python3 -c 'import platform; print(platform.python_version())')"

git --version >/dev/null 2>&1 || die "git not found: run  xcode-select --install"
ok "git"

for tool in latexmk synctex; do
    if command -v "$tool" >/dev/null 2>&1; then
        ok "$tool"
    else
        warn "$tool not found: tomino starts, but compilation/sync need it (TeX Live / MacTeX)"
    fi
done

# ---------------------------------------------------------------- helpers
setup_python() {  # setup_python CODE_DIR  (creates/updates CODE_DIR/pyenv)
    log="$(mktemp -t tomino-install)"
    say "   → setting up the Python environment (this can take a minute)…"
    # pip is run as `python -m pip`: the venv is built in a temporary folder and
    # then moved, which breaks the absolute paths inside the pyenv/bin/pip script
    if ! ( cd "$1" && { [ -x pyenv/bin/python ] || python3 -m venv pyenv; } \
            && ./pyenv/bin/python -m pip install --disable-pip-version-check -r requirements.txt ) >"$log" 2>&1; then
        tail -n 20 "$log" >&2
        die "Python environment setup failed (full log: $log)"
    fi
    rm -f "$log"
}

write_bundle_files() {  # write_bundle_files BUNDLE  (everything except the code)
    b="$1"
    code="$b/Contents/Resources/tomino"
    ver=$(tr -d ' \n' <"$code/VERSION")
    ver=${ver#v}
    mkdir -p "$b/Contents/MacOS"
    cp "$code/icons/icon.icns" "$b/Contents/Resources/icon.icns"

    cat >"$b/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>                 <string>tomino</string>
    <key>CFBundleDisplayName</key>          <string>tomino</string>
    <key>CFBundleIdentifier</key>           <string>io.github.mbruno46.tomino</string>
    <key>CFBundleExecutable</key>           <string>tomino</string>
    <key>CFBundleIconFile</key>             <string>icon</string>
    <key>CFBundlePackageType</key>          <string>APPL</string>
    <key>CFBundleShortVersionString</key>   <string>$ver</string>
    <key>CFBundleVersion</key>              <string>$ver</string>
    <key>LSApplicationCategoryType</key>    <string>public.app-category.productivity</string>
    <key>NSHighResolutionCapable</key>      <true/>
    <key>LSRequiresNativeExecution</key>    <true/>
</dict>
</plist>
EOF

    cat >"$b/Contents/MacOS/tomino" <<EOF
#!/bin/sh
$MARKER
# runs the code shipped inside this app; output goes to ~/Library/Logs/tomino.log
HERE="\$(cd "\$(dirname "\$0")" && pwd)"
DIR="\$HERE/../Resources/tomino"
PY="\$DIR/pyenv/bin/python"
if [ -x "\$HERE/python" ]; then
    # interpreter copied inside the bundle: macOS shows tomino (name, icon) instead of Python
    PY="\$HERE/python"
    PYTHONPATH="\$(echo "\$DIR"/pyenv/lib/python3.*/site-packages)"
    export PYTHONPATH
fi
mkdir -p "\$HOME/Library/Logs"
exec "\$PY" "\$DIR/src/main.py" "\$@" >>"\$HOME/Library/Logs/tomino.log" 2>&1
EOF
    chmod +x "$b/Contents/MacOS/tomino"
    bundle_python "$b"
}

bundle_python() {  # bundle_python BUNDLE
    # A process is shown by macOS (Dock, menu bar) as the app whose Contents/MacOS
    # holds its executable. Python.org and Homebrew interpreters are framework
    # builds whose executable is a small binary linked to the framework: a copy of
    # it inside tomino.app makes tomino appear as itself. The copy is re-signed
    # (ad hoc, locally) since its original signature is tied to Python.app.
    # Other builds (conda, pyenv, ...) fall back to pyenv/bin/python.
    dst="$1/Contents/MacOS/python"
    rm -f "$dst"   # new file, never overwrite a possibly running binary
    src="$("$1/Contents/Resources/tomino/pyenv/bin/python" -c 'import sys; print(sys.base_prefix)')/Resources/Python.app/Contents/MacOS/Python"
    [ -f "$src" ] || return 0
    if cp "$src" "$dst" && codesign --force --sign - "$dst" >/dev/null 2>&1 \
            && "$dst" -c 'import sys' >/dev/null 2>&1; then
        return 0
    fi
    rm -f "$dst"
    warn "could not set up the tomino Dock icon; tomino will show as Python"
}

choose_branch() {  # choose_branch DEFAULT  -> BRANCH
    say "   Which branch should tomino follow?"
    say "     release  - stable (recommended)"
    say "     develop  - latest changes, may be unstable"
    while :; do
        ask "   Branch [$1]: " "$1"
        case "$REPLY" in
            release|develop) BRANCH="$REPLY"; return ;;
            *) say "   please answer release or develop" ;;
        esac
    done
}

move_to_trash() {  # recoverable alternative to rm -rf
    mkdir -p "$HOME/.Trash"
    mv "$1" "$HOME/.Trash/$(basename "$1").$(date +%Y%m%d-%H%M%S)"
}

# ---------------------------------------------------------------- 1) app
CODE=
say ""
if yesno "1) Install tomino.app in $APPS_DIR?"; then
    ACTION=install
    if [ -d "$APP/Contents/Resources/tomino/.git" ]; then
        cur=$(git -C "$APP/Contents/Resources/tomino" rev-parse --abbrev-ref HEAD)
        say "   tomino.app is already installed (following $cur)."
        while :; do
            ask "   [u]pdate, [r]einstall or [s]kip? [u] " u
            case "$REPLY" in
                u*|U*) ACTION=update; break ;;
                r*|R*) ACTION=reinstall; break ;;
                s*|S*) ACTION=skip; break ;;
            esac
        done
    elif [ -e "$APP" ]; then
        say "   $APP exists but was not created by this installer (e.g. an old release)."
        if yesno "   Move it to the Trash and continue?"; then
            ACTION=reinstall
        else
            ACTION=skip
        fi
    fi

    case "$ACTION" in
    install|reinstall)
        choose_branch release
        mkdir -p "$APPS_DIR"
        TMP=$(mktemp -d "$APPS_DIR/.tomino-install.XXXXXX")
        trap 'rm -rf "$TMP"' EXIT
        NEW="$TMP/tomino.app"
        mkdir -p "$NEW/Contents/Resources"
        say "   → cloning $REPO_URL ($BRANCH)…"
        git clone --quiet --branch "$BRANCH" "$REPO_URL" "$NEW/Contents/Resources/tomino" \
            || die "git clone failed"
        setup_python "$NEW/Contents/Resources/tomino"
        write_bundle_files "$NEW"
        # the bundle is complete: only now replace the old one
        [ -e "$APP" ] && move_to_trash "$APP"
        mv "$NEW" "$APP"
        touch "$APP"   # let Finder/Launchpad pick up the new bundle
        ok "tomino.app installed in $APPS_DIR (following $BRANCH)"
        ;;
    update)
        code="$APP/Contents/Resources/tomino"
        choose_branch "$cur"
        say "   → updating ($BRANCH)…"
        git -C "$code" fetch --quiet origin || die "git fetch failed"
        if [ "$BRANCH" != "$cur" ]; then
            git -C "$code" checkout --quiet "$BRANCH" || die "could not switch to $BRANCH"
        fi
        git -C "$code" pull --quiet --ff-only \
            || die "update failed: $code has local changes or diverged from origin/$BRANCH"
        setup_python "$code"
        write_bundle_files "$APP"
        ok "tomino.app updated (following $BRANCH)"
        ;;
    esac
    [ -d "$APP/Contents/Resources/tomino/.git" ] && CODE="$APP/Contents/Resources/tomino"
fi

# ---------------------------------------------------------------- 2) command
say ""
if yesno "2) Install the 'tomino' terminal command?"; then
    if [ -z "$CODE" ] && [ -d "$APP/Contents/Resources/tomino/.git" ]; then
        CODE="$APP/Contents/Resources/tomino"   # app was already there, not touched now
    fi
    if [ -z "$CODE" ] && [ -n "$SRC_DIR" ]; then
        CODE="$SRC_DIR"
        warn "the command will run tomino from $SRC_DIR: do not move or delete this folder"
        [ -x "$CODE/pyenv/bin/python" ] || setup_python "$CODE"
    fi

    if [ -z "$CODE" ]; then
        warn "skipped: the command needs either tomino.app (question 1)"
        warn "or a downloaded copy of the repo (run  sh install-macos.sh  from inside it)"
    else
        ask "   Destination folder [$DEFAULT_BIN]: " "$DEFAULT_BIN"
        case "$REPLY" in "~"*) REPLY="$HOME${REPLY#\~}" ;; esac
        BIN="${REPLY%/}"
        CMD="$BIN/tomino"
        mkdir -p "$BIN" || die "cannot create $BIN"
        if [ -e "$CMD" ] && ! grep -qF "$MARKER" "$CMD" 2>/dev/null; then
            die "$CMD exists and was not created by this installer: not overwriting it"
        fi
        if [ "$CODE" = "$APP/Contents/Resources/tomino" ]; then
            # start the app itself, so the Dock shows tomino; the folder must be absolute
            cat >"$CMD" <<EOF
#!/bin/sh
$MARKER
# starts $APP (output in ~/Library/Logs/tomino.log)
if [ \$# -gt 0 ] && [ -d "\$1" ]; then f="\$(cd "\$1" && pwd)"; shift; set -- "\$f" "\$@"; fi
exec open -n -a "$APP" --args "\$@"
EOF
        else
            cat >"$CMD" <<EOF
#!/bin/sh
$MARKER
exec "$CODE/pyenv/bin/python" "$CODE/src/main.py" "\$@"
EOF
        fi
        chmod +x "$CMD" || die "cannot write $CMD"
        ok "installed $CMD"
        case ":$PATH:" in
            *":$BIN:"*) ;;
            *) warn "$BIN is not in your PATH; add this line to ~/.zshrc:"
               say "       export PATH=\"$BIN:\$PATH\"" ;;
        esac
    fi
fi

say ""
say "Done. Launch tomino from Spotlight/Launchpad/Dock, or type  tomino  (optionally followed by a folder)."
say ""
