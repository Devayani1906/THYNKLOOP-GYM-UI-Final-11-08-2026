from PyQt5.QtWidgets import (
    QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QFrame,
    QSizePolicy
)
from PyQt5.QtCore import QTimer, Qt, QEvent
from PyQt5.QtGui import QFont


class KeyButton(QPushButton):
    def __init__(self, key, symbols=None, parent_keyboard=None):
        super().__init__(key)
        self.key = key
        self.symbols = symbols or []
        self.parent_keyboard = parent_keyboard

        self.long_press_timer = QTimer(self)
        self.long_press_timer.setSingleShot(True)
        self.long_press_timer.timeout.connect(self.show_symbols)

    def mousePressEvent(self, event):
        self.long_press_timer.start(550)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.long_press_timer.isActive():
            self.long_press_timer.stop()
        super().mouseReleaseEvent(event)

    def show_symbols(self):
        if self.parent_keyboard and self.symbols:
            self.parent_keyboard.show_symbol_popup(self, self.symbols)


class VirtualKeyboard(QWidget):
    KB_HEIGHT = 330

    def __init__(self, parent=None):
        super().__init__(parent)

        self.target_input = None
        self.shift_on = False
        self.symbol_on = False
        self.symbol_popup = None

        self.setFixedHeight(self.KB_HEIGHT)
        self.setStyleSheet("background: transparent;")

        self.normal_rows = [
            ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
            ["a", "s", "d", "f", "g", "h", "j", "k", "l"],
            ["z", "x", "c", "v", "b", "n", "m"],
        ]

        self.symbol_rows = [
            ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            ["@", "#", "$", "_", "&", "-", "+", "(", ")", "/"],
            ["!", "?", "'", '"', ":", ";", "\\", ".", ",", "~"],
        ]

        self.long_press_symbols = {
            "q": ["1", "!"], "w": ["2", "@"], "e": ["3", "€"],
            "r": ["4", "®"], "t": ["5", "+"], "y": ["6", "&"],
            "u": ["7", "_"], "i": ["8", "-"], "o": ["9", "°"],
            "p": ["0", "%"], "a": ["@", "á"], "s": ["#", "$"],
            "d": ["*", "&"], "f": ["(", ")"], "g": ["-", "_"],
            "h": ["/", "\\"], "j": [":", ";"], "k": ["'", '"'],
            "l": [".", ","], "z": ["<", ">"], "x": ["[", "]"],
            "c": ["{", "}"], "v": ["~", "`"], "b": ["|", "•"],
            "n": ["ñ", "^"], "m": ["?", "!"],
        }

        self.setup_ui()
        self.hide()

    def setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.panel = QWidget()
        self.panel.setStyleSheet("""
            QWidget {
                background-color: rgba(5, 18, 26, 220);
                border-top: 2px solid #00A8E8;
            }
        """)

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(10, 8, 10, 8)
        panel_layout.setSpacing(6)

        self.rows_container = QVBoxLayout()
        self.rows_container.setSpacing(6)
        panel_layout.addLayout(self.rows_container)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(6)

        self.shift_btn = self._action_btn("⇧", self.toggle_shift, 64)
        self.symbol_btn = self._action_btn("123", self.toggle_symbols, 64)

        self.space_btn = QPushButton("space")
        self.space_btn.setFixedHeight(44)
        self.space_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.space_btn.setFont(QFont("Segoe UI", 13))
        self.space_btn.clicked.connect(lambda: self.press_key(" "))
        self.space_btn.setStyleSheet(self._key_css())

        self.back_btn = self._action_btn("⌫", self.backspace, 64)
        self.enter_btn = self._action_btn("↵", self.press_enter, 64)
        self.close_btn = self._action_btn("⌄", self.hide_keyboard, 64)

        for w in [
            self.shift_btn, self.symbol_btn, self.space_btn,
            self.back_btn, self.enter_btn, self.close_btn
        ]:
            action_bar.addWidget(w)

        panel_layout.addLayout(action_bar)
        outer.addWidget(self.panel)

        self.create_keys(self.normal_rows)

    def _key_css(self, accent=False):
        if accent:
            return """
                QPushButton {
                    background-color: rgba(0, 100, 150, 210);
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 15px;
                    font-weight: bold;
                }
                QPushButton:pressed {
                    background-color: rgba(0, 168, 232, 240);
                }
            """

        return """
            QPushButton {
                background-color: rgba(28, 56, 76, 210);
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:pressed {
                background-color: rgba(0, 168, 232, 220);
            }
        """

    def _action_btn(self, label, callback, min_w):
        btn = QPushButton(label)
        btn.setFixedHeight(44)
        btn.setMinimumWidth(min_w)
        btn.setFont(QFont("Segoe UI", 13, QFont.Bold))
        btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        btn.clicked.connect(callback)
        btn.setStyleSheet(self._key_css(accent=True))
        return btn

    def clear_rows(self):
        while self.rows_container.count():
            item = self.rows_container.takeAt(0)
            layout = item.layout()

            if layout:
                while layout.count():
                    child = layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

    def create_keys(self, rows):
        self.clear_rows()

        for row in rows:
            row_layout = QHBoxLayout()
            row_layout.setSpacing(6)
            row_layout.setAlignment(Qt.AlignHCenter)

            for key in row:
                display = key.upper() if (
                    self.shift_on and key.isalpha() and not self.symbol_on
                ) else key

                btn = KeyButton(
                    display,
                    symbols=self.long_press_symbols.get(key.lower(), []),
                    parent_keyboard=self
                )
                btn.setFixedHeight(44)
                btn.setMinimumWidth(48)
                btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                btn.setFont(QFont("Segoe UI", 17, QFont.Bold))
                btn.setStyleSheet(self._key_css())
                btn.clicked.connect(lambda checked, k=key: self.press_key(k))
                row_layout.addWidget(btn)

            self.rows_container.addLayout(row_layout)

    def set_target(self, input_box):
        self.target_input = input_box

    def show_for(self, input_box):
        self.target_input = input_box
        self.show()
        self.raise_()
        input_box.setFocus()

    def hide_keyboard(self):
        self.hide()

    def press_key(self, key):
        if not self.target_input:
            return

        char = key.upper() if (
            self.shift_on and key.isalpha() and not self.symbol_on
        ) else key

        self.target_input.insert(char)
        self.target_input.setFocus()

        if self.symbol_popup:
            self.symbol_popup.hide()
            self.symbol_popup = None

    def press_enter(self):
        if self.target_input:
            self.target_input.returnPressed.emit()

    def backspace(self):
        if not self.target_input:
            return

        pos = self.target_input.cursorPosition()
        text = self.target_input.text()

        if pos > 0:
            self.target_input.setText(text[:pos - 1] + text[pos:])
            self.target_input.setCursorPosition(pos - 1)

        self.target_input.setFocus()

    def clear_text(self):
        if self.target_input:
            self.target_input.clear()
            self.target_input.setFocus()

    def toggle_shift(self):
        self.shift_on = not self.shift_on
        self.shift_btn.setText("⇧●" if self.shift_on else "⇧")

        if not self.symbol_on:
            self.create_keys(self.normal_rows)

    def toggle_symbols(self):
        self.symbol_on = not self.symbol_on

        if self.symbol_on:
            self.symbol_btn.setText("ABC")
            self.create_keys(self.symbol_rows)
        else:
            self.symbol_btn.setText("123")
            self.create_keys(self.normal_rows)

    def show_symbol_popup(self, source_btn, symbols):
        if self.symbol_popup:
            self.symbol_popup.deleteLater()

        self.symbol_popup = QFrame(self)
        self.symbol_popup.setStyleSheet("""
            QFrame {
                background-color: rgba(5,18,26,240);
                border: 1px solid #00A8E8;
                border-radius: 8px;
            }
            QPushButton {
                background-color: rgba(28,56,76,220);
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:pressed {
                background-color: #00A8E8;
                color: black;
            }
        """)

        layout = QHBoxLayout(self.symbol_popup)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(5)

        for sym in symbols:
            btn = QPushButton(sym)
            btn.setFixedSize(50, 42)
            btn.clicked.connect(lambda checked, s=sym: self.press_key(s))
            layout.addWidget(btn)

        self.symbol_popup.adjustSize()

        src = source_btn.mapTo(self, source_btn.rect().topLeft())
        x = src.x()
        y = src.y() - self.symbol_popup.height() - 4

        if x + self.symbol_popup.width() > self.width():
            x = self.width() - self.symbol_popup.width() - 6

        if y < 0:
            y = src.y() + source_btn.height() + 4

        self.symbol_popup.move(x, y)
        self.symbol_popup.show()