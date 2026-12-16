from PyQt6.QtWidgets import QCompleter
from PyQt6.QtCore import Qt, QRegularExpression
from PyQt6.QtGui import QTextCursor, QFontMetrics

import json, os, re

# autocomplete packages (see latexdb): built-in ones are committed in src/packages,
# user ones are imported with `latexdb -i` and take precedence over a built-in one
BUILTIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'packages')
USER_DIR = os.path.join(os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share'),
                        'tomino', 'packages')
# what every document can be assumed to have
DEFAULT_PACKAGES = ['tex', 'amsmath', 'amsfonts']

def enabled_packages():
    # until the settings pane exists: the defaults plus every user package
    user = sorted(f[:-5] for f in os.listdir(USER_DIR) if f.endswith('.json')) if os.path.isdir(USER_DIR) else []
    return DEFAULT_PACKAGES + [p for p in user if p not in DEFAULT_PACKAGES]

KEYS = ['math', 'text', 'environments']

def load_packages(names):
    """returns {'math': [...], 'text': [...], 'environments': [...]}, merged over the
    packages and sorted case-insensitively"""
    keywords = {k: set() for k in KEYS}
    for name in names:
        for folder in (USER_DIR, BUILTIN_DIR):
            path = os.path.join(folder, f'{name}.json')
            if os.path.isfile(path):
                break
        else:
            print(f'autocomplete: package {name} not found')
            continue
        try:
            with open(path) as f:
                d = json.load(f)
        except (OSError, ValueError) as e:
            print(f'autocomplete: cannot read {path}: {e}')
            continue
        for k in KEYS:
            keywords[k].update(d.get(k, []))
    return {k: sorted(v, key=str.lower) for k, v in keywords.items()}


class Base(QCompleter):
    # dynamic completers hold project-specific keywords and are cleared by AutoCompleter.reset()
    dynamic = False

    def __init__(self, keywords):
        self.keywords = keywords
        super().__init__(self.keywords)

        self.setModelSorting(QCompleter.ModelSorting.CaseSensitivelySortedModel)
        self.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setWrapAround(False)
        self.activated.connect(self.onActivated)

    def setEditor(self, editor):
        self.setWidget(editor)
        self.popup().setFont(editor.font())
        self.popup().setPalette(editor.palette())

    def isVisible(self):
        return self.popup().isVisible()

    def close(self):
        self.popup().hide()

    def delete_right_matching_char(self, char):
        tc = self.widget().textCursor()
        if (not tc.atEnd()) or (not tc.atBlockEnd()):
            tc.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
            if tc.selectedText()[0]==char:
                tc.deletePreviousChar()

    def delete_left_nchars(self, n):
        tc = self.widget().textCursor()
        tc.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, n=n)
        tc.deletePreviousChar()

    def insert_completion(self, new_text, shift_backward):
        editor = self.widget()
        tc = editor.textCursor()
        tc.insertText(new_text)
        tc.movePosition(QTextCursor.MoveOperation.Left, n=shift_backward)
        editor.setTextCursor(tc)

    def onActivated(self, choice):
        self.delete_right_matching_char('}')
        word = self.completionPrefix()
        new_text = choice[len(word):] + "}"
        self.insert_completion(new_text, 0)

    def update_keyword(self, value, remove):
        m = self.model()
        if remove:
            print(m.stringList())
            idx = m.stringList().index(value)
            m.removeRow(idx)
            print(value, idx, m.stringList())
        else:
            if m.insertRow(m.rowCount()):
                idx = m.index(m.rowCount() - 1, 0)
                m.setData(idx, value)

    def clean(self):
        m = self.model()
        m.removeRows(0, m.rowCount())

    def indentation(self):
        tc = self.widget().textCursor()
        capture = False
        n = 0
        while not (tc.atStart() or tc.atBlockStart()):
            tc.movePosition(QTextCursor.MoveOperation.PreviousCharacter, QTextCursor.MoveMode.KeepAnchor)
            if capture is True:
                if (tc.selectedText()[0]==' '):
                    n += 1
                else:
                    capture = False        
            if tc.selectedText()[0]=='\\':
                capture = True
        return n if (tc.selectedText()[0]==' ') else 0 

    def __call__(self):
        pass

class AutoCompleterBasic(Base):
    def onActivated(self, choice):
        word = self.completionPrefix()
        # cursor inside the first empty pair: \section{|}, \usepackage[|]{}, \SI{|}{}
        m = re.search(r'\{\}|\[\]|\(\)', choice)
        shift_backward = len(choice) - m.start() - 1 if m else 0
        new_text = choice[len(word):]
        self.insert_completion(new_text, shift_backward)

class AutoCompleterEnvironments(Base):
    def onActivated(self, choice):
        self.delete_right_matching_char('}')
        word = self.completionPrefix()
        indent = self.indentation()
        new_text = choice[len(word):] + "}" + "\n" + (" " * indent) + f"\n{' ' * indent}\\end{{{choice}}}"
        self.insert_completion(new_text, 7 + indent + len(choice))

class AutoCompleterGeneric(Base):
    dynamic = True

class AutoCompleterMultiple(Base):
    dynamic = True

    def __init__(self):
        self.kwrds = {}
        self.changed = True
        super().__init__([])

    def __call__(self):
        if self.changed:
            all_keywords = []
            for key in self.kwrds:
                all_keywords += self.kwrds[key]
            self.model().setStringList(all_keywords)
            self.changed = False

    def append(self, tag, words):
        if not tag in self.kwrds:
            self.kwrds[tag] = []
        self.kwrds[tag].append(words)
        self.changed = True

    def extend(self, tag, words):
        if not tag in self.kwrds:
            self.kwrds[tag] = []
        self.kwrds[tag].extend(words)
        self.changed = True

    def remove(self, tag, word):
        if not tag in self.kwrds:
            return
        self.kwrds[tag].remove(word)
        self.changed = True

    def delete(self, tag):
        if tag in self.kwrds:
            del self.kwrds[tag]
        self.changed = True

    def clean(self):
        self.kwrds = {}
        self.changed = True
        self()

class AutoCompleterRef(AutoCompleterMultiple):
    pass

class AutoCompleterCite(AutoCompleterMultiple):
    def __init__(self):
        super().__init__()
        self.setFilterMode(Qt.MatchFlag.MatchContains)

    def onActivated(self, choice):
        self.delete_right_matching_char('}')
        word = self.completionPrefix()
        self.delete_left_nchars(len(word))
        new_text = choice.split(' [')[0] + "}"
        self.insert_completion(new_text, 0)

# characters after '\' before the basic completer pops up (\be yes, \b no);
# the \begin{, \ref{, ... completers pop up right after the brace
MIN_PREFIX = 2

input = AutoCompleterGeneric([])
bibliography = AutoCompleterGeneric([])
includegraphics = AutoCompleterGeneric([])
ref = AutoCompleterRef()
cite = AutoCompleterCite()

class AutoCompleter:
    def __init__(self):
        # package keyword lists are sorted so that QCompleter can use binary search
        self.basic_completer = AutoCompleterBasic([])
        self.basic_completer.setModelSorting(QCompleter.ModelSorting.CaseInsensitivelySortedModel)
        environments = AutoCompleterEnvironments([])
        environments.setModelSorting(QCompleter.ModelSorting.CaseInsensitivelySortedModel)
        self.completers = {
            'begin': environments,
            'input': input,
            'bibliography': bibliography,
            'includegraphics': includegraphics,
            # commands taking a label / a bibliography key (several triggers can share a completer)
            'ref': ref,
            'eqref': ref,
            'pageref': ref,
            'cite': cite,
        }
        self.trigger_patterns = {
            trigger: QRegularExpression(r'\\%s(\[.*?\])?\{' % trigger)
            for trigger in self.completers
        }
        # in case basic_completer has inserted text, e.g. \begin{}
        # then a new completer should be fired
        self.basic_completer.activated.connect(self.check_and_launch)
        self.load_packages()

    def load_packages(self, names=None):
        """(re)loads the package keyword lists, e.g. after the settings change"""
        self.keywords = load_packages(names or enabled_packages())
        # math and text commands are kept apart, but offered together until the
        # editor knows whether the cursor is in math mode
        commands = sorted(set(self.keywords['math'] + self.keywords['text']), key=str.lower)
        self.basic_completer.model().setStringList(commands)
        self.completers['begin'].model().setStringList(self.keywords['environments'])

    def isVisible(self):
        if self.basic_completer.isVisible():
            return True
        for c in self.completers.values():
            if c.isVisible():
                return True
    
    def closeAll(self):
        self.basic_completer.close()
        for c in self.completers.values():
            c.close()

    @property
    def trigger_word(self):
        tc = self.editor.textCursor()
        if tc.hasSelection():
            return tc.selectedText()
        
        while True:
            if tc.atStart() or tc.atBlockStart():
                break
            else:
                tc.movePosition(QTextCursor.MoveOperation.PreviousCharacter, QTextCursor.MoveMode.KeepAnchor)
                if tc.selectedText()[0] == "\\":
                    tc.movePosition(QTextCursor.MoveOperation.PreviousCharacter, QTextCursor.MoveMode.KeepAnchor)
                    if tc.selectedText()[0] != "\\":
                        tc.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)
                    break
        return tc.selectedText()
    
    def check_and_launch(self):
        self.closeAll()
        _completer: QCompleter = None

        word = self.trigger_word
        if not word:
            return

        if word[0]=='\\':
            for trigger, pattern in self.trigger_patterns.items():
                m = pattern.globalMatch(word)
                if m.hasNext():
                    n = len(m.next().captured(0))
                    _completer = self.completers[trigger]
                    word = word[n:]
                    break

            _completer = self.basic_completer if _completer is None else _completer
            # short commands like \mu are faster to type than to pick from the popup
            if _completer is self.basic_completer and len(word) - 1 < MIN_PREFIX:
                return
        else:
            return

        _completer() # performs internal updates if needed
        _completer.setCompletionPrefix(word)
        if _completer.currentCompletion()==word:
            return

        popup = _completer.popup()

        cr = self.editor.cursorRect()
        popup.setCurrentIndex(_completer.completionModel().index(0, 0))
        delta = self.min_left - QFontMetrics(popup.font()).horizontalAdvance(word)
        cr.setWidth(
            popup.sizeHintForColumn(0)
            + popup.verticalScrollBar().sizeHint().width()
            + delta
        )
        cr.setX(cr.x() + delta)
        #cr.y() - int(QFontMetrics(popup.font()).capHeight()))
        _completer.complete(cr)


    def setEditor(self, editor):
        self.basic_completer.setEditor(editor)
        for key in self.completers:
            self.completers[key].setEditor(editor)
        self.editor = editor
        self.min_left = self.editor.number_bar.width()


    def reset(self):
        for c in self.completers.values():
            if c.dynamic:
                c.clean()

       
