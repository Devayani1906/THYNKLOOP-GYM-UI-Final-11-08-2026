import sys
import os
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QGraphicsBlurEffect, QSlider, QSizePolicy
from PyQt5.QtGui import QIcon, QFont, QPixmap, QPainter, QPainterPath
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime


class SelectionMode(QWidget):
    def __init__(self, app_manager=None, mode_name="Standard", user=None):
        super().__init__()
        self.app_manager = app_manager
        self.user = user
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, 'home')
        self.mode_name = mode_name
        self.setStyleSheet("background-color: #001016;")

        self.weight_value = 5
        self.time_value = 5
        self.weight_range_value = 5
        self.reps_per_set_value = 8
        self.num_sets_value = 3
        self.set_type = 'up'

        self.setup_background()
        self.setup_ui()
        self.select_set_type('up')

    def setup_background(self):
        self.ellipse_top = QLabel(self)
        self.ellipse_bottom = QLabel(self)
        for ellipse, img_name in [(self.ellipse_top, 'Ellipse 1088.svg'), (self.ellipse_bottom, 'Ellipse 1087.svg')]:
            pixmap = QPixmap(os.path.join(self.assets_path, img_name))
            if not pixmap.isNull():
                ellipse.setPixmap(pixmap)
                ellipse.setScaledContents(True)
                blur = QGraphicsBlurEffect()
                blur.setBlurRadius(150)
                ellipse.setGraphicsEffect(blur)

    def setup_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 50, 0, 0)
        main_layout.setSpacing(0)

        top_container = QWidget()
        top_container.setStyleSheet("background: transparent;")
        top_layout = QVBoxLayout(top_container)
        top_layout.setContentsMargins(50, 0, 50, 0)
        top_layout.addLayout(self.create_top_bar())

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
        left_column.addWidget(self.create_card("weigth_bg.png", "Weight", "dumbbell_icon.svg", "5 kg", 5, 100, 5, self.update_weight_value))
        left_column.addWidget(self.create_card("time_bg.png", "Time", "time_icon.svg", "5 mins", 5, 60, 5, self.update_time_value))

        right_column = QVBoxLayout()
        right_column.setSpacing(0)
        right_column.addWidget(self.create_combined_card())

        cards_layout.addLayout(left_column)
        cards_layout.addLayout(right_column)

        start_btn = QPushButton("▶ Start")
        start_btn.setFixedSize(230, 60)
        start_btn.setCursor(Qt.PointingHandCursor)
        start_btn.setFont(QFont('Segoe UI', 18, QFont.Bold))
        start_btn.setStyleSheet("QPushButton { background-color: #00A8E8; color: #000; border: none; border-radius: 15px; } QPushButton:hover { background-color: #0096D1; }")
        start_btn.clicked.connect(self.start_workout)

        main_layout.addWidget(top_container)
        main_layout.addSpacing(20)
        main_layout.addWidget(title)
        main_layout.addSpacing(40)
        main_layout.addWidget(cards_container)
        main_layout.addSpacing(30)
        main_layout.addWidget(start_btn, alignment=Qt.AlignCenter)
        main_layout.addStretch()
        main_layout.addWidget(self.create_tabs())
        self.setLayout(main_layout)

    def create_top_bar(self):
        layout = QHBoxLayout()
        self.btn_back = self.create_icon_button('arrow button.svg', QSize(40, 40))
        self.btn_back.clicked.connect(self.go_back)

        self.time_label = QLabel()
        self.time_label.setFont(QFont('Segoe UI', 12))
        self.time_label.setStyleSheet("color: #FFFFFF; background: transparent;")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

        layout.addWidget(self.btn_back)
        layout.addSpacing(20)
        layout.addWidget(self.time_label)
        layout.addStretch()

        for icon_name, callback in [('Home icon.svg', self.go_home), ('sound icon.svg', None), ('profile default icon.svg', None)]:
            btn = self.create_icon_button(icon_name, QSize(40, 40))
            if callback:
                btn.clicked.connect(callback)
            layout.addWidget(btn)
        return layout

    def create_icon_button(self, image_name, size):
        button = QPushButton()
        icon = QIcon(os.path.join(self.assets_path, image_name))
        if not icon.isNull():
            button.setIcon(icon)
            button.setIconSize(size)
        button.setFixedSize(size)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet("background-color: transparent; border: none;")
        return button

    def create_card(self, bg_image, title, icon_name, default_val, min_val, max_val, current_val, callback):
        card = QWidget()
        card.setFixedSize(520, 150)

        if bg_image:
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

        if not bg_image or not os.path.exists(os.path.join(self.assets_path, bg_image)):
            card.setStyleSheet("QWidget { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #007399, stop:1 #00A8E8); border-radius: 15px; }")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(30, 20, 30, 30)
        layout.setSpacing(18)

        header = QHBoxLayout()
        icon_btn = self.create_icon_button(icon_name, QSize(28, 28))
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
            slider = self.weight_slider = QSlider(Qt.Horizontal)
        else:
            self.time_display = display
            slider = self.time_slider = QSlider(Qt.Horizontal)

        header.addWidget(icon_btn)
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(display)
        layout.addLayout(header)

        slider_layout = QHBoxLayout()
        btn_minus = self.create_ctrl_btn("-")
        min_label = QLabel(str(min_val))
        min_label.setFont(QFont('Segoe UI', 10, QFont.Bold))
        min_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        min_label.setAlignment(Qt.AlignCenter)
        min_label.setFixedWidth(30)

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

        btn_plus = self.create_ctrl_btn("+")

        slider_layout.addWidget(btn_minus)
        slider_layout.addWidget(min_label)
        slider_layout.addWidget(slider, 1)
        slider_layout.addWidget(max_label)
        slider_layout.addWidget(btn_plus)
        layout.addLayout(slider_layout)

        slider.valueChanged.connect(callback)
        callback(current_val)
        btn_minus.clicked.connect(lambda: self.adjust_slider(slider, -1))
        btn_plus.clicked.connect(lambda: self.adjust_slider(slider, 1))

        return card

    def create_combined_card(self):
        container = QWidget()
        container.setFixedSize(520, 320)
        container.setStyleSheet("background: transparent;")

        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        tabs = QWidget()
        tabs.setFixedSize(520, 45)
        tabs.setStyleSheet("QWidget { background-color: #001016; border: 1px solid rgba(255, 255, 255, 0.1); border-top-left-radius: 15px; border-top-right-radius: 15px; border-bottom: none; }")

        tabs_layout = QHBoxLayout(tabs)
        tabs_layout.setSpacing(0)
        tabs_layout.setContentsMargins(0, 0, 0, 0)

        self.btn_upset = QPushButton("↑ Up Set")
        self.btn_downset = QPushButton("↓ Down Set")
        for btn in [self.btn_upset, self.btn_downset]:
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            btn.setMinimumHeight(45)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFont(QFont('Segoe UI', 16, QFont.Bold))
            btn.setStyleSheet("QPushButton { background: transparent; color: rgba(255, 255, 255, 0.35); border: none; } QPushButton:hover { background: rgba(255, 255, 255, 0.03); color: rgba(255, 255, 255, 0.5); }")

        self.btn_upset.clicked.connect(lambda: self.select_set_type('up'))
        self.btn_downset.clicked.connect(lambda: self.select_set_type('down'))
        tabs_layout.addWidget(self.btn_upset)
        tabs_layout.addWidget(self.btn_downset)
        main_layout.addWidget(tabs)

        card = QWidget()
        card.setFixedSize(520, 275)

        bg_path = os.path.join(self.assets_path, 'reps_bg.png')
        if os.path.exists(bg_path):
            bg_label = QLabel(card)
            bg_label.setGeometry(0, 0, 520, 275)
            pixmap = QPixmap(bg_path)
            if not pixmap.isNull():
                rounded = QPixmap(520, 275)
                rounded.fill(Qt.transparent)
                painter = QPainter(rounded)
                painter.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addRoundedRect(0, 0, 520, 275, 15, 15)
                rect_top = QPainterPath()
                rect_top.addRect(0, 0, 520, 15)
                path = path.united(rect_top)
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, pixmap.scaled(520, 275, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
                painter.end()
                bg_label.setPixmap(rounded)
                blur = QGraphicsBlurEffect()
                blur.setBlurRadius(2)
                bg_label.setGraphicsEffect(blur)
                bg_label.lower()

        layout = QVBoxLayout(card)
        layout.setContentsMargins(25, 15, 25, 15)
        layout.setSpacing(8)

        layout.addLayout(self.create_slider_section("Decreasing weight", "time_icon.svg", "5 kg", 5, 20, 5, self.update_weight_range_value, False))
        layout.addSpacing(8)
        layout.addLayout(self.create_slider_section("Reps per Set", None, "8 reps", 1, 20, 8, self.update_reps_per_set_value, "reps_per_set"))
        layout.addSpacing(8)
        layout.addLayout(self.create_slider_section("No of Sets", None, "3 sets", 1, 10, 3, self.update_num_sets_value, True))

        main_layout.addWidget(card)
        return container

    def create_slider_section(self, title, icon_name, default_val, min_val, max_val, current_val, callback, is_sets):
        section = QVBoxLayout()
        section.setSpacing(3)

        header = QHBoxLayout()
        header.setSpacing(8)

        if is_sets == True:
            self.num_sets_icon = QLabel("↓")
            self.num_sets_icon.setFont(QFont('Segoe UI', 16))
            self.num_sets_icon.setStyleSheet("color: #FFF; background: transparent;")
            self.num_sets_icon.setFixedSize(20, 20)
            self.num_sets_icon.setAlignment(Qt.AlignCenter)
            header.addWidget(self.num_sets_icon)
        elif is_sets == "reps_per_set":
            reps_per_set_icon = QLabel("⇅")
            reps_per_set_icon.setFont(QFont('Segoe UI', 14))
            reps_per_set_icon.setStyleSheet("color: #FFF; background: transparent;")
            reps_per_set_icon.setFixedSize(20, 20)
            reps_per_set_icon.setAlignment(Qt.AlignCenter)
            header.addWidget(reps_per_set_icon)
        elif icon_name:
            icon_btn = self.create_icon_button(icon_name, QSize(20, 20))
            icon_btn.setFixedSize(20, 20)
            header.addWidget(icon_btn)

        title_label = QLabel(title)
        title_label.setFont(QFont('Segoe UI', 12, QFont.DemiBold))
        title_label.setStyleSheet("color: #FFF; background: transparent;letter-spacing:1px;")

        if is_sets == False and icon_name:
            self.weight_range_title = title_label

        display = QLabel(default_val)
        display.setFont(QFont('Segoe UI', 14, QFont.DemiBold))
        display.setStyleSheet("color: #FFF; background: transparent;")
        display.setAlignment(Qt.AlignRight)

        if is_sets == True:
            self.num_sets_display = display
        elif is_sets == "reps_per_set":
            self.reps_per_set_display = display
        else:
            self.weight_range_display = display

        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(display)
        section.addLayout(header)

        slider_layout = QHBoxLayout()
        slider_layout.setSpacing(5)

        btn_minus = self.create_ctrl_btn("-")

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

        if is_sets == True:
            slider.setEnabled(True)
            self.num_sets_slider = slider
            btn_minus.setEnabled(True)
            self.num_sets_btn_minus = btn_minus
        elif is_sets == "reps_per_set":
            self.reps_per_set_slider = slider
        else:
            self.weight_range_slider = slider

        max_label = QLabel(str(max_val))
        max_label.setFont(QFont('Segoe UI', 9, QFont.Bold))
        max_label.setStyleSheet("color: rgba(255, 255, 255, 0.9); background: transparent;")
        max_label.setAlignment(Qt.AlignCenter)
        max_label.setFixedWidth(20)

        btn_plus = self.create_ctrl_btn("+")
        if is_sets == True:
            btn_plus.setEnabled(True)
            self.num_sets_btn_plus = btn_plus

        slider_layout.addWidget(btn_minus)
        slider_layout.addWidget(min_label)
        slider_layout.addWidget(slider, 1)
        slider_layout.addWidget(max_label)
        slider_layout.addWidget(btn_plus)
        section.addLayout(slider_layout)

        slider.valueChanged.connect(callback)
        btn_minus.clicked.connect(lambda: self.adjust_slider(slider, -1))
        btn_plus.clicked.connect(lambda: self.adjust_slider(slider, 1))

        return section

    def create_tabs(self):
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
            btn.clicked.connect(lambda checked, m=mode: self.switch_mode(m))
            layout.addWidget(btn)
        return tabs

    def create_ctrl_btn(self, text):
        """Small transparent +/- control used on the slider rows.

        The stylesheet is applied unconditionally (regardless of whether
        an icon is found) so the button never falls back to the default
        Qt/OS button chrome — previously the stylesheet was only set in
        the text-fallback branch, so whenever the plus/minus icon loaded
        successfully the button kept its default chrome, showing up as
        an unwanted white rectangular padding around the icon.
        """
        button = QPushButton()
        button.setFixedSize(30, 30)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet(
            "QPushButton { background-color: transparent; border: none; border-radius: 15px; padding: 0px; }"
            "QPushButton:hover { background-color: rgba(0, 0, 0, 0.15); }"
            "QPushButton:pressed { background-color: rgba(0, 0, 0, 0.25); }"
        )
        icon = QIcon(os.path.join(self.assets_path, 'plus_icon.svg' if text == "+" else 'minus_icon.svg'))
        if not icon.isNull():
            button.setIcon(icon)
            button.setIconSize(QSize(18, 18))
        else:
            button.setText(text)
            button.setFont(QFont('Segoe UI', 14, QFont.Bold))
        return button

    def select_set_type(self, set_type):
        self.set_type = set_type
        active = "QPushButton { background: qlineargradient(x1:0, y1:1, x2:0, y2:0, stop:0 rgba(0, 168, 232, 0.5), stop:0.6 rgba(0, 168, 232, 0.15), stop:1 rgba(0, 168, 232, 0)); color: #00D4FF; border: none; font-weight: bold; }"
        inactive = "QPushButton { background: transparent; color: rgba(255, 255, 255, 0.35); border: none; } QPushButton:hover { background: rgba(255, 255, 255, 0.03); color: rgba(255, 255, 255, 0.5); }"

        if set_type == 'up':
            self.btn_upset.setStyleSheet(active)
            self.btn_upset.setFont(QFont('Segoe UI', 12, QFont.Bold))
            self.btn_downset.setStyleSheet(inactive)
            self.btn_downset.setFont(QFont('Segoe UI', 18, QFont.Bold))
            self.num_sets_icon.setText("↑")
            self.weight_range_title.setText("Increasing weight")
        else:
            self.btn_downset.setStyleSheet(active)
            self.btn_downset.setFont(QFont('Segoe UI', 12, QFont.Bold))
            self.btn_upset.setStyleSheet(inactive)
            self.btn_upset.setFont(QFont('Segoe UI', 18, QFont.Bold))
            self.num_sets_icon.setText("↓")
            self.weight_range_title.setText("Decreasing weight")

        self.num_sets_slider.setEnabled(True)
        self.num_sets_btn_minus.setEnabled(True)
        self.num_sets_btn_plus.setEnabled(True)

    def update_weight_value(self, value):
        self.weight_value = value
        self.weight_display.setText(f"{value} kg")

    def update_time_value(self, value):
        self.time_value = value
        self.time_display.setText(f"{value} mins")

    def update_weight_range_value(self, value):
        self.weight_range_value = value
        self.weight_range_display.setText(f"{value} kg")

    def update_reps_per_set_value(self, value):
        self.reps_per_set_value = value
        self.reps_per_set_display.setText(f"{value} reps")

    def update_num_sets_value(self, value):
        self.num_sets_value = value
        self.num_sets_display.setText(f"{value} sets")

    def adjust_slider(self, slider, delta):
        new_val = slider.value() + delta
        if slider.minimum() <= new_val <= slider.maximum():
            slider.setValue(new_val)

    def update_clock(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("h:mm ap, d MMM yyyy"))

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

    def start_workout(self):
        print(
            f"[INFO] Starting workout - Mode: {self.mode_name}, "
            f"Weight: {self.weight_value}, "
            f"Time: {self.time_value}, "
            f"Set: {self.set_type}, "
            f"Reps per Set: {self.reps_per_set_value}, "
            f"No of Sets: {self.num_sets_value}, "
            f"Weight Range: {self.weight_range_value}"
        )

        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        if self.mode_name == "Elastic":
            if self.app_manager:
                self.app_manager.go_elastic()
            else:
                from elastic_training import ElasticTraining
                self.training_screen = ElasticTraining(user=self.user, mode_name=self.mode_name)
                self.training_screen.parent_window = self
                self.training_screen.show()
                self.hide()
            return

        if self.app_manager:
            self.app_manager.start_workout(
                mode_name=self.mode_name,
                weight=self.weight_value,
                time_duration=self.time_value,
                weight_range=self.weight_range_value,
                set_type=self.set_type,
                reps=self.reps_per_set_value,
                num_sets=self.num_sets_value,
            )
        else:
            # Open the appropriate training screen for the selected mode.
            # Keep StandardTraining as the fallback and add specific
            # wrappers for Eccentric, Elastic and Iso Kinetic.
            if self.mode_name == "Eccentric":
                from eccentric_session import EccentricTrainingSession
                self.training_screen = EccentricTrainingSession(
                    user=self.user,
                    mode_name=self.mode_name,
                    weight=self.weight_value,
                    time_duration=self.time_value,
                    reps=self.reps_per_set_value,
                    num_sets=self.num_sets_value,
                )
            elif self.mode_name == "Iso Kinetic":
                from isokinetic_training import IsoKineticTraining
                self.training_screen = IsoKineticTraining(
                    user=self.user,
                    mode_name=self.mode_name,
                    weight=self.weight_value,
                    time_duration=self.time_value,
                    weight_range=self.weight_range_value,
                    set_type=self.set_type,
                    reps=self.reps_per_set_value,
                    num_sets=self.num_sets_value,
                )
            else:
                from standard_training import StandardTraining
                self.training_screen = StandardTraining(
                    user=self.user,
                    mode_name=self.mode_name,
                    weight=self.weight_value,
                    time_duration=self.time_value,
                    weight_range=self.weight_range_value,
                    set_type=self.set_type,
                    reps=self.reps_per_set_value,
                    num_sets=self.num_sets_value,
                )
            self.training_screen.parent_window = self
            self.training_screen.show()
            self.hide()

    def switch_mode(self, mode):
        print(f"[INFO] Switching to mode: {mode}")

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
                self.eccentric_window.show()
                self.close()
            elif mode == "Elastic":
                from elastic_training import ElasticTraining
                self.elastic_window = ElasticTraining(user=self.user, mode_name=mode)
                self.elastic_window.show()
                self.close()
            else:
                self.selection_window = SelectionMode(
                    mode_name=mode,
                    user=self.user,
                )
                self.selection_window.show()
                self.close()

    def go_back(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        if self.app_manager:
            self.app_manager.go_training()
        else:
            from training_mode import TrainingMode
            self.training_window = TrainingMode()
            self.training_window.show()
            self.close()

    def go_home(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        if self.app_manager:
            self.app_manager.go_home()
        else:
            from main import HomeScreen
            self.home_window = HomeScreen()
            self.home_window.show()
            self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SelectionMode(mode_name="Standard")
    window.show()
    sys.exit(app.exec_())