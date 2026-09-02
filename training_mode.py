import sys
import os

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QHBoxLayout,
    QVBoxLayout, QSpacerItem, QSizePolicy, QGraphicsBlurEffect
)
from PyQt5.QtGui import QIcon, QFont, QPixmap
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime


class TrainingMode(QWidget):
    def __init__(self, app_manager=None, user=None):
        super().__init__()
        self.app_manager = app_manager
        self.user = user

        if self.app_manager and hasattr(self.app_manager, "user") and self.app_manager.user:
            self.user = self.app_manager.user

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, 'home')

        self.setWindowTitle('Thynkloop - Training Mode')
        self.setStyleSheet("background-color: #001016;")

        self.ellipse_top = QLabel(self)
        self.ellipse_bottom = QLabel(self)

        pixmap_top = QPixmap(os.path.join(self.assets_path, 'Ellipse 1088.svg'))
        pixmap_bottom = QPixmap(os.path.join(self.assets_path, 'Ellipse 1087.svg'))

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

        self.btn_back = self.create_icon_button('arrow button.svg', icon_size_top)
        self.btn_back.clicked.connect(self.go_back)

        self.time_label = QLabel(self)
        self.time_label.setFont(QFont('Segoe UI', 12))
        self.time_label.setStyleSheet("color: #FFFFFF; background: transparent;")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

        top_bar_layout.addWidget(self.btn_back)
        top_bar_layout.addSpacing(20)
        top_bar_layout.addWidget(self.time_label)
        top_bar_layout.addStretch()

        self.btn_home = self.create_icon_button('Home icon.svg', icon_size_top)
        self.btn_home.clicked.connect(self.go_home)

        self.btn_sound = self.create_icon_button('sound icon.svg', icon_size_top)
        self.btn_sound.clicked.connect(self.toggle_sound)

        self.btn_profile = self.create_icon_button('profile default icon.svg', icon_size_top)
        self.btn_profile.clicked.connect(self.show_profile)

        top_bar_layout.addWidget(self.btn_home)
        top_bar_layout.addWidget(self.btn_sound)
        top_bar_layout.addWidget(self.btn_profile)

        main_layout.addLayout(top_bar_layout)
        main_layout.addStretch(1)

        title_label = QLabel("Choose Your Training Mode")
        title_label.setFont(QFont('Segoe UI', 48, QFont.Bold))
        title_label.setStyleSheet("color: white; background: transparent;")
        title_label.setAlignment(Qt.AlignCenter)

        main_layout.addWidget(title_label)
        main_layout.addSpacerItem(QSpacerItem(20, 50, QSizePolicy.Minimum, QSizePolicy.Minimum))

        button_layout = QHBoxLayout()
        button_layout.setSpacing(20)

        tall_size = QSize(240, 350)
        wide_size = QSize(440, 160)

        self.btn_standard = self.create_training_button('standard.png', tall_size, "Standard")

        middle_column = QVBoxLayout()
        middle_column.setSpacing(20)

        self.btn_eccentric = self.create_training_button('eccentric.png', wide_size, "Eccentric")
        self.btn_elastic = self.create_training_button('elastic.png', wide_size, "Elastic")

        middle_column.addWidget(self.btn_eccentric)
        middle_column.addWidget(self.btn_elastic)

        self.btn_iso = self.create_training_button('isokinetic.png', tall_size, "Iso Kinetic")

        button_layout.addStretch(1)
        button_layout.addWidget(self.btn_standard)
        button_layout.addLayout(middle_column)
        button_layout.addWidget(self.btn_iso)
        button_layout.addStretch(1)

        main_layout.addLayout(button_layout)
        main_layout.addStretch(2)

        self.setLayout(main_layout)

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

    def create_training_button(self, image_name, size, mode_name):
        button = QPushButton()
        button.setFixedSize(size)
        button.setCursor(Qt.PointingHandCursor)

        image_path = os.path.join(self.assets_path, image_name).replace('\\', '/')

        button.setStyleSheet(f"""
            QPushButton {{
                background-image: url({image_path});
                background-position: center center;
                background-repeat: no-repeat;
                background-size: cover;
                border: none;
                border-radius: 15px;
            }}
        """)

        button.clicked.connect(lambda: self.open_training_mode(mode_name))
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

    def get_current_user(self):
        if self.app_manager and hasattr(self.app_manager, "user") and self.app_manager.user:
            return self.app_manager.user
        return self.user

    def open_training_mode(self, mode_name):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        self.user = self.get_current_user()

        if self.app_manager:
            self.app_manager.user = self.user
            if mode_name == "Eccentric":
                self.app_manager.go_eccentric()
            elif mode_name == "Elastic":
                self.app_manager.go_elastic()
            else:
                self.app_manager.go_selection(mode_name)
        else:
            if mode_name == "Eccentric":
                from eccentric_training import EccentricTraining
                self.eccentric_window = EccentricTraining(user=self.user, mode_name=mode_name)
                self.eccentric_window.show()
                self.hide()
            elif mode_name == "Elastic":
                from elastic_training import ElasticTraining
                self.elastic_window = ElasticTraining(user=self.user, mode_name=mode_name)
                self.elastic_window.show()
                self.hide()
            else:
                from selection_mode import SelectionMode
                self.selection_window = SelectionMode(user=self.user, mode_name=mode_name)
                self.selection_window.show()
                self.hide()

    def go_back(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        self.user = self.get_current_user()

        if self.app_manager:
            self.app_manager.user = self.user
            self.app_manager.go_home()
        else:
            from main import HomeScreen
            self.home_window = HomeScreen(user=self.user)
            self.home_window.show()
            self.hide()

    def go_home(self):
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        self.user = self.get_current_user()

        if self.app_manager:
            self.app_manager.user = self.user
            self.app_manager.go_home()
        else:
            from main import HomeScreen
            self.home_window = HomeScreen(user=self.user)
            self.home_window.show()
            self.hide()

    def show_profile(self):
        from profile_sidebar import ProfileSidebar
        current_user = self.get_current_user()
        ProfileSidebar(self.app_manager if self.app_manager else self, current_user)

    def toggle_sound(self):
        print("Sound icon clicked!")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TrainingMode()
    window.show()
    sys.exit(app.exec_())