import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QSlider, QSizePolicy, QGraphicsBlurEffect
)
from PyQt5.QtGui import QIcon, QFont, QPixmap, QPainter, QPainterPath
from PyQt5.QtCore import QSize, Qt, QDateTime, QTimer


class EccentricTraining(QWidget):
    """Eccentric Training configuration / landing screen.

    This is the dedicated Eccentric landing/config page — reached directly
    from the Training Mode screen and from the bottom mode tabs (mirroring
    how Standard's SelectionMode screen works). It reuses the same page
    structure and bottom navigation bar as the Standard screen, but:

      - has NO Up Set / Down Set selector (not applicable to Eccentric)
      - has NO "increasing/decreasing weight" (Eccentric Range) control
      - contains NO rep-counting / hardware / full workout-progression logic

    Clicking Start does NOT run a session on this page. It navigates to
    the dedicated Eccentric workout-session page (EccentricTrainingSession,
    in eccentric_session.py) — the counterpart of how SelectionMode's
    Start button hands off to StandardTraining. The actual Eccentric
    set-execution logic (reps, hardware, timers) will be implemented
    separately later, on that session page.
    """

    # Allowed weight range (kg) for the Weight card.
    WEIGHT_MIN = 10
    WEIGHT_MAX = 25

    def __init__(self, app_manager=None, user=None, mode_name="Eccentric"):
        super().__init__()
        self.app_manager = app_manager
        self.user = user
        self.mode_name = mode_name
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, 'home')

        self.setWindowTitle(f'Thynkloop - {self.mode_name} Training')
        self.setStyleSheet("background-color: #001016;")

        # Current configuration values (kept in sync by the slider callbacks).
        self.weight_value = self.WEIGHT_MIN
        self.time_value = 5
        self.reps_per_set_value = 8
        self.num_sets_value = 3

        # Card value-display labels, keyed by title. Populated in
        # _create_card() so the slider/±button callbacks below can
        # actually update the on-screen number instead of silently
        # failing to find a `self.<x>_display` attribute that was
        # never assigned.
        self._card_displays = {}

        self._setup_background()
        self._setup_ui()

        # lightweight clock for top-right label only (no workout timers)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_clock)
        self.timer.start(1000)
        self._update_clock()

    def _setup_background(self):
        # ✅ FIX: fall back to the .png ellipse assets when the .svg
        # fails to load (e.g. no QtSvg support), same pattern already
        # used by StandardTraining / EccentricTrainingSession. Without
        # this fallback, a failed SVG load left these labels empty,
        # exposing the plain #001016 background instead of the blurred
        # gradient decoration the Standard screens show.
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
        cards_layout = QHBoxLayout(cards_container)
        cards_layout.setSpacing(20)
        cards_layout.setContentsMargins(110, 0, 110, 0)

        left_column = QVBoxLayout()
        left_column.setSpacing(20)
        left_column.addWidget(self._create_card(
            "weigth_bg.png", "Weight", "dumbbell_icon.svg",
            f"{self.WEIGHT_MIN} kg", self.WEIGHT_MIN, self.WEIGHT_MAX, self.WEIGHT_MIN,
            self._on_weight_change))
        left_column.addWidget(self._create_card("time_bg.png", "Time", "time_icon.svg", "5 mins", 1, 60, 5, self._on_time_change))

        right_column = QVBoxLayout()
        right_column.setSpacing(0)
        right_column.addWidget(self._create_combined_card())

        cards_layout.addLayout(left_column)
        cards_layout.addLayout(right_column)

        self.start_btn = QPushButton("▶ Start")
        self.start_btn.setFixedSize(230, 60)
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setFont(QFont('Segoe UI', 18, QFont.Bold))
        self.start_btn.setStyleSheet("QPushButton { background-color: #00A8E8; color: #000; border: none; border-radius: 15px; } QPushButton:hover { background-color: #0096D1; }")
        # Start navigates to the dedicated Eccentric workout-session page
        # (see _start_session) — it no longer runs a session on this page.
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

    def _create_card(self, bg_image, title, icon_name, default_val, min_val, max_val, current_val, callback):
        card = QWidget()
        card.setFixedSize(520, 150)

        bg_path = os.path.join(self.assets_path, bg_image)
        if os.path.exists(bg_path):
            bg_label = QLabel(card)
            bg_label.setGeometry(0, 0, 520, 150)
            pixmap = QPixmap(bg_path)
            if not pixmap.isNull():
                rounded = QPixmap(520, 150)
                rounded.fill(Qt.transparent)
                painter = QPainter(rounded)
                painter.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addRoundedRect(0, 0, 520, 150, 15, 15)
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, pixmap.scaled(520, 150, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
                painter.end()
                bg_label.setPixmap(rounded)
                bg_label.lower()

        layout = QVBoxLayout(card)
        layout.setContentsMargins(30, 20, 30, 30)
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

        # ✅ FIX: keep a handle to this card's value label so the slider /
        # ±button callback can actually update the number on screen.
        # Previously this label was purely local, so weight (and time)
        # never visibly changed when using the +/- controls.
        if title == "Weight":
            self.weight_display = display
        elif title == "Time":
            self.time_display = display
        self._card_displays[title] = display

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

        # wire callbacks only for UI updates (no workout logic)
        slider.valueChanged.connect(callback)
        callback(current_val)
        btn_minus.clicked.connect(lambda: self._adjust_slider(slider, -1))
        btn_plus.clicked.connect(lambda: self._adjust_slider(slider, 1))

        return card

    def _create_combined_card(self):
        # Right-hand card WITHOUT Up/Down Set tabs and WITHOUT the
        # "Eccentric Range" (increasing/decreasing weight) control.
        # Only Reps per Set and No of Sets remain, per Eccentric spec.
        container = QWidget()
        container.setFixedSize(520, 320)
        container.setStyleSheet("background: transparent;")

        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        card = QWidget()
        card.setFixedSize(520, 320)

        bg_path = os.path.join(self.assets_path, 'reps_bg.png')
        if os.path.exists(bg_path):
            bg_label = QLabel(card)
            bg_label.setGeometry(0, 0, 520, 320)
            pixmap = QPixmap(bg_path)
            if not pixmap.isNull():
                rounded = QPixmap(520, 320)
                rounded.fill(Qt.transparent)
                painter = QPainter(rounded)
                painter.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addRoundedRect(0, 0, 520, 320, 15, 15)
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, pixmap.scaled(520, 320, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
                painter.end()
                bg_label.setPixmap(rounded)
                bg_label.lower()

        layout = QVBoxLayout(card)
        layout.setContentsMargins(25, 15, 25, 15)
        layout.setSpacing(12)

        # Only these two sections remain — no Up/Down Set, no Eccentric
        # Range / increasing-weight control.
        layout.addStretch(1)
        layout.addLayout(self._create_slider_section("Reps per Set", None, "8 reps", 1, 20, 8, self._on_reps_change))
        layout.addSpacing(20)
        layout.addLayout(self._create_slider_section("No of Sets", None, "3 sets", 1, 10, 3, self._on_sets_change))
        layout.addStretch(1)

        main_layout.addWidget(card)
        return container

    def _create_slider_section(self, title, icon_name, default_val, min_val, max_val, current_val, callback):
        section = QVBoxLayout()
        section.setSpacing(3)

        header = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setFont(QFont('Segoe UI', 12, QFont.DemiBold))
        title_label.setStyleSheet("color: #FFF; background: transparent;letter-spacing:1px;")

        display = QLabel(default_val)
        display.setFont(QFont('Segoe UI', 14, QFont.DemiBold))
        display.setStyleSheet("color: #FFF; background: transparent;")
        display.setAlignment(Qt.AlignRight)

        # ✅ FIX: same handle-retention fix as the Weight/Time cards above,
        # so Reps per Set / No of Sets also reflect their slider value.
        if title == "Reps per Set":
            self.reps_per_set_display = display
        elif title == "No of Sets":
            self.num_sets_display = display

        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(display)
        section.addLayout(header)

        slider_layout = QHBoxLayout()
        slider_layout.setSpacing(5)

        btn_minus = self._ctrl_btn("-")

        min_label = QLabel(str(min_val))
        min_label.setFont(QFont('Segoe UI', 9, QFont.Bold))
        min_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        min_label.setAlignment(Qt.AlignCenter)
        min_label.setFixedWidth(20)

        slider = QSlider(Qt.Horizontal)
        slider.setRange(min_val, max_val)
        slider.setValue(current_val)
        slider.setSingleStep(1)
        slider.setFixedHeight(30)
        slider.setStyleSheet("""
        QSlider::groove:horizontal { background: transparent; height: 2px; }
        QSlider::handle:horizontal { background: #FFFFFF; width: 30px; height: 30px; margin: -14px 0; border-radius: 15px; border: none;}
        QSlider::handle:horizontal:hover { background: #E0E0E0; }
        QSlider::sub-page:horizontal { background: #FFFFFF; height: 2px; border-radius: 1px; }
        """)

        max_label = QLabel(str(max_val))
        max_label.setFont(QFont('Segoe UI', 9, QFont.Bold))
        max_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        max_label.setAlignment(Qt.AlignCenter)
        max_label.setFixedWidth(20)

        btn_plus = self._ctrl_btn("+")

        slider_layout.addWidget(btn_minus)
        slider_layout.addWidget(min_label)
        slider_layout.addWidget(slider, 1)
        slider_layout.addWidget(max_label)
        slider_layout.addWidget(btn_plus)
        section.addLayout(slider_layout)

        # wire callbacks only for UI updates
        slider.valueChanged.connect(callback)
        callback(current_val)
        btn_minus.clicked.connect(lambda: self._adjust_slider(slider, -1))
        btn_plus.clicked.connect(lambda: self._adjust_slider(slider, 1))

        return section

    def _create_bottom_tabs(self):
        """
        Bottom mode-navigation bar — same position, size, layout, styling
        and behavior as SelectionMode.create_tabs() on the Standard screen.
        Reused rather than redesigned, per spec.
        """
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

    def _on_tab_clicked(self, mode):
        print(f"[INFO] Switching to mode: {mode}")

        if mode == self.mode_name:
            return  # already on this mode

        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        if self.app_manager:
            if mode == "Eccentric":
                self.app_manager.go_eccentric()
            elif mode == "Elastic":
                self.app_manager.go_elastic()
            else:
                self.app_manager.go_selection(mode)
        else:
            if mode == "Eccentric":
                self.eccentric_window = EccentricTraining(user=self.user, mode_name=mode)
                self.eccentric_window.show()
                self.close()
            elif mode == "Elastic":
                from elastic_training import ElasticTraining
                self.elastic_window = ElasticTraining(user=self.user, mode_name=mode)
                self.elastic_window.show()
                self.close()
            else:
                from selection_mode import SelectionMode
                self.selection_window = SelectionMode(mode_name=mode, user=self.user)
                self.selection_window.show()
                self.close()

    def _ctrl_btn(self, text):
        """Small transparent +/- control used on the slider rows.

        The stylesheet is applied unconditionally (regardless of whether
        an icon is found) so the button never falls back to the default
        Qt/OS button chrome — previously that showed up as an unwanted
        white rectangular padding around the icon whenever the icon
        loaded successfully.
        """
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

    # ---- UI-only callback handlers (values kept for session start) ----
    def _on_weight_change(self, value):
        self.weight_value = value
        try:
            self.weight_display.setText(f"{value} kg")
        except Exception:
            pass

    def _on_time_change(self, value):
        self.time_value = value
        try:
            self.time_display.setText(f"{value} mins")
        except Exception:
            pass

    def _on_reps_change(self, value):
        self.reps_per_set_value = value
        try:
            self.reps_per_set_display.setText(f"{value} reps")
        except Exception:
            pass

    def _on_sets_change(self, value):
        self.num_sets_value = value
        try:
            self.num_sets_display.setText(f"{value} sets")
        except Exception:
            pass

    def _update_clock(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("h:mm ap, d MMM yyyy"))

    # ─────────────────────── Start → session hand-off ──────────────

    def _start_session(self):
        """Navigate to the dedicated Eccentric workout-session page.

        This mirrors SelectionMode.start_workout(): the configuration
        page's job is done once Start is pressed — it hands the chosen
        weight/time/reps/sets off to a separate session page
        (EccentricTrainingSession) rather than turning itself into a
        running session. No rep/set/hardware logic lives here.
        """
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        print(
            f"[INFO] Starting Eccentric session - Weight:{self.weight_value}kg "
            f"Time:{self.time_value}min Reps:{self.reps_per_set_value} "
            f"Sets:{self.num_sets_value}"
        )

        if self.app_manager:
            self.app_manager.start_workout(
                mode_name=self.mode_name,
                weight=self.weight_value,
                time_duration=self.time_value,
                set_type="down",       # not used by Eccentric — kept only
                weight_range=0,        # for AppManager.start_workout's shared signature
                reps=self.reps_per_set_value,
                num_sets=self.num_sets_value,
            )
        else:
            from eccentric_session import EccentricTrainingSession
            self.session_window = EccentricTrainingSession(
                user=self.user,
                mode_name=self.mode_name,
                weight=self.weight_value,
                time_duration=self.time_value,
                reps=self.reps_per_set_value,
                num_sets=self.num_sets_value,
            )
            self.session_window.show()
            self.close()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        eh, ew = int(h * 0.7), int(w * 1.5)
        self.ellipse_top.resize(ew, eh)
        self.ellipse_top.move(-int(w * 0.25), -int(eh * 0.4))
        self.ellipse_bottom.resize(ew, eh)
        self.ellipse_bottom.move(-int(w * 0.25), h - int(eh * 0.6))
        self.ellipse_bottom.lower()
        self.ellipse_top.lower()

    def _on_back(self):
        # This page is the Eccentric landing page (the counterpart of
        # SelectionMode for Standard), so "back" returns to the Training
        # Mode chooser — same behavior SelectionMode.go_back() uses.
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
        self.training_window.show()
        self.close()

    def _on_home(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        if self.app_manager:
            try:
                self.app_manager.go_home()
                return
            except Exception:
                pass

        from main import HomeScreen
        self.home_window = HomeScreen(user=self.user)
        self.home_window.show()
        self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = EccentricTraining()
    w.show()
    sys.exit(app.exec_())