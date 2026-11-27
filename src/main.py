import sys
import os
import shutil
import subprocess

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMainWindow, QHBoxLayout, QVBoxLayout, QWidget, QFileDialog, QSplitter
from PyQt6.QtGui import QAction, QIcon

import settings
import style
from editor import FileEditor, completer
from finder import Finder
from viewer import Viewer
from browser import Browser
from latex import Compiler
from synctex import Synctex
import updater

menus = {
    "&File": [
        ("&Open folder...", 'Ctrl+O', 'open'),
        ('separator', '', ''),
        ("&Prefs...", 'Ctrl+P', 'settings'),
        # optional 4th field: menu role (on macOS this one goes to the tomino app menu)
        ("Check for &updates…", '', 'updater.check', QAction.MenuRole.ApplicationSpecificRole),
        ('separator', '', ''),
        ('&Save', 'Ctrl+S', 'file_editor.save_file'),
        ('&Recompile TeX (weak)', 'Ctrl+R', 'weak'),
        ('&Recompile TeX (hard)', 'Ctrl+Shift+R', 'hard'),
        ('separator', '', ''),
        ("&Close", 'Ctrl+Q', 'close'),
    ],
    "&Edit": [
        ("&Undo", 'Ctrl+Z', 'file_editor.undo'),
        ("&Redo", 'Ctrl+Shift+Z', 'file_editor.redo'),
        ('separator', '', ''),
        ("&Cut", 'Ctrl+X', 'file_editor.cut'),
        ("&Copy", 'Ctrl+C', 'file_editor.copy'),
        ("&Paste", 'Ctrl+V', 'file_editor.paste'),
        ('separator', '', ''),
        ("&Find", 'Ctrl+F', 'finder.toggle'),
        ('separator', '', ''),
        ("&Toggle line comment", 'Ctrl+/', 'file_editor.comment'),
    ],
    "&View": [
        ("&Zoom In", 'Ctrl++', 'viewer.zoomin'),
        ("&Zoom Out", 'Ctrl+-', 'viewer.zoomout'),
        ("&Fit Width", 'Ctrl+W', 'viewer.fitW'),
        ("&Fit Height", 'Ctrl+Shift+W', 'viewer.fitH'),
        # ("&Invert colors", 'Ctrl+I', 'viewer.invert'),
        ('separator', '', ''),
        ("&Switch panel 1", 'Ctrl+1', 'file_editor.setCurrentIndex1'),
        ("&Switch panel 2", 'Ctrl+2', 'file_editor.setCurrentIndex2'),
        ("&Switch panel 3", 'Ctrl+3', 'file_editor.setCurrentIndex3'),
        ("&Switch panel 4", 'Ctrl+4', 'file_editor.setCurrentIndex4'),
        ('separator', '', ''),
        ("&Side Bar", 'Ctrl+B','toggle_browser_visibility'),
        ('separator', '', ''),
    ]
}

def get_nested_attr(obj, path):
    if '.' in path:
        s = path.split('.')
        return get_nested_attr(getattr(obj, s[0]), '.'.join(s[1:]))
    return getattr(obj, path)


class VPanel(QWidget):
    def __init__(self, parent = None):
        super().__init__(parent)
        self.setLayout(QVBoxLayout())
        self.layout().setContentsMargins(0,0,4,0)
        self.layout().setSpacing(0)

    def add(self, w):
        self.layout().addWidget(w)


class MainWindow(QMainWindow):
    def __init__(self, debug):
        super().__init__()
        settings.init()

        self.setWindowTitle("tomino")
        self.resize(1200, 600)
        self.setPalette(settings.app["palette"])
        f = self.font()
        f.setPointSize(16)
        self.setFont(f)

        self.main_tex_file = None
        self.latex = None
        self.settings_window = None
        self.synctex = Synctex()

        editor_panel = VPanel()
        self.file_editor = FileEditor(self)
        self.finder = Finder(self)
        editor_panel.add(self.file_editor)
        editor_panel.add(self.finder)
        
        self.viewer = Viewer(self)

        splitter = QSplitter()
        splitter.addWidget(editor_panel)
        splitter.addWidget(self.viewer)
        splitter.setStretchFactor(2, 2)
        splitter.setStyleSheet(style.splitter_style)
        
        self.browser = Browser(self)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if debug==1:
            self.browser.load(os.path.join(root, "dummy"))
        elif debug==2:
            self.browser.load(os.path.join(root, "dummy2"))

        main = QWidget()

        layout = QHBoxLayout(main)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        layout.addWidget(self.browser, 20)
        layout.addWidget(splitter, 80)

        splitter.setSizes([(self.size().width() - self.browser.size().width())//2]*2)

        self.setCentralWidget(main)

        self.updater = updater.Updater(self)
        menubar = self.menuBar()
        menubar.setNativeMenuBar(True)
        for m in menus:
            menu = menubar.addMenu(m)

            for tag, shortcut, func, *role in menus[m]:
                if tag=='separator':
                    menu.addSeparator()
                    continue

                action = QAction(tag, self)
                action.setShortcut(shortcut)
                action.triggered.connect(get_nested_attr(self, func))
                if role:
                    action.setMenuRole(role[0])
                menu.addAction(action)

    def open(self):
        f = QFileDialog.getExistingDirectory(self, "Open folder ...", None, QFileDialog.Option.ShowDirsOnly)
        if os.path.exists(f):
            completer.reset()
            self.browser.load(f)
            self.file_editor.close_all()
            self.viewer.close()

    def settings(self):
        if self.settings_window is None:
            self.settings_window = settings.SettingsWindow()
        self.settings_window.show()


    def recompile(self, weak):
        def inner(success):
            if not success:
                logfile = self.main_tex_file.replace('.tex', '.log')
                if os.path.isfile(logfile):
                    self.viewer.show_err(logfile)
            else:
                pdffile = self.main_tex_file.replace('.tex', '.pdf')
                if os.path.isfile(pdffile):
                    self.viewer.load(path = pdffile)

        if not self.main_tex_file is None:
            self.thread = Compiler(self.main_tex_file, weak)
            self.thread.success.connect(inner)
            self.thread.start()

    def weak(self):
        self.recompile(True)

    def hard(self):
        self.recompile(False)

    def sync_to_pdf(self, tex_file, line, column):
        if self.main_tex_file is None:
            return
        pdf_file = self.main_tex_file.replace('.tex', '.pdf')
        result = self.synctex.forward(tex_file, line, column, pdf_file)
        if result is not None:
            page, x, y = result
            self.viewer.goto_location(page, x, y)

    def sync_to_source(self, pdf_file, page, x, y):
        result = self.synctex.backward(pdf_file, page, x, y)
        if result is not None:
            tex_file, line = result
            self.file_editor.focus_on_line(tex_file, line - 1)

    def toggle_browser_visibility(self):
        self.browser.toggle_visibility(int(self.width() * 0.20))

    def close(self):
        self.file_editor.close_all()
        self.viewer.close()
        super().close()

def extend_path_from_login_shell():
    # Apps started from the Dock/Finder (or via `open`) get a minimal PATH
    # (/usr/bin:/bin:/usr/sbin:/sbin) that misses e.g. /Library/TeX/texbin, so
    # latexmk/synctex are not found: append the PATH of the user's login shell.
    if sys.platform != 'darwin' or (shutil.which('latexmk') and shutil.which('synctex')):
        return
    try:
        out = subprocess.run([os.environ.get('SHELL', '/bin/zsh'), '-l', '-c', 'printf "\n__PATH__%s" "$PATH"'],
                             capture_output=True, text=True, timeout=5, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return
    if '__PATH__' not in out:
        return
    paths = os.environ.get('PATH', '').split(os.pathsep)
    for p in out.rsplit('__PATH__', 1)[1].strip().split(os.pathsep):
        if p and p not in paths:
            paths.append(p)
    os.environ['PATH'] = os.pathsep.join(paths)

extend_path_from_login_shell()

app = QApplication(sys.argv)
# Dock/taskbar icon, also when tomino runs as a plain python process
_icon = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'icons', 'icon.png')
if os.path.exists(_icon):
    app.setWindowIcon(QIcon(_icon))
# app.setAttribute(Qt.AA_EnableHighDpiScaling, True) # maybe useful for QImage?
# app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

debug = 0
folder = None
if len(sys.argv)>1:
    if sys.argv[1]=='-d':
        debug = 1
    elif sys.argv[1]=='-d2':
        debug = 2
    elif os.path.isdir(sys.argv[1]):
        folder = os.path.abspath(sys.argv[1])  # e.g. `tomino .`

window = MainWindow(debug)
if folder is not None:
    window.browser.load(folder)
window.show()

pid = app.exec()
# useful to prevent strange seg fault
window.close()
if updater.restart_requested:
    # restart into the updated code, in the same process (keeps Dock identity, log, arguments)
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.exit(pid)
