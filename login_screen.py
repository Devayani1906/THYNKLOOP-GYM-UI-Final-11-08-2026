"""
login_screen.py  —  Thynkloop Display PC
"""

import os
import sys
import qrcode

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox, QGraphicsBlurEffect,
    QScrollArea,
)
from PyQt5.QtCore import Qt, QSize, QEvent, QTimer
from PyQt5.QtGui  import QFont, QIcon, QPixmap, QImage

from firebase_auth    import (
    create_account, login, send_reset_email,
    get_display_session, clear_display_session, get_last_error,
)
from virtual_keyboard import VirtualKeyboard


GYM_QR_PAYLOAD   = "GYM_DISPLAY_LOGIN"
POLL_INTERVAL_MS = 2_000


def _make_qr_pixmap(data: str, size: int = 180) -> QPixmap:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img    = qr.make_image(fill_color="#00A8E8", back_color="#001016").convert("RGB")
    img    = img.resize((size, size))
    raw    = img.tobytes("raw", "RGB")
    qt_img = QImage(raw, img.width, img.height, QImage.Format_RGB888)
    return QPixmap.fromImage(qt_img)


class LoginScreen(QWidget):
    def __init__(self, app_manager=None):
        super().__init__()

        self.app_manager    = app_manager
        self.user           = None
        self.is_signup_mode = False

        self.base_dir    = os.path.dirname(os.path.abspath(__file__))
        self.assets_path = os.path.join(self.base_dir, "home")

        self.setWindowTitle("Thynkloop — Login")
        self.setStyleSheet("background-color: #001016;")

        self._setup_background()
        self._setup_ui()
        self._install_keyboard()
        self._start_qr_polling()

    def _setup_background(self):
        self.ellipse_top    = QLabel(self)
        self.ellipse_bottom = QLabel(self)

        for ellipse, img in [
            (self.ellipse_top,    "Ellipse 1088.svg"),
            (self.ellipse_bottom, "Ellipse 1087.svg"),
        ]:
            px = QPixmap(os.path.join(self.assets_path, img))
            ellipse.setPixmap(px)
            ellipse.setScaledContents(True)
            blur = QGraphicsBlurEffect()
            blur.setBlurRadius(150)
            ellipse.setGraphicsEffect(blur)

    def _setup_ui(self):
        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollBar:vertical { width: 0px; }"
        )
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        ml = QVBoxLayout(content)
        ml.setContentsMargins(50, 20, 50, 20)
        ml.setSpacing(0)
        self.main_layout = ml
        scroll.setWidget(content)

        top_bar = QHBoxLayout()
        self.btn_back = self._make_icon_button("arrow button.svg", QSize(35, 35))
        self.btn_back.clicked.connect(self.go_back)
        top_bar.addWidget(self.btn_back)
        top_bar.addStretch()
        ml.addLayout(top_bar)
        ml.addStretch(1)

        self.title = QLabel("Welcome Back!")
        self.title.setFont(QFont("Segoe UI", 34, QFont.Bold))
        self.title.setStyleSheet("color: white; background: transparent;")
        self.title.setAlignment(Qt.AlignCenter)

        self.subtitle = QLabel("Sign in to your account")
        self.subtitle.setFont(QFont("Segoe UI", 13))
        self.subtitle.setStyleSheet("color: #E0E0E0; background: transparent;")
        self.subtitle.setAlignment(Qt.AlignCenter)

        ml.addWidget(self.title)
        ml.addWidget(self.subtitle)
        ml.addSpacing(20)

        cards = QWidget()
        cards.setStyleSheet("background: transparent;")
        cl = QVBoxLayout(cards)
        cl.setSpacing(10)
        cl.setContentsMargins(290, 0, 290, 0)

        self.username_card, self.username_input, _ = self._make_input_card(
            "Username", "WarriorJohn"
        )
        cl.addWidget(self.username_card)
        self.username_card.hide()

        self.email_card, self.email_input, _ = self._make_input_card(
            "Email or Username", "warrior@gym.com"
        )
        cl.addWidget(self.email_card)

        self.password_card, self.password_input, _ = self._make_input_card(
            "Password", "Enter your password", is_password=True
        )
        self.password_input.returnPressed.connect(self._handle_main_action)
        cl.addWidget(self.password_card)

        ml.addWidget(cards)
        ml.addSpacing(14)

        self.main_btn = QPushButton("Login")
        self.main_btn.setFixedSize(220, 46)
        self.main_btn.setCursor(Qt.PointingHandCursor)
        self.main_btn.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.main_btn.setStyleSheet("""
            QPushButton {
                background-color: #00A8E8;
                color: #000000;
                border: none;
                border-radius: 15px;
            }
            QPushButton:hover { background-color: #0096D1; }
        """)
        self.main_btn.clicked.connect(self._handle_main_action)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self.main_btn)
        btn_row.addStretch()
        ml.addLayout(btn_row)
        ml.addSpacing(8)

        self.toggle_btn = self._make_text_button(
            "Don't have an account? Create one", 11
        )
        self.toggle_btn.clicked.connect(self._toggle_mode)

        self.forgot_btn = self._make_text_button("Forgot Password?", 11)
        self.forgot_btn.clicked.connect(self._open_forgot_password)

        ml.addWidget(self.toggle_btn, alignment=Qt.AlignCenter)
        ml.addWidget(self.forgot_btn, alignment=Qt.AlignCenter)

        ml.addSpacing(30)
        ml.addWidget(self._build_qr_section(), alignment=Qt.AlignHCenter)
        ml.addStretch(1)

        self.keyboard = VirtualKeyboard(self)

        root.addWidget(scroll, 1)
        root.addWidget(self.keyboard, 0)
        self.setLayout(root)

    def _build_qr_section(self) -> QWidget:
        outer = QWidget()
        outer.setStyleSheet("background: transparent;")
        ol = QVBoxLayout(outer)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(10)
        ol.setAlignment(Qt.AlignHCenter)

        scan_title = QLabel("Scan to Connect Display")
        scan_title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        scan_title.setStyleSheet("color: #00A8E8; background: transparent;")
        scan_title.setAlignment(Qt.AlignCenter)
        ol.addWidget(scan_title)

        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: #002030;
                border-radius: 18px;
            }
        """)
        card.setFixedWidth(260)

        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 18, 20, 16)
        cl.setSpacing(8)
        cl.setAlignment(Qt.AlignHCenter)

        qr_img = QLabel()
        qr_img.setPixmap(_make_qr_pixmap(GYM_QR_PAYLOAD, size=180))
        qr_img.setAlignment(Qt.AlignCenter)
        qr_img.setStyleSheet("background: transparent;")

        caption = QLabel("Open app → Scan this code")
        caption.setFont(QFont("Segoe UI", 10))
        caption.setStyleSheet("color: #80C8E0; background: transparent;")
        caption.setAlignment(Qt.AlignCenter)

        self.qr_status = QLabel("⏳  Waiting for scan…")
        self.qr_status.setFont(QFont("Segoe UI", 10))
        self.qr_status.setStyleSheet("color: #607D8B; background: transparent;")
        self.qr_status.setAlignment(Qt.AlignCenter)

        cl.addWidget(qr_img)
        cl.addWidget(caption)
        cl.addWidget(self.qr_status)

        ol.addWidget(card, alignment=Qt.AlignHCenter)
        return outer

    def _start_qr_polling(self):
        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._check_qr_session)
        self._poll_timer.start(POLL_INTERVAL_MS)

    def _check_qr_session(self):
        session = get_display_session()
        if session:
            self._poll_timer.stop()
            self._on_session_received(session)

    def _on_session_received(self, session: dict):
        username = session.get("username", "Member")

        self.qr_status.setStyleSheet("color: #00C853; background: transparent;")
        self.qr_status.setText(f"✅  Connected: {username}")

        clear_display_session()

        import firebase_auth
        firebase_auth._current_user = {
            "localId":  session.get("uid"),
            "email":    session.get("email"),
            "username": session.get("username"),
            "idToken":  session.get("idToken"),
        }

        print(f"[login_screen] QR session cached for: {username}")

        QTimer.singleShot(600, lambda: self._navigate_after_login(session))

    def _navigate_after_login(self, user: dict):
        self._stop_all_timers()

        if self.app_manager:
            self.app_manager.on_login_success(user)
        else:
            try:
                from main import HomeScreen
                self._home = HomeScreen(user=user)
                self._home.show()
            except ImportError:
                QMessageBox.information(
                    self, "Login OK",
                    f"Welcome, {user.get('username', 'Warrior')}!\n"
                    "(No app_manager — standalone mode)"
                )

    def _install_keyboard(self):
        for f in (self.username_input, self.email_input, self.password_input):
            f.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj in (self.username_input, self.email_input, self.password_input):
            if event.type() in (QEvent.MouseButtonPress, QEvent.FocusIn):
                self.keyboard.show_for(obj)
        return super().eventFilter(obj, event)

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

    def _toggle_mode(self):
        self.is_signup_mode = not self.is_signup_mode

        if self.is_signup_mode:
            self.title.setText("Create Account")
            self.subtitle.setText("Join the warrior community")
            self.username_card.show()
            self.main_btn.setText("Create Account")
            self.toggle_btn.setText("Already have an account? Login")
            self.forgot_btn.hide()
        else:
            self.title.setText("Welcome Back!")
            self.subtitle.setText("Sign in to your account")
            self.username_card.hide()
            self.main_btn.setText("Login")
            self.toggle_btn.setText("Don't have an account? Create one")
            self.forgot_btn.show()

    def _handle_main_action(self):
        if self.is_signup_mode:
            self._handle_signup()
        else:
            self._handle_login()

    def _handle_login(self):
        email    = self.email_input.text().strip()
        password = self.password_input.text().strip()

        if not email or not password:
            QMessageBox.warning(self, "Missing Fields",
                                "Please enter email and password.")
            return

        user = login(email, password)
        if user:
            user.setdefault("username", "Warrior")
            self.user = user
            self._navigate_after_login(user)
        else:
            err = get_last_error()
            if err and "INVALID_LOGIN_CREDENTIALS" in err:
                message = (
                    "Incorrect email or password.\n\n"
                    "This usually means the account credentials are wrong, "
                    "or the user does not have a password set in Firebase."
                )
            else:
                message = "Incorrect email or password."

            detail = f"\n\nDetails: {err}" if err else ""
            QMessageBox.warning(self, "Login Failed", message + detail)

    def _handle_signup(self):
        username = self.username_input.text().strip()
        email    = self.email_input.text().strip()
        password = self.password_input.text().strip()

        if not username or not email or not password:
            QMessageBox.warning(self, "Missing Fields",
                                "Please fill in all fields.")
            return

        if create_account(email, password, username):
            QMessageBox.information(self, "Account Created",
                                    f"Welcome, {username}! You can now log in.")
            self._toggle_mode()
        else:
            QMessageBox.warning(self, "Sign-up Failed",
                                "Could not create account. Try a different email.")

    def _open_forgot_password(self):
        email = self.email_input.text().strip()
        if not email:
            QMessageBox.information(self, "Reset Password",
                                    "Enter your email above first.")
            return
        if send_reset_email(email):
            QMessageBox.information(self, "Email Sent",
                                    f"Password reset link sent to:\n{email}")
        else:
            QMessageBox.warning(self, "Failed",
                                "Could not send reset email.")

    def go_back(self):
        self._stop_all_timers()
        if self.app_manager:
            self.app_manager.go_home()

    def set_user(self, user):
        self.user = user
        self.email_input.clear()
        self.password_input.clear()
        self.qr_status.setStyleSheet("color: #607D8B; background: transparent;")
        self.qr_status.setText("⏳  Waiting for scan…")
        if not (hasattr(self, "_poll_timer") and self._poll_timer.isActive()):
            self._start_qr_polling()

    def _stop_all_timers(self):
        if hasattr(self, "_poll_timer") and self._poll_timer.isActive():
            self._poll_timer.stop()

    def closeEvent(self, event):
        self._stop_all_timers()
        event.accept()

    def _make_input_card(self, label_text, placeholder, is_password=False):
        container = QWidget()
        layout    = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        label = QLabel(label_text)
        label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        label.setStyleSheet("color: white;")
        layout.addWidget(label)

        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        field.setFont(QFont("Segoe UI", 12))
        field.setFixedHeight(42)
        field.setStyleSheet("""
            QLineEdit {
                background-color: #007399;
                border-radius: 12px;
                border: 3px solid #001a26;
                padding-left: 18px;
                color: white;
            }
            QLineEdit:focus { border: 3px solid #00A8E8; }
        """)
        if is_password:
            field.setEchoMode(QLineEdit.Password)
        layout.addWidget(field)

        return container, field, label

    def _make_icon_button(self, image_name, size):
        btn = QPushButton()
        icon_path = os.path.join(self.assets_path, image_name)
        if os.path.exists(icon_path):
            btn.setIcon(QIcon(icon_path))
            btn.setIconSize(size)
        else:
            btn.setText("←")
        btn.setFixedSize(size)
        btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: white; }"
        )
        return btn

    def _make_text_button(self, text, font_size=14):
        btn = QPushButton(text)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFont(QFont("Segoe UI", font_size))
        btn.setStyleSheet(
            "QPushButton { background: transparent; color: #00A8E8; border: none; }"
        )
        return btn


if __name__ == "__main__":
    app    = QApplication(sys.argv)
    window = LoginScreen()
    window.show()
    sys.exit(app.exec_())