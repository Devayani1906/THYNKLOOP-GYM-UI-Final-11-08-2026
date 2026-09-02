import os

# Force PyQt to use X11/XCB instead of Wayland.
# This is more stable for Raspberry Pi touchscreen + PyQt images/icons.
os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ.setdefault("DISPLAY", ":0")
os.environ.pop("WAYLAND_DISPLAY", None)


import sys
import importlib.util

from PyQt5.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PyQt5.QtCore import Qt

from rfid_login import cleanup_rfid
from rfid_service import RFIDService


class AppManager(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Thynkloop Gym")
        self.setStyleSheet("background-color: #001016;")

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.pages    = {}
        self.user     = None
        self.last_uid = None

        self.load_initial_pages()
        self.show_page("home")

        # RFID Background Service
        self.rfid_service = RFIDService()
        self.rfid_service.userDetected.connect(self.on_rfid_user)
        self.rfid_service.start()

    # ── Initial page load ─────────────────────────────────────────────────────
    def load_initial_pages(self):
        from main import HomeScreen
        self.add_page("home", HomeScreen(self, user=self.user))

    # ── Page management ───────────────────────────────────────────────────────
    def add_page(self, page_name, page_widget):
        self.pages[page_name] = page_widget
        self.stacked_widget.addWidget(page_widget)
        print(f"[INFO] Page '{page_name}' added to stack")

    def show_page(self, page_name, **kwargs):
        if page_name in {"elastic", "eccentric", "training_session"} and page_name in self.pages:
            self.remove_page(page_name)

        if page_name not in self.pages:
            self.create_page(page_name, **kwargs)

        page = self.pages[page_name]

        if hasattr(page, "set_user"):
            page.set_user(self.user)

        if hasattr(page, "timer"):
            try:
                page.timer.start(1000)
            except Exception:
                pass

        self.stacked_widget.setCurrentWidget(page)
        print(f"[INFO] Switched to page: {page_name}")

    # ── Explicit, cache-proof loader for EccentricTraining ─────────────────────
    def _load_eccentric_training_class(self):
        """
        Load EccentricTraining directly from the eccentric_training.py file
        that sits next to app.py. This bypasses sys.path resolution order
        and any stale __pycache__ bytecode, guaranteeing app.py always uses
        the exact same implementation you get when running:

            python eccentric_training.py
        """
        module_dir = os.path.dirname(os.path.abspath(__file__))
        module_path = os.path.join(module_dir, "eccentric_training.py")

        spec = importlib.util.spec_from_file_location("eccentric_training", module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        return module.EccentricTraining

    # ── Explicit, cache-proof loader for EccentricTrainingSession ──────────────
    def _load_eccentric_session_class(self):
        """
        Load EccentricTrainingSession directly from eccentric_session.py,
        the same way _load_eccentric_training_class() loads the config
        page. Keeps the actual Eccentric workout-session page decoupled
        from stale bytecode / import ordering, and guarantees app.py
        always uses the latest eccentric_session.py source.
        """
        module_dir = os.path.dirname(os.path.abspath(__file__))
        module_path = os.path.join(module_dir, "eccentric_session.py")

        spec = importlib.util.spec_from_file_location("eccentric_session", module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        return module.EccentricTrainingSession

    def _load_elastic_training_class(self):
        module_dir = os.path.dirname(os.path.abspath(__file__))
        module_path = os.path.join(module_dir, "elastic_training.py")

        spec = importlib.util.spec_from_file_location("elastic_training", module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        return module.ElasticTraining

    def _load_elastic_session_class(self):
        module_dir = os.path.dirname(os.path.abspath(__file__))
        module_path = os.path.join(module_dir, "elastic_session.py")

        spec = importlib.util.spec_from_file_location("elastic_session", module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        return module.ElasticTrainingSession

    def create_page(self, page_name, **kwargs):
        if page_name == "home":
            from main import HomeScreen
            self.add_page("home", HomeScreen(self, user=self.user))

        elif page_name == "dashboard":
            from selection_mode import SelectionMode
            self.add_page(
                "dashboard",
                SelectionMode(
                    app_manager=self,
                    mode_name=kwargs.get("mode_name", "Standard"),
                    user=self.user,
                )
            )

        elif page_name == "training":
            from training_mode import TrainingMode
            self.add_page("training", TrainingMode(self, user=self.user))

        elif page_name == "selection":
            from selection_mode import SelectionMode
            self.add_page(
                "selection",
                SelectionMode(
                    app_manager=self,
                    mode_name=kwargs.get("mode_name", "Standard"),
                    user=self.user,
                )
            )

        elif page_name == "eccentric":
            EccentricTraining = self._load_eccentric_training_class()
            self.add_page(
                "eccentric",
                EccentricTraining(
                    app_manager=self,
                    user=self.user,
                    mode_name="Eccentric",
                )
            )

        elif page_name == "elastic":
            ElasticTraining = self._load_elastic_training_class()
            self.add_page(
                "elastic",
                ElasticTraining(
                    app_manager=self,
                    user=self.user,
                    mode_name="Elastic",
                )
            )

        elif page_name == "training_session":
            mode = kwargs.get("mode_name", "Standard")
            current_user = kwargs.get("user", self.user)

            if mode == "Eccentric":
                EccentricTrainingSession = self._load_eccentric_session_class()
                self.add_page(
                    "training_session",
                    EccentricTrainingSession(
                        app_manager   = self,
                        user          = current_user,
                        mode_name     = mode,
                        weight        = kwargs.get("weight",        15),
                        time_duration = kwargs.get("time_duration", 5),
                        reps          = kwargs.get("reps",          8),
                        num_sets      = kwargs.get("num_sets",      3),
                    )
                )
            elif mode == "Elastic":
                ElasticTrainingSession = self._load_elastic_session_class()
                self.add_page(
                    "training_session",
                    ElasticTrainingSession(
                        app_manager=self,
                        user=current_user,
                        mode_name=mode,
                        start_weight=kwargs.get("weight", 5),
                        end_weight=kwargs.get("end_weight", kwargs.get("weight", 5)),
                        interval_size_mm=kwargs.get("interval_size_mm", 500.0),
                        total_stages=kwargs.get("total_stages", max(1, kwargs.get("num_sets", 1))),
                        time_duration=kwargs.get("time_duration", 5),
                        reps=kwargs.get("reps", 10),
                    )
                )
            else:
                from standard_training import StandardTraining
                self.add_page(
                    "training_session",
                    StandardTraining(
                        app_manager   = self,
                        user          = current_user,
                        mode_name     = mode,
                        weight        = kwargs.get("weight",        50),
                        time_duration = kwargs.get("time_duration", 40),
                        set_type      = kwargs.get("set_type",      "down"),
                        reps          = kwargs.get("reps",          8),
                        weight_range  = kwargs.get("weight_range",  5),
                        num_sets      = kwargs.get("num_sets",      3),
                        up_set_enabled   = kwargs.get("up_set_enabled",   None),
                        down_set_enabled = kwargs.get("down_set_enabled", None),
                    )
                )

        elif page_name == "login":
            from login_screen import LoginScreen
            self.add_page("login", LoginScreen(self))

        elif page_name == "forgot_password":
            from login_screen import ForgotPasswordScreen
            self.add_page("forgot_password", ForgotPasswordScreen(self))

    def remove_page(self, page_name):
        if page_name not in self.pages:
            return

        page = self.pages[page_name]

        # Stop any timer the page may have
        for timer_name in [
            "timer", "training_timer", "clock_timer", "_clock_timer",
            "uart_timer", "feedback_timer", "_poll_timer",
        ]:
            if hasattr(page, timer_name):
                try:
                    t = getattr(page, timer_name)
                    if t.isActive():
                        t.stop()
                except Exception:
                    pass

        self.stacked_widget.removeWidget(page)
        page.setParent(None)
        page.deleteLater()
        del self.pages[page_name]

        print(f"[INFO] Page '{page_name}' removed")

    def refresh_all_pages_user(self):
        for page in self.pages.values():
            if hasattr(page, "set_user"):
                page.set_user(self.user)

    # ── idToken refresh ───────────────────────────────────────────────────────
    def _ensure_id_token(self):
        """
        QR sessions arrive without an idToken. Try to get one silently
        using a cached refresh_token. Falls back to "" so downstream
        writes fail gracefully instead of crashing.
        """
        if not self.user:
            return
        if self.user.get("idToken"):
            return

        try:
            from firebase_auth import re_auth_silent
            new_token = re_auth_silent(
                self.user.get("uid", ""),
                self.user.get("email", ""),
            )
            if new_token:
                self.user["idToken"] = new_token
                self.refresh_all_pages_user()
                print("[AppManager] idToken refreshed silently")
        except (ImportError, Exception):
            self.user.setdefault("idToken", "")



    def on_rfid_user(self, user):
        """
        Called whenever RFIDService detects a valid user.
        """
        uid = str(user.get("uid", "")).strip()
        if uid == self.last_uid:
            print("[RFID] Same card ignored")
            return
        self.last_uid = uid
        self.user = user
        
        print(f"[RFID] Welcome {user.get('username') or user.get('name')}")

        # Ensure Firebase idToken is available
        self._ensure_id_token()

        # Update all loaded pages with the new user
        self.refresh_all_pages_user()

        # Navigate to home
        self.go_home()
    # ── Login success (QR + manual) ───────────────────────────────────────────
    def on_login_success(self, user: dict):
        """
        Called after every successful login (QR scan OR manual form).
        Goes to Welcome (home) page first — user clicks START to reach
        the training selection screen.

        Flow: Login → Welcome Page → START → Standard Training Selection
        """
        self.user     = user
        self.last_uid = str(user.get("uid", "")).strip()

        print(f"[INFO] User logged in: {user.get('username') or user.get('name')}")

        self._ensure_id_token()
        self.refresh_all_pages_user()
        self.go_home()

    def logout(self):
        print(f"[INFO] Logging out {self.user.get('username') if self.user else 'guest user'}")

        # Close profile sidebar safely before removing pages
        if hasattr(self, "profile_sidebar") and self.profile_sidebar is not None:
            try:
                self.profile_sidebar.slide_out()
            except Exception:
                try:
                    self.profile_sidebar.deleteLater()
                except Exception:
                    pass
            self.profile_sidebar = None

        self.user = None
        self.last_uid = None

        for page_name in list(self.pages.keys()):
            try:
                self.remove_page(page_name)
            except Exception as e:
                print(f"[LOGOUT ERROR] Failed removing {page_name}:", e)

        self.show_page("home")

    # ── Navigation helpers ────────────────────────────────────────────────────
    def go_home(self):
        if "home" in self.pages:
            self.remove_page("home")
        self.show_page("home")

    def go_dashboard(self):
        """Post-login landing — SelectionMode (Standard by default)."""
        if "dashboard" in self.pages:
            self.remove_page("dashboard")
        self.show_page("dashboard", mode_name="Standard")

    def go_training(self):
        for stale_name in ["training_session", "elastic", "eccentric", "selection"]:
            if stale_name in self.pages:
                self.remove_page(stale_name)
        if "training" in self.pages:
            self.remove_page("training")
        self.show_page("training")

    def go_selection(self, mode_name="Standard"):
        """
        Called by SelectionMode tab buttons — rebuilds the page fresh
        each time so the correct mode_name is always used.

        NOTE: "Eccentric" and "Elastic" no longer route through here —
        they each have their own dedicated landing page.
        """
        if "selection" in self.pages:
            self.remove_page("selection")
        self.show_page("selection", mode_name=mode_name)

    def go_eccentric(self):
        """
        Direct navigation to the Eccentric landing page, backed by
        eccentric_training.py -> EccentricTraining.
        """
        for stale_name in ["training_session", "elastic", "eccentric"]:
            if stale_name in self.pages:
                self.remove_page(stale_name)
        self.show_page("eccentric")

    def go_elastic(self):
        """Direct navigation to the Elastic landing page."""
        for stale_name in ["training_session", "elastic", "eccentric"]:
            if stale_name in self.pages:
                self.remove_page(stale_name)
        self.show_page("elastic")

    def go_login(self):
        if "login" in self.pages:
            self.remove_page("login")
        self.show_page("login")

    def go_history(self):
        """Placeholder — add your history page here when ready."""
        print("[INFO] go_history() called — page not yet implemented")

    def go_profile(self):
        print("[INFO] Opening profile sidebar...")

        try:
            if hasattr(self, "profile_sidebar") and self.profile_sidebar is not None:
                try:
                    self.profile_sidebar.slide_out()
                except Exception:
                    pass
                self.profile_sidebar = None

            from profile_sidebar import ProfileSidebar
            self.profile_sidebar = ProfileSidebar(self, self.user)

        except Exception as e:
            print("[PROFILE ERROR]", e)

    def start_workout(
        self,
        mode_name,
        weight,
        time_duration,
        set_type,
        reps,
        weight_range,
        num_sets,
        up_set_enabled=None,
        down_set_enabled=None,
    ):
        if "training_session" in self.pages:
            self.remove_page("training_session")

        self.show_page(
            "training_session",
            mode_name     = mode_name,
            weight        = weight,
            time_duration = time_duration,
            set_type      = set_type,
            reps          = reps,
            weight_range  = weight_range,
            num_sets      = num_sets,
            up_set_enabled   = up_set_enabled,
            down_set_enabled = down_set_enabled,
            user          = self.user,
        )

    # ── Key handling ──────────────────────────────────────────────────────────
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.showNormal()
        elif event.key() == Qt.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        try:
            self.rfid_service.stop()
        except Exception:
            pass

        try:
            cleanup_rfid()
        except Exception:
            pass

        event.accept()


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)

    manager = AppManager()
    manager.showFullScreen()

    sys.exit(app.exec_())