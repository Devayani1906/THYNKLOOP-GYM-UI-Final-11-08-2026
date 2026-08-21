import sys
import os
from hardware_interface_eccentric import EccentricHardware
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGraphicsBlurEffect
)
from PyQt5.QtGui import QIcon, QFont, QPixmap, QMovie
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime
from firebase_auth import save_workout


class EccentricTrainingSession(QWidget):
    """Dedicated Eccentric workout-session page.

    Reached only after the user presses Start on the Eccentric
    configuration page (eccentric_training.py -> EccentricTraining).
    Structurally mirrors StandardTraining (top bar, cards, running
    timer, Stop / Save & Exit overlay), but deliberately does NOT
    implement any rep/set calculation, hardware polling, or Up/Down
    Set / increasing-weight workout logic yet — only the session
    structure and navigation, per the current Eccentric spec.

    Kept as a fully separate class/file from StandardTraining so
    Standard's workout flow is untouched and Eccentric's logic stays
    independent.
    """

    # Allowed manual weight adjustment range (kg) for the +/- controls.
    WEIGHT_MIN = 15
    WEIGHT_MAX = 50

    def __init__(self, app_manager=None, user=None, mode_name="Eccentric",
                 weight=15, time_duration=5, reps=8, num_sets=3):
        super().__init__()

        self.hardware = EccentricHardware()
        self.hardware.on_data = self.on_hardware_data
        self.hardware.on_rep = self.on_hardware_rep
        self.hardware.on_set_complete = self.on_hardware_set_complete

        self.uart_timer = QTimer(self)
        self.uart_timer.timeout.connect(self.hardware.read_uart_data)
        self.uart_timer.start(100)

        self.feedback_timer = QTimer(self)
        self.feedback_timer.timeout.connect(self.hardware.send_feedback_request)
        self.feedback_timer.start(200)

        self.mode_name = mode_name
        self.initial_weight = weight
        self.weight = weight
        self.time_duration = time_duration
        self.reps_per_set = reps
        self.total_sets = num_sets


        self.hardware.configure(
            self.weight,
            self.reps_per_set,
            self.total_sets
        )

        self.app_manager = app_manager
        self.user = user
        self.assets_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'home')

        self.mode_name = mode_name
        self.initial_weight = weight
        self.weight = weight
        self.time_duration = time_duration
        self.reps_per_set = reps
        self.total_sets = num_sets

        self.total_seconds = time_duration * 60
        self.remaining_seconds = self.total_seconds
        self.session_complete = False
        self._already_saved = False
        self.workout_start_time = datetime.now()

        print(f"[INFO] User: {user.get('email')}" if user else "[WARNING] No user - Eccentric session won't be saved")

        self.setWindowTitle(f'Thynkloop - {mode_name} Training')

        self._setup_background()
        self._setup_ui()
        self._place_background_layers()
        self._create_stop_overlay()

        self.training_timer = QTimer(self)
        self.training_timer.timeout.connect(self._tick)
        self.training_timer.start(1000)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

    
    def on_hardware_data(self, length, speed, force):
        print(
        f"📡 Length={length} mm | "
        f"Speed={speed} mm/s | "
        f"Force={force} N"
    )
   

    def on_hardware_rep(self, rep_count):
        self.rep_display.setText(f"{rep_count}/{self.reps_per_set}")
        self.rep_status.setText("Rep complete")

    def on_hardware_set_complete(self, workout_complete):
        if workout_complete:
            self._complete_session("Workout Complete!")
        else:
            current_set = self.hardware.current_set

            self.rep_display.setText(f"0/{self.reps_per_set}")
            self.rep_status.setText("Next set")

            self.set_display.setText(
                f"{current_set}/{self.total_sets}"
            )
            self.set_status.setText("Eccentric")

            # Weight remains fixed for every set
            self.weight_label.setText(f"{self.weight} kg")
        

    # ─────────────────────────── Setup ────────────────────────────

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

    def _place_background_layers(self):
        for label in (getattr(self, 'ellipse_top', None), getattr(self, 'ellipse_bottom', None)):
            if label is not None:
                label.lower()
                label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def _setup_ui(self):
        main = QVBoxLayout()
        main.setContentsMargins(50, 30, 50, 30)
        main.setSpacing(0)
        main.addLayout(self._build_top_bar())
        main.addSpacing(15)

        title = QLabel(f"{self.mode_name} Training")
        title.setFont(QFont('Segoe UI', 30, QFont.Bold))
        title.setStyleSheet("color:#FFF; background:transparent;")
        title.setAlignment(Qt.AlignCenter)
        main.addWidget(title)
        main.addSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(15)
        row.addStretch()
        row.addWidget(self._build_reps_card())
        row.addWidget(self._build_sets_card())
        row.addWidget(self._build_weight_card())
        row.addWidget(self._build_return_weight_card())
        row.addStretch()
        main.addLayout(row)
        main.addSpacing(5)
        main.addLayout(self._build_gif())
        main.addSpacing(30)
        main.addLayout(self._build_timer_display())
        main.addStretch()
        main.addLayout(self._build_controls())
        main.addSpacing(25)
        self.setLayout(main)

    def _build_top_bar(self):
        bar = QHBoxLayout()
        sz = QSize(40, 40)
        back = self._icon_btn('arrow button.svg', sz)
        back.clicked.connect(self.go_back)
        self.time_label = QLabel()
        self.time_label.setFont(QFont('Segoe UI', 12))
        self.time_label.setStyleSheet("color:#FFF; background:transparent;")
        bar.addWidget(back)
        bar.addSpacing(20)
        bar.addWidget(self.time_label)
        bar.addStretch()
        for icon, cb in [('Home icon.svg', self.go_home),
                         ('sound icon.svg', None),
                         ('profile default icon.svg', self._open_profile)]:
            btn = self._icon_btn(icon, sz)
            if cb:
                btn.clicked.connect(lambda checked=False, callback=cb: callback())
            bar.addWidget(btn)
        return bar

    def _build_gif(self):
        self.gif_label = QLabel()
        self.gif_label.setAlignment(Qt.AlignCenter)
        self.gif_label.setFixedSize(260, 234)
        self.gif_label.setStyleSheet("background:transparent;")
        self.movie = None
        for f in ['running_man1.gif', 'running_man.gif']:
            path = os.path.join(self.assets_path, f)
            if os.path.exists(path):
                m = QMovie(path)
                if m.isValid():
                    m.setScaledSize(QSize(260, 234))
                    self.gif_label.setMovie(m)
                    m.start()
                    self.movie = m
                    break
        if not self.movie:
            self.gif_label.setText("ECCENTRIC")
            self.gif_label.setFont(QFont('Segoe UI', 22, QFont.Bold))
            self.gif_label.setStyleSheet("color:#00A8E8; background:transparent;")
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.gif_label)
        row.addStretch()
        return row

    def _build_timer_display(self):
        self.timer_display = QLabel(self._fmt(self.remaining_seconds))
        self.timer_display.setFont(QFont('Segoe UI', 58, QFont.Bold))
        self.timer_display.setStyleSheet("color:#00A8E8; background:transparent;")
        self.timer_display.setAlignment(Qt.AlignCenter)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.timer_display)
        row.addStretch()
        return row

    def _build_controls(self):
        row = QHBoxLayout()
        row.setSpacing(30)
        self.btn_pause = self._ctrl_btn("Pause", outline=True)
        self.btn_pause.clicked.connect(self.toggle_pause)
        self.btn_stop = self._ctrl_btn("Stop")
        self.btn_stop.clicked.connect(self._show_stop_overlay)
        row.addStretch()
        row.addWidget(self.btn_pause)
        row.addWidget(self.btn_stop)
        row.addStretch()
        return row

    # ─────────────────────── Card builders ────────────────────────
    # Reps/Sets are shown as the configured session values — no
    # rep-by-rep or set-by-set advancement logic yet.

    def _card(self, title_text, display_text, status_text):
        card = QWidget()
        card.setFixedSize(155, 100)
        card.setStyleSheet("QWidget{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:15px;}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(0)
        for text, font_size, alpha in [(title_text, 9, 1.0), (display_text, 28, 1.0), (status_text, 7, 0.85)]:
            lbl = QLabel(text)
            lbl.setFont(QFont('Segoe UI', font_size, QFont.Bold if font_size > 10 else QFont.Normal))
            lbl.setStyleSheet(f"color:rgba(255,255,255,{alpha});background:transparent;")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setWordWrap(True)
            lay.addWidget(lbl)
        labels = card.findChildren(QLabel)
        return card, labels[1], labels[2]

    def _build_reps_card(self):
        card, self.rep_display, self.rep_status = self._card(
            "Reps", f"0/{self.reps_per_set}", "Session config")
        return card

    def _build_sets_card(self):
        card, self.set_display, self.set_status = self._card(
            "Sets", f"1/{self.total_sets}", "Eccentric")
        return card

    def _build_weight_card(self):
        card = QWidget()
        card.setFixedSize(155, 100)
        card.setStyleSheet("QWidget{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:15px;}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(1)
        for text, sz in [("Weight", 9), ("🏋", 18)]:
            lbl = QLabel(text)
            lbl.setFont(QFont('Segoe UI', sz, QFont.Bold))
            lbl.setStyleSheet("color:#FFF;background:transparent;")
            lbl.setAlignment(Qt.AlignCenter)
            lay.addWidget(lbl)

        # Active session: weight is read-only display only. The +/-
        # adjustment controls belong to the pre-Start configuration
        # screen (EccentricTraining) and must not appear here.
        self.weight_label = QLabel(f"{self.weight} kg")
        self.weight_label.setFont(QFont('Segoe UI', 16, QFont.Bold))
        self.weight_label.setStyleSheet("color:#FFF;background:transparent;")
        self.weight_label.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.weight_label)

        return card

    

    def _build_return_weight_card(self):
        return_weight = self.weight * 2

        card = QWidget()
        card.setFixedSize(155, 100)
        card.setStyleSheet(
            "QWidget{"
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:1,"
            "stop:0 #007399,stop:1 #00A8E8);"
            "border-radius:15px;"
            "}"
        )

        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(1)

        for text, sz in [("Return Weight", 9), ("↩", 18)]:
            lbl = QLabel(text)
            lbl.setFont(QFont('Segoe UI', sz, QFont.Bold))
            lbl.setStyleSheet("color:#FFF;background:transparent;")
            lbl.setAlignment(Qt.AlignCenter)
            lay.addWidget(lbl)

        self.return_weight_label = QLabel(f"{return_weight:.1f} kg")
        self.return_weight_label.setFont(QFont('Segoe UI', 16, QFont.Bold))
        self.return_weight_label.setStyleSheet(
            "color:#FFF;background:transparent;"
        )
        self.return_weight_label.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.return_weight_label)

        return card



    # ─────────────────────── Button helpers ───────────────────────

    def _icon_btn(self, name, size):
        btn = QPushButton()
        btn.setFixedSize(size)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet("background:transparent;border:none;")
        for ext in [name, name.replace('.svg', '.png'), name.replace('.svg', '.jpg')]:
            path = os.path.join(self.assets_path, ext)
            if os.path.exists(path):
                btn.setIcon(QIcon(path))
                btn.setIconSize(size)
                return btn
        fallback = {'arrow button.svg': '←', 'Home icon.svg': '🏠',
                    'sound icon.svg': '🔊', 'profile default icon.svg': '👤'}
        btn.setText(fallback.get(name, '?'))
        btn.setFont(QFont('Segoe UI', 16))
        btn.setStyleSheet("QPushButton{color:#FFF;background:rgba(0,168,232,0.3);border-radius:20px;border:2px solid rgba(0,168,232,0.5);}QPushButton:hover{background:rgba(0,168,232,0.5);}")
        return btn

    def _ctrl_btn(self, text, outline=False):
        btn = QPushButton(text)
        btn.setFixedSize(170, 55)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFont(QFont('Segoe UI', 14, QFont.Bold))
        if outline:
            btn.setStyleSheet("QPushButton{background:rgba(0,168,232,0.2);color:#00A8E8;border:2px solid #00A8E8;border-radius:15px;}QPushButton:hover{background:rgba(0,168,232,0.3);}")
        else:
            btn.setStyleSheet("QPushButton{background:#00A8E8;color:#000;border:none;border-radius:15px;}QPushButton:hover{background:#0096D1;}")
        return btn

    # ────────────────────── Stop overlay ──────────────────────────

    def _create_stop_overlay(self):
        self.stop_overlay = QWidget(self)
        self.stop_overlay.setStyleSheet("background:rgba(0,0,0,0.85);")
        self.stop_overlay.hide()

        outer = QVBoxLayout(self.stop_overlay)
        outer.setAlignment(Qt.AlignCenter)

        card = QWidget()
        card.setFixedSize(580, 320)
        card.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:20px;")

        lay = QVBoxLayout(card)
        lay.setContentsMargins(35, 28, 35, 22)

        title = QLabel("You're about to stop the session.")
        title.setFont(QFont('Segoe UI', 18, QFont.Bold))
        title.setStyleSheet("color:#FFF;background:transparent;")
        title.setAlignment(Qt.AlignCenter)

        msg = QLabel("Your progress will be saved automatically.\nAre you sure you want to end this session?")
        msg.setFont(QFont('Segoe UI', 13))
        msg.setStyleSheet("color:rgba(255,255,255,0.9);background:transparent;")
        msg.setAlignment(Qt.AlignCenter)
        msg.setWordWrap(True)

        btns = QHBoxLayout()
        btns.setSpacing(20)
        btns.setContentsMargins(0, 18, 0, 0)

        resume = QPushButton("▶  Resume Training")
        resume.setFixedSize(220, 55)
        resume.setFont(QFont('Segoe UI', 13, QFont.Bold))
        resume.setCursor(Qt.PointingHandCursor)
        resume.setStyleSheet("QPushButton{background:rgba(255,255,255,0.95);color:#007399;border:none;border-radius:12px;}QPushButton:hover{background:#FFF;}")
        resume.clicked.connect(self._resume_from_overlay)

        save_exit = QPushButton("💾  Save & Exit")
        save_exit.setFixedSize(220, 55)
        save_exit.setFont(QFont('Segoe UI', 13, QFont.Bold))
        save_exit.setCursor(Qt.PointingHandCursor)
        save_exit.setStyleSheet("QPushButton{background:rgba(255,68,68,0.9);color:#FFF;border:none;border-radius:12px;}QPushButton:hover{background:rgba(221,51,51,0.95);}")
        save_exit.clicked.connect(self._confirm_stop)

        btns.addWidget(resume)
        btns.addWidget(save_exit)
        lay.addWidget(title)
        lay.addSpacing(8)
        lay.addWidget(msg)
        lay.addStretch()
        lay.addLayout(btns)
        outer.addWidget(card)

    def _show_stop_overlay(self):
        self._pause_all_timers()
        self.stop_overlay.setGeometry(0, 0, self.width(), self.height())
        self.stop_overlay.show()
        self.stop_overlay.raise_()

    def _resume_from_overlay(self):
        self.stop_overlay.hide()
        self._resume_all_timers()

    def _confirm_stop(self):
        self.stop_overlay.hide()
        self.session_complete = True
        self._stop_all_timers()

        # Reset hardware to 5 kg before exiting
        self.hardware.stop_and_reset()


        self._save_session(status="stopped", stopped_early=True)
        self.go_back()

    # ─────────────────────── Timer helpers ────────────────────────

    def _pause_all_timers(self):
        self.training_timer.stop()
        if self.movie:
            self.movie.setPaused(True)

    def _resume_all_timers(self):
        self.training_timer.start(1000)
        if self.movie:
            self.movie.setPaused(False)

    def _stop_all_timers(self):
        for t in [
            'training_timer',
            'clock_timer',
            'uart_timer',
            'feedback_timer'
        ]:
            if hasattr(self, t):
                getattr(self, t).stop()

        if self.movie:
            self.movie.stop()

    # ──────────────────────── Core logic ──────────────────────────
    # No rep/set advancement or hardware polling yet — just a running
    # countdown for the configured session length.

    def _tick(self):
        if self.session_complete or self.remaining_seconds <= 0:
            return
        self.remaining_seconds -= 1
        self.timer_display.setText(self._fmt(self.remaining_seconds))
        if self.remaining_seconds <= 300:
            self.timer_display.setStyleSheet("color:#FF6B6B;background:transparent;")
        if self.remaining_seconds == 0:
            self._complete_session("Time's Up!")

    def _update_clock(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("h:mm ap, d MMM yyyy"))

    def _fmt(self, seconds):
        h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
        return f"{h:02d}:{m:02d}:{s:02d}"

    def toggle_pause(self):
        if self.training_timer.isActive():
            self._pause_all_timers()
            self.btn_pause.setText("Resume")
        else:
            self._resume_all_timers()
            self.btn_pause.setText("Pause")

    def _complete_session(self, message):
        self.session_complete = True
        self._stop_all_timers()
        for lbl in [self.rep_status, self.set_status]:
            lbl.setText(message if lbl == self.rep_status else "Complete!")
            lbl.setStyleSheet("color:#00FF88;background:transparent;font-weight:bold;")
        self.timer_display.setStyleSheet("color:#00FF88;background:transparent;")
        self.btn_pause.setEnabled(False)
        print(f"[INFO] {message}")
        self._save_session(status="completed", stopped_early=False)

    # ───────────────────────── Firebase ───────────────────────────

    def _save_session(self, status="completed", stopped_early=False):
        """Reuses the same save_workout Firebase helper StandardTraining
        uses — no duplicate save architecture. Since full set-execution
        logic isn't implemented yet, this saves the session configuration
        and elapsed time rather than per-set progress."""
        if not self.user:
            print("[WARNING] No user - Eccentric session not saved")
            return
        if self._already_saved:
            print("[WARNING] Duplicate save blocked")
            return
        self._already_saved = True

        try:
            elapsed = int((datetime.now() - self.workout_start_time).total_seconds())

            data = {
                "date": self.workout_start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "mode": self.mode_name,
                "initial_weight": self.initial_weight,
                "final_weight": self.weight,
                "time_duration_mins": self.time_duration,
                "reps_per_set": self.reps_per_set,
                "total_sets": self.total_sets,
                "total_duration_seconds": elapsed,
                "remaining_time": self.remaining_seconds,
                "status": status,
                "stopped_early": stopped_early,
                "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            # Support both manual login (localId) and QR login (uid),
            # same as StandardTraining._save_workout.
            user_id = self.user.get("localId") or self.user.get("uid", "")
            id_token = self.user.get("idToken", "")

            if not user_id:
                print("[WARNING] No user ID found - Eccentric session not saved")
                return

            ok = save_workout(user_id, data, id_token)
            print("[FIREBASE] ✅ Saved!" if ok else "[FIREBASE] ❌ Failed")

        except Exception as e:
            print(f"[ERROR] Eccentric save failed: {e}")

    # ──────────────────────── Qt events ───────────────────────────

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        ew, eh = int(w * 1.5), int(h * 0.7)
        self.ellipse_top.resize(ew, eh)
        self.ellipse_top.move(-int(w * 0.25), -int(eh * 0.4))
        self.ellipse_bottom.resize(ew, eh)
        self.ellipse_bottom.move(-int(w * 0.25), h - int(eh * 0.6))
        self.ellipse_bottom.lower()
        self.ellipse_top.lower()
        self.ellipse_bottom.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.ellipse_top.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        if hasattr(self, 'stop_overlay'):
            self.stop_overlay.setGeometry(0, 0, w, h)

    # ─────────────────────── Navigation ───────────────────────────

    def go_back(self):
        """Per spec: after Stop / Save & Exit, an Eccentric session
        returns to the Training Mode chooser (not the Eccentric config
        page), since it was reached directly via Start."""
        self._stop_all_timers()
        if self.app_manager:
            self.app_manager.go_training()
        else:
            self.close()

    def go_home(self):
        self._stop_all_timers()
        if self.app_manager:
            self.app_manager.go_home()
        else:
            self.close()

    def _open_profile(self):
        print("[ECCENTRIC SESSION] Profile icon clicked")

        if self.app_manager and hasattr(self.app_manager, "go_profile"):
            try:
                self.app_manager.go_profile()
                return
            except Exception as exc:
                print(f"[PROFILE ERROR] app_manager navigation failed: {exc}")

        try:
            from profile_sidebar import ProfileSidebar
            self.profile_sidebar = ProfileSidebar(self, self.user)
            if hasattr(self.profile_sidebar, "raise_"):
                self.profile_sidebar.raise_()
            if hasattr(self.profile_sidebar, "show"):
                self.profile_sidebar.show()
        except Exception as exc:
            print(f"[PROFILE ERROR] Unable to open profile page: {exc}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = EccentricTrainingSession(mode_name="Eccentric", weight=15, time_duration=1,
                                       reps=8, num_sets=3)
    window.show()
    sys.exit(app.exec_())