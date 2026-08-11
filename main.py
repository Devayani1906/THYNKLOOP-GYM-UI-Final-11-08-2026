import sys
import os

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QHBoxLayout,
    QVBoxLayout, QSpacerItem, QSizePolicy, QGraphicsBlurEffect,
)
from PyQt5.QtGui import QIcon, QFont, QPixmap
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime


class HomeScreen(QWidget):
    def __init__(self, app_manager=None, user=None):
        super().__init__()

        self.app_manager = app_manager
        self.user = user

        if self.app_manager and hasattr(self.app_manager, "user"):
            self.user = self.app_manager.user

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, "home")

        self.setWindowTitle("Thynkloop")
        self.setStyleSheet("background-color: #001016;")

        self.ellipse_top = QLabel(self)
        self.ellipse_bottom = QLabel(self)

        pixmap_top = QPixmap(os.path.join(self.assets_path, "Ellipse 1088.svg"))
        pixmap_bottom = QPixmap(os.path.join(self.assets_path, "Ellipse 1087.svg"))

        self.ellipse_top.setPixmap(pixmap_top)
        self.ellipse_bottom.setPixmap(pixmap_bottom)
        self.ellipse_top.setScaledContents(True)
        self.ellipse_bottom.setScaledContents(True)

        blur_effect_top = QGraphicsBlurEffect()
        blur_effect_top.setBlurRadius(150)
        self.ellipse_top.setGraphicsEffect(blur_effect_top)

        blur_effect_bottom = QGraphicsBlurEffect()
        blur_effect_bottom.setBlurRadius(150)
        self.ellipse_bottom.setGraphicsEffect(blur_effect_bottom)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(50, 50, 50, 50)

        top_bar_layout = QHBoxLayout()
        icon_size_top = QSize(40, 40)

        self.time_label = QLabel(self)
        self.time_label.setFont(QFont("Segoe UI", 12))
        self.time_label.setStyleSheet("color: #FFFFFF; background: transparent;")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

        self.btn_sound = self.create_icon_button("sound icon.svg", icon_size_top)
        self.btn_sound.clicked.connect(self.toggle_sound)

        self.btn_logout = QPushButton("Logout")
        self.btn_logout.setFixedSize(90, 38)
        self.btn_logout.setCursor(Qt.PointingHandCursor)
        self.btn_logout.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 82, 82, 0.15);
                color: #FF5252;
                border: 1px solid #FF5252;
                border-radius: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(255, 82, 82, 0.35);
            }
        """)
        self.btn_logout.clicked.connect(self.confirm_logout)

        self.btn_profile = self.create_icon_button("profile default icon.svg", icon_size_top)
        self.btn_profile.clicked.connect(self.show_profile)

        top_bar_layout.addWidget(self.time_label)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(self.btn_sound)
        top_bar_layout.addWidget(self.btn_logout)
        top_bar_layout.addWidget(self.btn_profile)

        main_layout.addLayout(top_bar_layout)
        main_layout.addStretch(1)

        self.title_label = QLabel()
        self.title_label.setFont(QFont("Segoe UI", 48, QFont.Bold))
        self.title_label.setStyleSheet("color: white; background: transparent;")
        self.title_label.setAlignment(Qt.AlignCenter)

        self.subtitle_label = QLabel()
        self.subtitle_label.setFont(QFont("Segoe UI", 16))
        self.subtitle_label.setStyleSheet("color: #E0E0E0; background: transparent;")
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setWordWrap(True)

        self.set_user(self.user)

        main_layout.addWidget(self.title_label)
        main_layout.addWidget(self.subtitle_label)
        main_layout.addSpacerItem(QSpacerItem(20, 50, QSizePolicy.Minimum, QSizePolicy.Minimum))

        button_layout = QHBoxLayout()
        button_layout.setSpacing(30)
        button_size = QSize(300, 200)

        self.btn_strength = self.create_main_button("Strength test.png", button_size)
        self.btn_strength.clicked.connect(self.show_strength_test)

        self.btn_start = self.create_main_button("start.png", button_size)
        self.btn_start.clicked.connect(self.start_training)

        self.btn_login = self.create_main_button("login.png", button_size)
        self.btn_login.clicked.connect(self.sign_in)

        button_layout.addStretch(1)
        button_layout.addWidget(self.btn_strength)
        button_layout.addWidget(self.btn_start)
        button_layout.addWidget(self.btn_login)
        button_layout.addStretch(1)

        main_layout.addLayout(button_layout)
        main_layout.addStretch(2)

        self.setLayout(main_layout)

    def set_user(self, user):
        self.user = user

        username = self.user.get("username", "Warrior") if self.user else "Warrior"
        self.title_label.setText(f"Welcome {username}!")

        if self.user:
            subtitle_text = "Ready to build strength, sweat with purpose, and make every rep count!"
            self.btn_logout.show()
        else:
            subtitle_text = "Ready to explore? Login to save your progress and track your journey!"
            self.btn_logout.hide()

        self.subtitle_label.setText(subtitle_text)

    def get_current_user(self):
        if self.app_manager and hasattr(self.app_manager, "user"):
            return self.app_manager.user
        return self.user

    def update_time(self):
        current_datetime = QDateTime.currentDateTime()
        time_string = current_datetime.toString("h:mm ap, d MMM yyyy")
        self.time_label.setText(time_string)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        window_width = self.width()
        window_height = self.height()

        ellipse_height = int(window_height * 0.7)
        ellipse_width = int(window_width * 1.5)

        self.ellipse_top.resize(ellipse_width, ellipse_height)
        self.ellipse_top.move(-int(window_width * 0.25), -int(ellipse_height * 0.4))

        self.ellipse_bottom.resize(ellipse_width, ellipse_height)
        self.ellipse_bottom.move(-int(window_width * 0.25), window_height - int(ellipse_height * 0.6))

        self.ellipse_bottom.lower()
        self.ellipse_top.lower()

    def create_main_button(self, image_name, size):
        button = QPushButton()
        button.setFixedSize(size)
        button.setCursor(Qt.PointingHandCursor)

        image_path = os.path.join(self.assets_path, image_name)

        if os.path.exists(image_path):
            button.setIcon(QIcon(image_path))
            button.setIconSize(size)
        else:
            print("[IMAGE ERROR] Missing main button image:", image_path)
            button.setText(image_name)

        button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: 1px solid rgba(255, 255, 255, 50);
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: rgba(0, 168, 232, 0.12);
            }
        """)

        return button

    def create_icon_button(self, image_name, size):
        button = QPushButton()

        icon_path = os.path.join(self.assets_path, image_name)

        button.setIcon(QIcon(icon_path))
        button.setIconSize(size)
        button.setFixedSize(size)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet("background-color: transparent; border: none;")

        return button

    def show_strength_test(self):
        print("Strength Test button clicked!")

    def start_training(self):
        self.user = self.get_current_user()

        if self.app_manager:
            self.app_manager.user = self.user
            self.app_manager.go_training()
        else:
            from training_mode import TrainingMode
            self.training_window = TrainingMode(user=self.user)
            self.training_window.show()
            self.hide()

    def _do_logout(self):
        try:
            if hasattr(self, "logout_overlay"):
                self.logout_overlay.deleteLater()
        except Exception:
            pass

        if self.app_manager:
            self.app_manager.logout()
        else:
            self.user = None
            self.set_user(None)

    def confirm_logout(self):
        self.logout_overlay = QWidget(self)
        self.logout_overlay.setGeometry(0, 0, self.width(), self.height())
        self.logout_overlay.setStyleSheet("background: rgba(0, 0, 0, 0.65);")
        self.logout_overlay.raise_()

        outer = QVBoxLayout(self.logout_overlay)
        outer.setAlignment(Qt.AlignCenter)

        card = QWidget()
        card.setFixedSize(520, 280)
        card.setStyleSheet("""
            QWidget {
                background-color: #002030;
                border-radius: 22px;
                border: 2px solid rgba(0, 168, 232, 0.45);
            }
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(35, 28, 35, 28)
        layout.setSpacing(18)

        icon = QLabel("↪")
        icon.setFixedSize(62, 62)
        icon.setAlignment(Qt.AlignCenter)
        icon.setFont(QFont("Segoe UI", 32, QFont.Bold))
        icon.setStyleSheet("""
            QLabel {
                color: #00A8E8;
                background: rgba(0, 168, 232, 0.15);
                border-radius: 31px;
                border: 1px solid rgba(0, 168, 232, 0.5);
            }
        """)

        title = QLabel("Logout?")
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: white; background: transparent; border: none;")

        message = QLabel("Are you sure you want to logout from this session?")
        message.setFont(QFont("Segoe UI", 13))
        message.setAlignment(Qt.AlignCenter)
        message.setWordWrap(True)
        message.setStyleSheet("color: rgba(255,255,255,0.70); background: transparent; border: none;")

        btn_row = QHBoxLayout()
        btn_row.setSpacing(18)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedSize(160, 48)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setFont(QFont("Segoe UI", 13, QFont.Bold))
        cancel_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: white;
                border: 1px solid rgba(255, 255, 255, 0.25);
                border-radius: 14px;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.16);
            }
        """)

        logout_btn = QPushButton("Logout")
        logout_btn.setFixedSize(160, 48)
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.setFont(QFont("Segoe UI", 13, QFont.Bold))
        logout_btn.setStyleSheet("""
            QPushButton {
                background: #00A8E8;
                color: #001016;
                border: none;
                border-radius: 14px;
            }
            QPushButton:hover {
                background: #00C8FF;
            }
        """)

        cancel_btn.clicked.connect(self.logout_overlay.deleteLater)
        logout_btn.clicked.connect(self._do_logout)

        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(logout_btn)
        btn_row.addStretch()

        layout.addWidget(icon, alignment=Qt.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(message)
        layout.addLayout(btn_row)

        outer.addWidget(card)
        self.logout_overlay.show()

    def sign_in(self):
        if self.app_manager:
            self.app_manager.show_page("login")
        else:
            from login_screen import LoginScreen
            self.login_window = LoginScreen()
            self.login_window.show()
            self.close()

    def show_profile(self):
        from profile_sidebar import ProfileSidebar

        current_user = self.get_current_user()

        ProfileSidebar(
            self.app_manager if self.app_manager else self,
            current_user
        )

    def toggle_sound(self):
        print("Sound icon clicked!")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HomeScreen()
    window.show()
    sys.exit(app.exec_())