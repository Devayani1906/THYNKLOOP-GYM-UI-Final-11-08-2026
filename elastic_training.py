import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QSlider, QSizePolicy, QGraphicsBlurEffect
)
from PyQt5.QtGui import QIcon, QFont, QPixmap, QPainter, QPainterPath
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime


class ElasticTraining(QWidget):
    """Elastic Training configuration page.

    This mirrors the existing Eccentric setup screen structure and styling
    as closely as possible, while only exposing the Elastic-specific setup
    fields: Start Weight and Range / Intervals.
    """

    WEIGHT_MIN = 5
    WEIGHT_MAX = 8
    INTERVAL_MIN = 1
    INTERVAL_MAX = 10

    def __init__(self, app_manager=None, user=None, mode_name="Elastic"):
        super().__init__()
        self.app_manager = app_manager
        self.user = user
        self.mode_name = mode_name
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, 'home')

        self.weight_value = self.WEIGHT_MIN
        self.interval_value = self.INTERVAL_MIN

        self.setWindowTitle(f'Thynkloop - {self.mode_name} Training')
        self.setStyleSheet("background-color: #001016;")

        self._setup_background()
        self._setup_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_clock)
        self.timer.start(1000)
        self._update_clock()

    def _setup_background(self):
        self.ellipse_top = QLabel(self)
        self.ellipse_bottom = QLabel(self)
        pairs = [(self.ellipse_top, ['Ellipse 1088.svg', 'ellipse_1088.png']),
                 (self.ellipse_bottom, ['Ellipse 1087.svg', 'ellipse_1087.png'])]
        for label, files in pairs:
            for f in files:
                px = QPixmap(os.path.join(self.assets_path, f))
                if not px.isNull():
                    label.setPixmap(px)
                    label.setScaledContents(True)
                    blur = QGraphicsBlurEffect()
                    blur.setBlurRadius(150)
                    label.setGraphicsEffect(blur)
                    label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
                    break

    def _setup_ui(self):
        main = QVBoxLayout()
        main.setContentsMargins(0, 50, 0, 0)
        main.setSpacing(0)

        top_container = QWidget()
        top_container.setStyleSheet("background: transparent;")
        top_layout = QVBoxLayout(top_container)
        top_layout.setContentsMargins(50, 0, 50, 0)
        top_layout.addLayout(self._build_top_bar())

        title = QLabel(f"{self.mode_name} Training")
        title.setFont(QFont('Segoe UI', 48, QFont.Bold))
        title.setStyleSheet("color: #00A8E8; background: transparent;")
        title.setAlignment(Qt.AlignCenter)

        cards_container = QWidget()
        cards_container.setStyleSheet("background: transparent;")
        cards_layout = QVBoxLayout(cards_container)
        cards_layout.setSpacing(18)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setAlignment(Qt.AlignCenter)

        self.weight_card = self._create_card(
            "weigth_bg.png", "Weight", "dumbbell_icon.svg",
            f"{self.weight_value} kg", self.WEIGHT_MIN, self.WEIGHT_MAX, self.weight_value,
            self._on_weight_change,
            fixed_height=155,
        )
        self.range_card = self._create_card(
            "weight_range.png", "Range / Intervals", "dumbbell_icon.svg",
            str(self.interval_value), self.INTERVAL_MIN, self.INTERVAL_MAX, self.interval_value,
            self._on_interval_change,
            fixed_height=155,
        )

        cards_layout.addWidget(self.weight_card)
        cards_layout.addWidget(self.range_card)

        self.start_btn = QPushButton("▶ Start")
        self.start_btn.setFixedSize(230, 60)
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setFont(QFont('Segoe UI', 18, QFont.Bold))
        self.start_btn.setStyleSheet("QPushButton { background-color: #00A8E8; color: #000; border: none; border-radius: 15px; } QPushButton:hover { background-color: #0096D1; }")
        self.start_btn.clicked.connect(self._start_session)

        main.addWidget(top_container)
        main.addSpacing(20)
        main.addWidget(title)
        main.addSpacing(40)
        main.addWidget(cards_container)
        main.addSpacing(30)
        main.addWidget(self.start_btn, alignment=Qt.AlignCenter)
        main.addStretch()
        main.addWidget(self._create_bottom_tabs())
        self.setLayout(main)

    def _build_top_bar(self):
        layout = QHBoxLayout()
        self.btn_back = self._icon_btn('arrow button.svg', QSize(40, 40))
        self.btn_back.clicked.connect(self._on_back)

        self.time_label = QLabel()
        self.time_label.setFont(QFont('Segoe UI', 12))
        self.time_label.setStyleSheet("color: #FFFFFF; background: transparent;")

        layout.addWidget(self.btn_back)
        layout.addSpacing(20)
        layout.addWidget(self.time_label)
        layout.addStretch()

        for icon_name, callback in [('Home icon.svg', self._on_home), ('sound icon.svg', None), ('profile default icon.svg', None)]:
            btn = self._icon_btn(icon_name, QSize(40, 40))
            if callback:
                btn.clicked.connect(callback)
            layout.addWidget(btn)
        return layout

    def _icon_btn(self, image_name, size):
        btn = QPushButton()
        icon_path = os.path.join(self.assets_path, image_name)
        if os.path.exists(icon_path):
            btn.setIcon(QIcon(icon_path))
            btn.setIconSize(size)
        btn.setFixedSize(size)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet("background-color: transparent; border: none;")
        return btn

    def _create_card(self, bg_image, title, icon_name, default_val, min_val, max_val, current_val, callback, fixed_height=200):
        card = QWidget()
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card.setMinimumHeight(fixed_height)
        card.setMaximumHeight(fixed_height)
        card.setStyleSheet("background: transparent; border-radius: 15px;")

        card.bg_image = bg_image
        card.bg_label = QLabel(card)
        card.bg_label.setGeometry(0, 0, card.width(), fixed_height)
        card.bg_label.lower()

        bg_path = os.path.join(self.assets_path, bg_image)
        if os.path.exists(bg_path):
            pixmap = QPixmap(bg_path)
            if not pixmap.isNull():
                self._apply_card_background(card, pixmap)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(28, 18, 28, 20)
        layout.setSpacing(18)

        header = QHBoxLayout()
        icon_btn = self._icon_btn(icon_name, QSize(28, 28))
        icon_btn.setFixedSize(28, 28)

        title_label = QLabel(title)
        title_label.setFont(QFont('Segoe UI', 20, QFont.DemiBold))
        title_label.setStyleSheet("color: #FFFFFF; background: transparent;letter-spacing:1px;")

        display = QLabel(default_val)
        display.setFont(QFont('Segoe UI', 20, QFont.DemiBold))
        display.setStyleSheet("color: #FFFFFF; background: transparent;")
        display.setAlignment(Qt.AlignRight)

        if title == "Weight":
            self.weight_display = display
        elif title == "Range / Intervals":
            self.interval_display = display

        header.addWidget(icon_btn)
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(display)
        layout.addLayout(header)

        slider_layout = QHBoxLayout()
        btn_minus = self._ctrl_btn("-")

        min_label = QLabel(str(min_val))
        min_label.setFont(QFont('Segoe UI', 10, QFont.Bold))
        min_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        min_label.setAlignment(Qt.AlignCenter)
        min_label.setFixedWidth(30)

        slider = QSlider(Qt.Horizontal)
        slider.setRange(min_val, max_val)
        slider.setValue(current_val)
        slider.setSingleStep(1)
        slider.setPageStep(5)
        slider.setFixedHeight(50)
        slider.setStyleSheet("""
        QSlider::groove:horizontal { background: transparent; height: 4px; }
        QSlider::handle:horizontal { background: #FFFFFF; width: 36px; height: 36px; margin: -16px 0; border-radius: 18px; border: none; }
        QSlider::handle:horizontal:hover { background: #E0E0E0; }
        QSlider::sub-page:horizontal { background: #FFFFFF; height: 4px; border-radius: 2px; }
        """)

        max_label = QLabel(str(max_val))
        max_label.setFont(QFont('Segoe UI', 10, QFont.Bold))
        max_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        max_label.setAlignment(Qt.AlignCenter)
        max_label.setFixedWidth(30)

        btn_plus = self._ctrl_btn("+")

        slider_layout.addWidget(btn_minus)
        slider_layout.addWidget(min_label)
        slider_layout.addWidget(slider, 1)
        slider_layout.addWidget(max_label)
        slider_layout.addWidget(btn_plus)
        layout.addLayout(slider_layout)

        slider.valueChanged.connect(callback)
        callback(current_val)
        btn_minus.clicked.connect(lambda: self._adjust_slider(slider, -1))
        btn_plus.clicked.connect(lambda: self._adjust_slider(slider, 1))

        return card


    def _apply_card_background(self, card, pixmap):
        content_w = max(1, card.width())
        content_h = max(1, card.height())
        rounded = QPixmap(content_w, content_h)
        rounded.fill(Qt.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, content_w, content_h, 15, 15)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap.scaled(content_w, content_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
        painter.end()
        card.bg_label.setPixmap(rounded)
        card.bg_label.setGeometry(0, 0, content_w, content_h)

    def _create_bottom_tabs(self):
        tabs = QWidget()
        tabs.setFixedHeight(50)
        tabs.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(tabs)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        for mode in ["Standard", "Eccentric", "Elastic", "Iso Kinetic"]:
            btn = QPushButton(mode)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            btn.setMinimumHeight(50)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFont(QFont('Segoe UI', 12, QFont.Bold if mode == self.mode_name else QFont.Normal))
            if mode == self.mode_name:
                btn.setStyleSheet("QPushButton { background: qlineargradient(x1:0, y1:1, x2:0, y2:0, stop:0 rgba(0, 168, 232, 0.5), stop:0.6 rgba(0, 168, 232, 0.15), stop:1 rgba(0, 168, 232, 0)); color: #00D4FF; border: none; }")
            else:
                btn.setStyleSheet("QPushButton { background: transparent; color: rgba(255, 255, 255, 0.35); border: none; } QPushButton:hover { background: rgba(255, 255, 255, 0.03); color: rgba(255, 255, 255, 0.5); }")
            btn.clicked.connect(lambda checked, m=mode: self._on_tab_clicked(m))
            layout.addWidget(btn)
        return tabs

    def _ctrl_btn(self, text):
        button = QPushButton()
        button.setFixedSize(30, 30)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet(
            "QPushButton { background-color: transparent; border: none; border-radius: 15px; padding: 0px; }"
            "QPushButton:hover { background-color: rgba(255, 255, 255, 0.10); }"
            "QPushButton:pressed { background-color: rgba(255, 255, 255, 0.20); }"
        )
        icon = QIcon(os.path.join(self.assets_path, 'plus_icon.svg' if text == "+" else 'minus_icon.svg'))
        if not icon.isNull():
            button.setIcon(icon)
            button.setIconSize(QSize(18, 18))
        else:
            button.setText(text)
            button.setFont(QFont('Segoe UI', 14, QFont.Bold))
        return button

    def _adjust_slider(self, slider, delta):
        new_val = slider.value() + delta
        if slider.minimum() <= new_val <= slider.maximum():
            slider.setValue(new_val)

    def _on_weight_change(self, value):
        self.weight_value = value
        try:
            self.weight_display.setText(f"{value} kg")
        except Exception:
            pass

    def _on_interval_change(self, value):
        self.interval_value = value
        try:
            self.interval_display.setText(str(value))
        except Exception:
            pass

    def _update_clock(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("h:mm ap, d MMM yyyy"))

    def _start_session(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        if self.app_manager:
            self.app_manager.show_page(
                'training_session',
                mode_name='Elastic',
                weight=self.weight_value,
                time_duration=5,
                reps=10,
                num_sets=max(1, self.interval_value),
                end_weight=self.weight_value * self.interval_value,
                interval_size_mm=float(self.interval_value * 500.0),
            )
        else:
            from elastic_session import ElasticTrainingSession
            self.session_window = ElasticTrainingSession(
                user=self.user,
                mode_name=self.mode_name,
                start_weight=self.weight_value,
                end_weight=self.weight_value * self.interval_value,
                interval_size_mm=float(self.interval_value * 500.0),
                total_stages=max(1, self.interval_value),
                time_duration=5,
                reps=10,
            )
            self.session_window.show()
            self.close()

    def _on_tab_clicked(self, mode):
        if mode == self.mode_name:
            return
        if self.app_manager:
            if mode == "Eccentric":
                self.app_manager.go_eccentric()
            elif mode == "Elastic":
                self.app_manager.go_elastic()
            else:
                self.app_manager.go_selection(mode)
        else:
            if mode == "Eccentric":
                from eccentric_training import EccentricTraining
                self.eccentric_window = EccentricTraining(user=self.user, mode_name=mode)
                self.eccentric_window.show(); self.close()
            elif mode == "Elastic":
                from elastic_training import ElasticTraining
                self.elastic_window = ElasticTraining(user=self.user, mode_name=mode)
                self.elastic_window.show(); self.close()
            else:
                from selection_mode import SelectionMode
                self.selection_window = SelectionMode(mode_name=mode, user=self.user)
                self.selection_window.show(); self.close()

    def _on_back(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        if self.app_manager:
            try:
                self.app_manager.go_training()
                return
            except Exception:
                pass
        from training_mode import TrainingMode
        self.training_window = TrainingMode(user=self.user)
        self.training_window.show(); self.close()

    def _on_home(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        if self.app_manager:
            try:
                self.app_manager.go_home(); return
            except Exception:
                pass
        from main import HomeScreen
        self.home_window = HomeScreen(user=self.user)
        self.home_window.show(); self.close()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        eh, ew = int(h * 0.7), int(w * 1.5)
        self.ellipse_top.resize(ew, eh)
        self.ellipse_top.move(-int(w * 0.25), -int(eh * 0.4))
        self.ellipse_bottom.resize(ew, eh)
        self.ellipse_bottom.move(-int(w * 0.25), h - int(eh * 0.6))
        self.ellipse_bottom.lower(); self.ellipse_top.lower()

        if hasattr(self, 'weight_card'):
            card_width = max(540, int(self.width() * 0.67))
            self.weight_card.setFixedWidth(card_width)
            self.range_card.setFixedWidth(card_width)
            self.weight_card.setMaximumHeight(155)
            self.range_card.setMaximumHeight(155)
            self.weight_card.setMinimumHeight(155)
            self.range_card.setMinimumHeight(155)
            for card in [self.weight_card, self.range_card]:
                bg_path = os.path.join(self.assets_path, getattr(card, 'bg_image', ''))
                if os.path.exists(bg_path):
                    pixmap = QPixmap(bg_path)
                    if not pixmap.isNull():
                        self._apply_card_background(card, pixmap)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = ElasticTraining()
    w.show()
    sys.exit(app.exec_())
