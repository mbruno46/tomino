from PyQt6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QTextDocument
from PyQt6.QtCore import QRegularExpression

import settings

def format(color):
    _color = QColor(color)
    fmt = QTextCharFormat()
    fmt.setForeground(_color)
    return fmt


class Highlighter(QSyntaxHighlighter):
    def __init__(self, parent: QTextDocument) -> None:
        super().__init__(parent)
        self.formats = {}
        theme = settings.get_theme()
        for tag in ['command', 'square', 'curly', 'comment']:
            self.formats[tag] = format(theme[tag])

    def highlightBlock(self, text):
        # commands: \name, or an escaped special char (\% \& \$ \# \_ \{ \} \\)
        re = QRegularExpression(r"(\\(?:[a-zA-Z]+|[%&$#_{}\\]))(\[.*?\])?(\{.*?\})?")
        m = re.globalMatch(text)
        while m.hasNext():
            n = m.next()
            index = n.capturedStart()
            for i, e, c in zip([1,2,3], [0,1,1], ['command', 'square', 'curly']):
                length = len(n.captured(i))
                self.setFormat(index+e, length-2*e, self.formats[c])
                index += length

        # comment: a % preceded by an even number (incl. zero) of backslashes;
        # \% is an escaped percent sign, \\% is a line break followed by a comment
        re = QRegularExpression(r"(?<!\\)(?:\\\\)*(%.*)")
        n = re.match(text)
        if n.hasMatch():
            self.setFormat(n.capturedStart(1), n.capturedLength(1), self.formats["comment"])

class ErrorHighligther(QSyntaxHighlighter):
    def __init__(self, parent: QTextDocument) -> None:
        super().__init__(parent)
        theme = settings.get_theme()
        self.format = format(theme['error'])
        self.force = False

    def highlightBlock(self, text):
        if QRegularExpression("Runaway\\sargument.*|! pdfTeX error|! LaTeX error|I found no.*").globalMatch(text).hasNext():
            self.force = True
        else:
            if QRegularExpression("l\\.\\d+").globalMatch(text).hasNext():
                self.setFormat(0, len(text), self.format)
                self.force = False

        if self.force:
            self.setFormat(0, len(text), self.format)
