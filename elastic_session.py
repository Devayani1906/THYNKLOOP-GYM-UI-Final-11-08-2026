import os
import sys
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGraphicsBlurEffect
)
from PyQt5.QtGui import QIcon, QFont, QPixmap, QMovie
from PyQt5.QtCore import QSize, Qt, QTimer, QDateTime
from hardware_interface_elastic import HardwareInterfaceElastic


class ElasticTrainingSession(QWidget):
    """Elastic workout session based on the Eccentric session architecture."""

    def __init__(self, app_manager=None, user=None, mode_name='Elastic',
                 start_weight=5, end_weight=5, interval_size_mm=500.0,
                 total_stages=1, time_duration=5, reps=10):
        super().__init__()
        self.app_manager = app_manager
        self.user = user

        self.mode_name = mode_name
        self.start_weight = float(start_weight)
        self.end_weight = float(end_weight)
        self.current_weight = self.start_weight
        self.interval_size_mm = float(interval_size_mm)
        self.total_stages = max(1, int(total_stages))
        self.current_stage = 1
        self.reps_per_set = max(1, int(reps))
        self.current_rep = 0

        # Elastic hardware interface
        self.hardware = HardwareInterfaceElastic()

        # Hardware callbacks
        self.hardware.on_length_changed = self.update_hardware_length
        self.hardware.on_weight_changed = self.update_hardware_weight
        self.hardware.on_rep_changed = self.update_hardware_rep

        # Configure Elastic hardware with session settings
        self.hardware.configure_elastic(
            self.start_weight,
            self.total_stages
        )

        self.total_seconds = max(1, int(time_duration) * 60)
        self.remaining_seconds = self.total_seconds
        self.workout_complete = False
        self._already_saved = False
        self.workout_start_time = datetime.now()

        self.setWindowTitle(f'Thynkloop - {mode_name} Training')
        self.setStyleSheet("background-color: #001016;")

        self.assets_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'home')
        self._setup_background()
        self._setup_ui()
        self._place_background_layers()
        self._create_stop_overlay()


        # Hardware UART polling
        self.uart_timer = QTimer(self)
        self.uart_timer.timeout.connect(
            self.hardware.read_uart_data
        )
        self.uart_timer.start(50)

        # Hardware feedback request
        self.feedback_timer = QTimer(self)
        self.feedback_timer.timeout.connect(
            self.hardware.send_feedback_request
        )
        self.feedback_timer.start(200)

        self.training_timer = QTimer(self)
        self.training_timer.timeout.connect(self._tick)
        self.training_timer.start(1000)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

        self._update_stats()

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

        row = QHBoxLayout(); row.setSpacing(15)
        row.addStretch(); row.addWidget(self._build_stat_card("REPS", "0")); row.addWidget(self._build_stat_card("START WEIGHT", f"{self.start_weight} kg")); row.addWidget(self._build_stat_card("CURRENT WEIGHT", f"{self.current_weight:.0f} kg")); row.addWidget(self._build_stat_card("END WEIGHT", f"{self.end_weight} kg"));  row.addStretch()
        main.addLayout(row)
        main.addSpacing(18)

        self.stage_box = QWidget();
        self.stage_box.setFixedWidth(500)
        self.stage_box.setFixedHeight(52)
        self.stage_box.setStyleSheet("QWidget { background: rgba(255,255,255,0.05); border: 1px solid rgba(0,168,232,0.65); border-radius: 14px; }")
        stage_layout = QHBoxLayout(self.stage_box)
        stage_layout.setContentsMargins(0, 0, 0, 0)
        self.stage_label = QLabel("Stage 1 / 1")
        self.stage_label.setFont(QFont('Segoe UI', 18, QFont.Bold))
        self.stage_label.setStyleSheet("color:#EAFBFF; background:transparent;")
        self.stage_label.setAlignment(Qt.AlignCenter)
        stage_layout.addWidget(self.stage_label)
        main.addWidget(self.stage_box, alignment=Qt.AlignCenter)
        main.addSpacing(12)

        main.addLayout(self._build_gif())
        main.addSpacing(30)
        main.addLayout(self._build_timer_display())
        main.addStretch()
        main.addLayout(self._build_controls())
        main.addSpacing(25)
        self.setLayout(main)

    def _build_top_bar(self):
        bar = QHBoxLayout(); sz = QSize(40, 40)
        back = self._icon_btn('arrow button.svg', sz); back.clicked.connect(self.go_back)
        self.time_label = QLabel(); self.time_label.setFont(QFont('Segoe UI', 12)); self.time_label.setStyleSheet("color:#FFF; background:transparent;")
        bar.addWidget(back); bar.addSpacing(20); bar.addWidget(self.time_label); bar.addStretch()
        for icon, cb in [('Home icon.svg', self.go_home), ('sound icon.svg', None), ('profile default icon.svg', self._open_profile)]:
            btn = self._icon_btn(icon, sz)
            if cb:
                btn.clicked.connect(lambda checked=False, callback=cb: callback())
            bar.addWidget(btn)
        return bar

    def _build_gif(self):
        self.gif_label = QLabel(); self.gif_label.setAlignment(Qt.AlignCenter); self.gif_label.setFixedSize(260, 234); self.gif_label.setStyleSheet("background:transparent;")
        self.movie = None
        for f in ['running_man1.gif', 'running_man.gif']:
            path = os.path.join(self.assets_path, f)
            if os.path.exists(path):
                m = QMovie(path)
                if m.isValid():
                    m.setScaledSize(QSize(260, 234)); self.gif_label.setMovie(m); m.start(); self.movie = m; break
        if not self.movie:
            self.gif_label.setText("ELASTIC")
            self.gif_label.setFont(QFont('Segoe UI', 22, QFont.Bold)); self.gif_label.setStyleSheet("color:#00A8E8; background:transparent;")
        row = QHBoxLayout(); row.addStretch(); row.addWidget(self.gif_label); row.addStretch(); return row

    def _build_timer_display(self):
        self.timer_display = QLabel(self._fmt(self.remaining_seconds)); self.timer_display.setFont(QFont('Segoe UI', 58, QFont.Bold)); self.timer_display.setStyleSheet("color:#00A8E8; background:transparent;"); self.timer_display.setAlignment(Qt.AlignCenter)
        row = QHBoxLayout(); row.addStretch(); row.addWidget(self.timer_display); row.addStretch(); return row

    def _build_controls(self):
        row = QHBoxLayout(); row.setSpacing(30)
        self.btn_pause = self._ctrl_btn("Pause", outline=True); self.btn_pause.clicked.connect(self.toggle_pause)
        self.btn_stop = self._ctrl_btn("Stop"); self.btn_stop.clicked.connect(self._show_stop_overlay)
        row.addStretch(); row.addWidget(self.btn_pause); row.addWidget(self.btn_stop); row.addStretch(); return row

    def _build_stat_card(self, title_text, display_text):
        card = QWidget(); card.setFixedSize(170, 120); card.setStyleSheet("QWidget{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:15px;}")
        lay = QVBoxLayout(card); lay.setContentsMargins(10, 7, 10, 7); lay.setSpacing(0)
        for text, font_size, alpha in [(title_text, 10, 1.0), (display_text, 20, 1.0)]:
            lbl = QLabel(text); lbl.setFont(QFont('Segoe UI', font_size, QFont.Bold if font_size > 10 else QFont.Normal)); lbl.setStyleSheet(f"color:rgba(255,255,255,{alpha});background:transparent;"); lbl.setAlignment(Qt.AlignCenter); lay.addWidget(lbl)
        labels = card.findChildren(QLabel)
        if title_text == "REPS": self.rep_display = labels[1]
        elif title_text == "START WEIGHT": self.start_weight_display = labels[1]
        elif title_text == "CURRENT WEIGHT": self.current_weight_display = labels[1]
        elif title_text == "END WEIGHT": self.end_weight_display = labels[1]
        return card

    def _icon_btn(self, name, size):
        btn = QPushButton(); btn.setFixedSize(size); btn.setCursor(Qt.PointingHandCursor); btn.setStyleSheet("background:transparent;border:none;")
        for ext in [name, name.replace('.svg', '.png'), name.replace('.svg', '.jpg')]:
            path = os.path.join(self.assets_path, ext)
            if os.path.exists(path):
                btn.setIcon(QIcon(path)); btn.setIconSize(size); return btn
        fallback = {'arrow button.svg': '←', 'Home icon.svg': '🏠', 'sound icon.svg': '🔊', 'profile default icon.svg': '👤'}
        btn.setText(fallback.get(name, '?')); btn.setFont(QFont('Segoe UI', 16)); btn.setStyleSheet("QPushButton{color:#FFF;background:rgba(0,168,232,0.3);border-radius:20px;border:2px solid rgba(0,168,232,0.5);}QPushButton:hover{background:rgba(0,168,232,0.5);}")
        return btn

    def _ctrl_btn(self, text, outline=False):
        btn = QPushButton(text); btn.setFixedSize(170, 55); btn.setCursor(Qt.PointingHandCursor); btn.setFont(QFont('Segoe UI', 14, QFont.Bold))
        if outline:
            btn.setStyleSheet("QPushButton{background:rgba(0,168,232,0.2);color:#00A8E8;border:2px solid #00A8E8;border-radius:15px;}QPushButton:hover{background:rgba(0,168,232,0.3);}")
        else:
            btn.setStyleSheet("QPushButton{background:#00A8E8;color:#000;border:none;border-radius:15px;}QPushButton:hover{background:#0096D1;}")
        return btn

    def _create_stop_overlay(self):
        self.stop_overlay = QWidget(self); self.stop_overlay.setStyleSheet("background:rgba(0,0,0,0.85);"); self.stop_overlay.hide()
        outer = QVBoxLayout(self.stop_overlay); outer.setAlignment(Qt.AlignCenter)
        card = QWidget(); card.setFixedSize(580, 320); card.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:20px;")
        lay = QVBoxLayout(card); lay.setContentsMargins(35, 28, 35, 22)
        title = QLabel("You're about to stop the session."); title.setFont(QFont('Segoe UI', 18, QFont.Bold)); title.setStyleSheet("color:#FFF;background:transparent;"); title.setAlignment(Qt.AlignCenter)
        msg = QLabel("Your progress will be saved automatically.\nAre you sure you want to end this session?"); msg.setFont(QFont('Segoe UI', 13)); msg.setStyleSheet("color:rgba(255,255,255,0.9);background:transparent;"); msg.setAlignment(Qt.AlignCenter); msg.setWordWrap(True)
        btns = QHBoxLayout(); btns.setSpacing(20); btns.setContentsMargins(0, 18, 0, 0)
        resume = QPushButton("▶  Resume Training"); resume.setFixedSize(220, 55); resume.setFont(QFont('Segoe UI', 13, QFont.Bold)); resume.setCursor(Qt.PointingHandCursor); resume.setStyleSheet("QPushButton{background:rgba(255,255,255,0.95);color:#007399;border:none;border-radius:12px;}QPushButton:hover{background:#FFF;}"); resume.clicked.connect(self._resume_from_overlay)
        save_exit = QPushButton("💾  Save & Exit"); save_exit.setFixedSize(220, 55); save_exit.setFont(QFont('Segoe UI', 13, QFont.Bold)); save_exit.setCursor(Qt.PointingHandCursor); save_exit.setStyleSheet("QPushButton{background:rgba(255,68,68,0.9);color:#FFF;border:none;border-radius:12px;}QPushButton:hover{background:rgba(221,51,51,0.95);}"); save_exit.clicked.connect(self._confirm_stop)
        btns.addWidget(resume); btns.addWidget(save_exit); lay.addWidget(title); lay.addSpacing(8); lay.addWidget(msg); lay.addStretch(); lay.addLayout(btns); outer.addWidget(card)

    def _show_stop_overlay(self):
        self._pause_all_timers(); self.stop_overlay.setGeometry(0, 0, self.width(), self.height()); self.stop_overlay.show(); self.stop_overlay.raise_()

    def _resume_from_overlay(self):
        self.stop_overlay.hide(); self._resume_all_timers()

    def _confirm_stop(self):
        self.stop_overlay.hide()
        self.workout_complete = True

        if hasattr(self, 'hardware') and self.hardware:
            self.hardware.stop_elastic()

        self._stop_all_timers()
        self.go_back()

    def _pause_all_timers(self):
        self.training_timer.stop();
        for t in ['clock_timer']:
            if hasattr(self, t): getattr(self, t).stop()

    def _resume_all_timers(self):
        self.training_timer.start(1000)
        for t, ms in [('clock_timer', 1000)]:
            if hasattr(self, t): getattr(self, t).start(ms)

    def _stop_all_timers(self):
        for t in [
            'training_timer',
            'clock_timer',
            'uart_timer',
            'feedback_timer'
        ]:
            if hasattr(self, t):
                getattr(self, t).stop()

        if hasattr(self, 'hardware') and self.hardware:
            self.hardware.close()

    def _tick(self):
        if self.workout_complete or self.remaining_seconds <= 0: return
        self.remaining_seconds -= 1; self.timer_display.setText(self._fmt(self.remaining_seconds))
        if self.remaining_seconds <= 0: self._complete_workout()

    def _update_clock(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("h:mm ap, d MMM yyyy"))

    def _fmt(self, seconds):
        h, rem = divmod(seconds, 3600); m, s = divmod(rem, 60); return f"{h:02d}:{m:02d}:{s:02d}"

    def _update_stats(self):
        self.rep_display.setText(str(self.current_rep))
        self.start_weight_display.setText(f"{self.start_weight} kg")
        self.current_weight_display.setText(f"{self.current_weight:.0f} kg")
        self.end_weight_display.setText(f"{self.end_weight} kg")
        if hasattr(self, 'stage_label'):
            self.stage_label.setText(f"Stage {self.current_stage} / {self.total_stages}")


        # previous method ends here


    # HARDWARE CALLBACKS

    def update_hardware_length(self, length):
        pass


    def update_hardware_weight(self, weight, stage, length):
        self.current_weight = weight
        self.current_stage = stage

        self.current_weight_display.setText(
            f"{weight:.0f} kg"
        )

        self.stage_label.setText(
            f"Stage {stage} / {self.total_stages}"
        )


    def update_hardware_rep(self, reps):
        self.current_rep = reps

        self.rep_display.setText(
            str(reps)
        )


    def _update_stats(self):
        ...

    def _advance_stage(self):
        if self.current_stage >= self.total_stages:
            self._complete_workout(); return
        self.current_stage += 1
        if self.total_stages > 1:
            progress = (self.current_stage - 1) / max(1, self.total_stages - 1)
            self.current_weight = self.start_weight + (self.end_weight - self.start_weight) * progress
        else:
            self.current_weight = self.start_weight
        self.current_rep = 0
        self._update_stats()

    def _increment_rep(self):
        if self.workout_complete: return
        self.current_rep += 1; self.rep_display.setText(str(self.current_rep))
        if self.current_rep >= self.reps_per_set: self._advance_stage()

    def _complete_workout(self):
        self.workout_complete = True; self._stop_all_timers(); self.btn_pause.setEnabled(False); self.btn_stop.setEnabled(False); self.timer_display.setText("00:00:00")

    def toggle_pause(self):
        if self.training_timer.isActive():
            self._pause_all_timers(); self.btn_pause.setText("Resume")
        else:
            self._resume_all_timers(); self.btn_pause.setText("Pause")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height(); ew, eh = int(w * 1.5), int(h * 0.7)
        self.ellipse_top.resize(ew, eh); self.ellipse_top.move(-int(w * 0.25), -int(eh * 0.4)); self.ellipse_bottom.resize(ew, eh); self.ellipse_bottom.move(-int(w * 0.25), h - int(eh * 0.6)); self.ellipse_bottom.lower(); self.ellipse_top.lower()
        if hasattr(self, 'stop_overlay'): self.stop_overlay.setGeometry(0, 0, w, h)

    def go_home(self):
        self._stop_all_timers()
        if self.app_manager:
            self.app_manager.go_home()
        else:
            self.close()

    def _open_profile(self):
        if self.app_manager and hasattr(self.app_manager, 'go_profile'):
            self.app_manager.go_profile()

    def go_back(self):
        self._stop_all_timers()
        if self.app_manager:
            try:
                self.app_manager.go_training(); return
            except Exception:
                pass
        self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ElasticTrainingSession(mode_name='Elastic', start_weight=5, end_weight=5, interval_size_mm=500.0, total_stages=1, time_duration=5, reps=10)
    window.show(); sys.exit(app.exec_())
