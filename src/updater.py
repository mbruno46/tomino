"""'Check for updates…': tomino always runs from a git checkout (the installed
app contains a clone of the repository), so updating means `git pull`.

git and pip run in background threads; the result is read once the thread has
finished. After a successful update the window is closed and `restart_requested`
tells main.py to re-execute itself (see the end of main.py)."""

import os
import subprocess

from PyQt6.QtCore import Qt, QThread
from PyQt6.QtWidgets import QApplication, QMessageBox

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
restart_requested = False

# never wait for a password/passphrase, fail instead (e.g. ssh remotes when started from the Dock)
ENV = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_SSH_COMMAND='ssh -o BatchMode=yes')


def git(*args, timeout=60):
    p = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True,
                       timeout=timeout, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or f'git {args[0]} failed')
    return p.stdout.strip()


class Check(QThread):
    """fetch and compare with the upstream branch; result: dict, with 'error' on failure"""
    def run(self):
        r = {}
        try:
            git('fetch', '--quiet')
            r['branch'] = git('rev-parse', '--abbrev-ref', 'HEAD')
            r['behind'] = int(git('rev-list', '--count', 'HEAD..@{u}'))
            r['ahead'] = int(git('rev-list', '--count', '@{u}..HEAD'))
            r['dirty'] = bool(git('status', '--porcelain', '--untracked-files=no'))
            r['log'] = git('log', '--oneline', '--no-decorate', '-n', '30', 'HEAD..@{u}')
            r['current'] = git('show', 'HEAD:VERSION')
            r['new'] = git('show', '@{u}:VERSION')
        except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as e:
            r['error'] = str(e)
        self.result = r


class Update(QThread):
    """pull, and reinstall the Python packages only if requirements.txt changed;
    result: '' on success, otherwise the error"""
    def run(self):
        try:
            old = git('rev-parse', 'HEAD')
            git('pull', '--quiet', '--ff-only', timeout=120)
            if 'requirements.txt' in git('diff', '--name-only', old, 'HEAD').splitlines():
                py = os.path.join(ROOT, 'pyenv', 'bin', 'python')
                p = subprocess.run([py, '-m', 'pip', 'install', '--disable-pip-version-check',
                                    '-r', os.path.join(ROOT, 'requirements.txt')],
                                   capture_output=True, text=True, timeout=600,
                                   stdin=subprocess.DEVNULL)
                if p.returncode != 0:
                    raise RuntimeError('tomino was updated, but installing its new Python packages '
                                       'failed; run the installer again.\n\n' + p.stderr[-800:])
            self.result = ''
        except Exception as e:
            self.result = str(e)


class Updater:
    def __init__(self, window):
        self.window = window
        self.thread = None

    def check(self):
        if self.thread is not None and self.thread.isRunning():
            return
        if not os.path.isdir(os.path.join(ROOT, '.git')):
            return self.message('This copy of tomino is not a git checkout, so it cannot update '
                                'itself. Reinstall it with install-macos.sh, or clone the repository.')
        self.start(Check(), self.on_checked)

    def on_checked(self, r):
        if 'error' in r:
            return self.message(f"Could not check for updates:\n\n{r['error']}")
        if r['behind'] == 0:
            return self.message(f"tomino is up to date ({r['current']}, {r['branch']}).")
        n = f"{r['behind']} update{'s' if r['behind'] > 1 else ''}"
        if r['ahead'] or r['dirty']:
            return self.message(f"{n} available on {r['branch']}, but this copy has local "
                                "changes: update it with git.")
        version = r['current'] if r['new'] == r['current'] else f"{r['current']} → {r['new']}"
        box = QMessageBox(QMessageBox.Icon.Information, 'Check for updates',
                          f"{n} available on {r['branch']} ({version}).", parent=self.window)
        box.setDetailedText(r['log'])
        update = box.addButton('Update and restart', QMessageBox.ButtonRole.AcceptRole)
        box.addButton('Later', QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() == update and self.window.file_editor.confirm_unsaved():
            self.start(Update(), self.on_updated)

    def on_updated(self, error):
        global restart_requested
        if error:
            return self.message(f'Update failed:\n\n{error}')
        restart_requested = True
        self.window.close()
        QApplication.quit()

    def start(self, thread, slot):
        # busy cursor while git/pip run; the slot gets thread.result once the thread is done
        QApplication.setOverrideCursor(Qt.CursorShape.BusyCursor)

        def finished():
            QApplication.restoreOverrideCursor()
            slot(thread.result)

        thread.finished.connect(finished)
        self.thread = thread
        thread.start()

    def message(self, text):
        QMessageBox.information(self.window, 'Check for updates', text)
