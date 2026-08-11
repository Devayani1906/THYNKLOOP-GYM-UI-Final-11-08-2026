import os
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QScrollArea, QFrame, QGraphicsDropShadowEffect, QScroller, QGridLayout
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QThread, pyqtSignal, QPoint
from PyQt5.QtGui import QFont, QColor
from firebase_auth import get_workout_history, get_user_stats, get_latest_workout_config


class FetchWorker(QThread):
    done = pyqtSignal(list, dict, dict)
    error = pyqtSignal(str)

    def __init__(self, user):
        super().__init__()
        self.user = user

    def run(self):
        try:
            user_id = self.user.get('localId') or self.user.get('uid', '')
            id_token = self.user.get('idToken', '')
            workouts = get_workout_history(user_id, id_token, limit=20)
            stats = get_user_stats(user_id, id_token)
            config = get_latest_workout_config(user_id, id_token)
            self.done.emit(workouts or [], stats or {}, config or {})
        except Exception as e:
            self.error.emit(str(e))


class StartConfigWorker(QThread):
    done = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, user):
        super().__init__()
        self.user = user

    def run(self):
        try:
            user_id = self.user.get('localId') or self.user.get('uid', '')
            id_token = self.user.get('idToken', '')
            config = get_latest_workout_config(user_id, id_token)
            if config:
                self.done.emit(config)
            else:
                self.error.emit("No workout configuration found.")
        except Exception as e:
            self.error.emit(str(e))


class ProfileSidebar(QWidget):
    def __init__(self, parent, user):
        super().__init__(parent)
        self.user = user
        self.sidebar_width = 440
        self.latest_config = {}

        self.setGeometry(parent.width(), 0, self.sidebar_width, parent.height())
        self.setStyleSheet("background-color: #001a26;")

        self._build_ui()
        self._build_overlay(parent)

        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(300)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)

        self.raise_()
        self.show()
        self._slide_in()

        if self.user:
            self._fetch_data()
        else:
            self._show_guest()

    # ─────────────────────── UI ───────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(64)
        header.setStyleSheet("background:#002433; border-bottom: 2px solid #00A8E8;")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(20, 0, 16, 0)

        title = QLabel("My Profile")
        title.setFont(QFont('Segoe UI', 17, QFont.Bold))
        title.setStyleSheet("color:#00A8E8; background:transparent;")

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(34, 34)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFont(QFont('Segoe UI', 13, QFont.Bold))
        close_btn.setStyleSheet("""
            QPushButton { background:rgba(0,168,232,0.15); color:#00A8E8;
                          border:1px solid #00A8E8; border-radius:17px; }
            QPushButton:hover { background:rgba(0,168,232,0.35); }
        """)
        close_btn.clicked.connect(self.slide_out)

        h_lay.addWidget(title)
        h_lay.addStretch()
        h_lay.addWidget(close_btn)
        root.addWidget(header)

        # ── User strip ──────────────────────────────────────────
        strip = QWidget()
        strip.setStyleSheet("background:#002030;")
        strip_lay = QHBoxLayout(strip)
        strip_lay.setContentsMargins(20, 12, 20, 12)
        strip_lay.setSpacing(14)

        avatar = QLabel("👤")
        avatar.setFont(QFont('Segoe UI', 28))
        avatar.setFixedSize(52, 52)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet("""
            background:rgba(0,168,232,0.15); border-radius:26px;
            border:1px solid rgba(0,168,232,0.4); color:white;
        """)

        info = QVBoxLayout()
        info.setSpacing(2)
        uname = self.user.get('username', 'User') if self.user else 'Guest'
        email = self.user.get('email', '') if self.user else ''

        name_lbl = QLabel(uname)
        name_lbl.setFont(QFont('Segoe UI', 14, QFont.Bold))
        name_lbl.setStyleSheet("color:#FFF; background:transparent;")

        email_lbl = QLabel(email)
        email_lbl.setFont(QFont('Segoe UI', 10))
        email_lbl.setStyleSheet("color:rgba(255,255,255,0.5); background:transparent;")

        info.addWidget(name_lbl)
        if email:
            info.addWidget(email_lbl)

        strip_lay.addWidget(avatar)
        strip_lay.addLayout(info)
        strip_lay.addStretch()
        root.addWidget(strip)

        # ── Stats bar ───────────────────────────────────────────
        self.stats_bar = QWidget()
        self.stats_bar.setFixedHeight(72)
        self.stats_bar.setStyleSheet("background:#001e2e; border-bottom:1px solid rgba(0,168,232,0.15);")
        self.stats_layout = QHBoxLayout(self.stats_bar)
        self.stats_layout.setContentsMargins(8, 6, 8, 6)
        self.stats_layout.setSpacing(0)
        root.addWidget(self.stats_bar)

        # ── Active workout ──────────────────────────────────────
        active_sec = QLabel("  Active Workout")
        active_sec.setFixedHeight(32)
        active_sec.setFont(QFont('Segoe UI', 10, QFont.Bold))
        active_sec.setStyleSheet("color:rgba(255,255,255,0.8); background:#001620; letter-spacing:1px;")
        root.addWidget(active_sec)

        self.active_workout = QWidget()
        self.active_workout.setStyleSheet("background:#001620; border-bottom:1px solid rgba(0,168,232,0.15);")
        active_lay = QVBoxLayout(self.active_workout)
        active_lay.setContentsMargins(18, 8, 18, 12)
        active_lay.setSpacing(10)

        self.config_grid = QGridLayout()
        self.config_grid.setContentsMargins(0, 0, 0, 0)
        self.config_grid.setHorizontalSpacing(28)
        self.config_grid.setVerticalSpacing(9)
        self.config_labels = {}
        fields = [
            ("trainingMode", "Mode"),
            ("repsPerSet", "Reps/Set"),
            ("weight", "Weight"),
            ("numberOfSets", "Sets"),
            ("workoutTime", "Time"),
            ("upSet", "Up Set"),
            ("downSet", "Down Set"),
            ("status", "Status"),
        ]
        for index, (key, label) in enumerate(fields):
            value_lbl = QLabel(f"{label}: -")
            value_lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
            value_lbl.setStyleSheet("color:#FFF; background:transparent;")
            value_lbl.setWordWrap(True)
            self.config_labels[key] = value_lbl
            self.config_grid.addWidget(value_lbl, index // 2, index % 2)

        self.start_workout_btn = QPushButton("Start Workout")
        self.start_workout_btn.setFixedSize(170, 36)
        self.start_workout_btn.setCursor(Qt.PointingHandCursor)
        self.start_workout_btn.setFont(QFont('Segoe UI', 11, QFont.Bold))
        self.start_workout_btn.setStyleSheet("""
            QPushButton { background:#00A8E8; color:#002030; border:none; border-radius:8px; }
            QPushButton:hover { background:#00BFFF; }
            QPushButton:disabled { background:rgba(0,168,232,0.25); color:rgba(255,255,255,0.35); }
        """)
        self.start_workout_btn.setEnabled(False)
        self.start_workout_btn.clicked.connect(self._start_latest_workout)

        active_lay.addLayout(self.config_grid)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self.start_workout_btn)
        btn_row.addStretch()
        active_lay.addLayout(btn_row)
        root.addWidget(self.active_workout)

        # ── Section label ───────────────────────────────────────
        sec = QLabel("  Workout History")
        sec.setFixedHeight(32)
        sec.setFont(QFont('Segoe UI', 10, QFont.Bold))
        sec.setStyleSheet("color:rgba(255,255,255,0.45); background:#001620; letter-spacing:1px;")
        root.addWidget(sec)

        # ── Scroll area ─────────────────────────────────────────
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("""
            QScrollArea { border:none; background:#001016; }
            QScrollBar:vertical { background:#001620; width:5px; border-radius:2px; }
            QScrollBar::handle:vertical { background:#00A8E8; border-radius:2px; min-height:25px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)

        self.list_widget = QWidget()
        self.list_widget.setStyleSheet("background:#001016;")
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(12, 10, 12, 12)
        self.list_layout.setSpacing(10)

        self.loading_lbl = QLabel("  ⏳  Loading workout history...")
        self.loading_lbl.setFont(QFont('Segoe UI', 12))
        self.loading_lbl.setStyleSheet("color:rgba(255,255,255,0.45); background:transparent; padding:20px;")
        self.loading_lbl.setAlignment(Qt.AlignCenter)
        self.list_layout.addWidget(self.loading_lbl)
        self.list_layout.addStretch()
        
        self.scroll.setWidget(self.list_widget)
        # Enable touch/finger scroll on Raspberry Pi touchscreen
        self.scroll.viewport().setAttribute(Qt.WA_AcceptTouchEvents, True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        QScroller.grabGesture(self.scroll.viewport(), QScroller.TouchGesture)
        QScroller.grabGesture(self.scroll.viewport(), QScroller.LeftMouseButtonGesture)
        root.addWidget(self.scroll)

    def _build_overlay(self, parent):
        self.overlay = QWidget(parent)
        self.overlay.setGeometry(0, 0, parent.width(), parent.height())
        self.overlay.setStyleSheet("background:rgba(0,0,0,0.5);")
        self.overlay.mousePressEvent = lambda e: self.slide_out()
        self.overlay.show()
        self.overlay.stackUnder(self)

    # ─────────────────────── Animations ──────────────────────────

    def _slide_in(self):
        pw = self.parent().width()
        self.anim.setStartValue(QPoint(pw, 0))
        self.anim.setEndValue(QPoint(pw - self.sidebar_width, 0))
        self.anim.start()

    def slide_out(self):
        pw = self.parent().width()
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(QPoint(pw, 0))
        self.anim.finished.connect(self._destroy)
        self.anim.start()

    def _destroy(self):
        self.overlay.deleteLater()
        self.deleteLater()

    # ─────────────────────── Data ─────────────────────────────────

    def _fetch_data(self):
        self.worker = FetchWorker(self.user)
        self.worker.done.connect(self._on_data_loaded)
        self.worker.error.connect(self._on_fetch_error)
        self.worker.start()

    def _on_data_loaded(self, workouts, stats, config):
        self.loading_lbl.hide()
        self._populate_stats(stats)
        self.latest_config = config or {}
        self._populate_active_workout(self.latest_config)
        if workouts:
            for i, w in enumerate(workouts):
                self.list_layout.insertWidget(i, self._build_workout_card(w))
        else:
            msg = QLabel("No workouts yet.\nStart training to see your history!")
            msg.setFont(QFont('Segoe UI', 12))
            msg.setStyleSheet("color:rgba(255,255,255,0.4); background:transparent; padding:20px;")
            msg.setAlignment(Qt.AlignCenter)
            msg.setWordWrap(True)
            self.list_layout.insertWidget(0, msg)

    def _on_fetch_error(self, msg):
        self.loading_lbl.setText(f"⚠️  {msg}")
        self._populate_active_workout({})

    def _show_guest(self):
        self.loading_lbl.setText("🔒  Login to view your workout history.")
        self._populate_active_workout({})

    # ─────────────────────── Stats bar ───────────────────────────

    def _populate_stats(self, stats):
        total_dur = int(stats.get('total_duration_mins', 0))
        items = [
            ("🏋", str(stats.get('total_workouts', 0)), "Workouts"),
            ("🔁", str(stats.get('total_reps', 0)), "Total Reps"),
            ("⏱", self._fmt_duration_mins(total_dur * 60), "Total Time"),
        ]
        for icon, val, lbl in items:
            self.stats_layout.addWidget(self._stat_chip(icon, val, lbl))

    def _stat_chip(self, icon, value, label):
        chip = QWidget()
        chip.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(chip)
        lay.setContentsMargins(6, 2, 6, 2)
        lay.setSpacing(1)

        top = QLabel(f"{icon}  {value}")
        top.setFont(QFont('Segoe UI', 13, QFont.Bold))
        top.setStyleSheet("color:#00A8E8; background:transparent;")
        top.setAlignment(Qt.AlignCenter)

        bot = QLabel(label)
        bot.setFont(QFont('Segoe UI', 8))
        bot.setStyleSheet("color:rgba(255,255,255,0.45); background:transparent;")
        bot.setAlignment(Qt.AlignCenter)

        lay.addWidget(top)
        lay.addWidget(bot)
        return chip

    # ─────────────────────── Active workout ──────────────────────

    def _populate_active_workout(self, config):
        values = {
            "trainingMode": self._display_value(config.get("trainingMode")),
            "weight": self._format_weight(config.get("weight")),
            "workoutTime": self._format_time(config.get("workoutTime")),
            "repsPerSet": self._display_value(config.get("repsPerSet")),
            "numberOfSets": self._display_value(config.get("numberOfSets")),
            "upSet": self._format_enabled(config.get("upSet")),
            "downSet": self._format_enabled(config.get("downSet")),
            "status": self._display_value(config.get("status")),
        }
        labels = {
            "trainingMode": "Mode",
            "weight": "Weight",
            "workoutTime": "Time",
            "repsPerSet": "Reps/Set",
            "numberOfSets": "Sets",
            "upSet": "Up Set",
            "downSet": "Down Set",
            "status": "Status",
        }
        for key, label in labels.items():
            self.config_labels[key].setText(f"{label}: {values[key]}")
        self.start_workout_btn.setEnabled(bool(config))

    def _start_latest_workout(self):
        if not self.user:
            return
        self.start_workout_btn.setEnabled(False)
        self.start_workout_btn.setText("Loading...")
        self.start_worker = StartConfigWorker(self.user)
        self.start_worker.done.connect(self._open_latest_workout)
        self.start_worker.error.connect(self._on_start_error)
        self.start_worker.start()

    def _open_latest_workout(self, config):
        self.start_workout_btn.setText("Start Workout")
        self.start_workout_btn.setEnabled(True)
        self.latest_config = config or {}
        self._populate_active_workout(self.latest_config)

        mode_name = self._display_value(config.get("trainingMode"), "Standard")
        weight = self._to_int(config.get("weight"), 50)
        time_duration = self._to_int(config.get("workoutTime"), 40)
        reps = self._to_int(config.get("repsPerSet"), 8)
        num_sets = self._to_int(config.get("numberOfSets"), 3)
        up_enabled = self._is_enabled(config.get("upSet"))
        down_enabled = self._is_enabled(config.get("downSet"))
        set_type = "up" if up_enabled else "down"

        parent = self.parent()
        if hasattr(parent, "start_workout"):
            parent.start_workout(
                mode_name=mode_name,
                weight=weight,
                time_duration=time_duration,
                set_type=set_type,
                reps=reps,
                weight_range=5,
                num_sets=num_sets,
                up_set_enabled=up_enabled,
                down_set_enabled=down_enabled,
            )
            self.slide_out()

    def _on_start_error(self, msg):
        self.start_workout_btn.setText("Start Workout")
        self.start_workout_btn.setEnabled(bool(self.latest_config))
        self.loading_lbl.show()
        self.loading_lbl.setText(f"⚠️  {msg}")

    def _display_value(self, value, default="-"):
        if value is None or value == "":
            return default
        return str(value)

    def _format_weight(self, value):
        if value is None or value == "":
            return "-"
        text = str(value)
        return text if "kg" in text.lower() else f"{text} kg"

    def _format_time(self, value):
        if value is None or value == "":
            return "-"
        text = str(value)
        return text if "min" in text.lower() else f"{text} mins"

    def _format_enabled(self, value):
        return "Enabled" if self._is_enabled(value) else "Disabled"

    def _is_enabled(self, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value != 0
        return str(value).strip().lower() in ("enabled", "enable", "true", "yes", "1", "on")

    def _to_int(self, value, default):
        try:
            if isinstance(value, (int, float)):
                return int(value)
            digits = "".join(ch if ch.isdigit() else " " for ch in str(value))
            parts = digits.split()
            return int(parts[0]) if parts else default
        except Exception:
            return default

    # ─────────────────────── Workout card ────────────────────────

    def _build_workout_card(self, w):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #002030;
                border-radius: 14px;
                border: 1px solid rgba(0,168,232,0.18);
            }
        """)

        # drop shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 80))
        card.setGraphicsEffect(shadow)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(8)

        # ── Row 1: mode name + status badge ─────────────────────
        top = QHBoxLayout()
        top.setSpacing(8)

        mode_lbl = QLabel(f"🏃  {w.get('mode', 'Standard')} Training")
        mode_lbl.setFont(QFont('Segoe UI', 12, QFont.Bold))
        mode_lbl.setStyleSheet("color:#FFF; background:transparent;")

        status = w.get('status', 'completed')
        if status == "completed":
            badge_color, badge_text = "#00C853", "✓  Done"
        else:
            badge_color, badge_text = "#FF5252", "✗  Stopped"

        badge = QLabel(badge_text)
        badge.setFont(QFont('Segoe UI', 8, QFont.Bold))
        badge.setStyleSheet(f"""
            color:{badge_color}; background:transparent;
            border:1px solid {badge_color}; border-radius:8px; padding:2px 8px;
        """)

        top.addWidget(mode_lbl)
        top.addStretch()
        top.addWidget(badge)
        lay.addLayout(top)

        # ── Row 2: date + set type pill ──────────────────────────
        row2 = QHBoxLayout()
        row2.setSpacing(8)

        date_lbl = QLabel(f"🗓  {w.get('date', 'Unknown')}")
        date_lbl.setFont(QFont('Segoe UI', 9))
        date_lbl.setStyleSheet("color:rgba(255,255,255,0.45); background:transparent;")

        # ✅ Set type pill (Up Set / Down Set)
        set_type = w.get('set_type', 'down')
        pill_text = "↑ Up Set" if set_type == 'up' else "↓ Down Set"
        pill_color = "#00A8E8" if set_type == 'up' else "#7C4DFF"

        pill = QLabel(pill_text)
        pill.setFont(QFont('Segoe UI', 8, QFont.Bold))
        pill.setStyleSheet(f"""
            color:{pill_color}; background:rgba(0,0,0,0.25);
            border:1px solid {pill_color}; border-radius:8px; padding:2px 8px;
        """)

        row2.addWidget(date_lbl)
        row2.addStretch()
        row2.addWidget(pill)
        lay.addLayout(row2)

        # ── Divider ──────────────────────────────────────────────
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)
        line.setStyleSheet("background:rgba(0,168,232,0.12); border:none;")
        lay.addWidget(line)

        # ── Row 3: stat chips ────────────────────────────────────
        # ✅ Duration: remaining time = time NOT used = how early they finished
        total_secs = int(w.get('time_duration_mins', 0)) * 60
        elapsed = int(w.get('total_duration_seconds', 0))
        remaining = int(w.get('remaining_time', 0))

        # Show elapsed if available, else fall back to total - remaining
        display_dur = elapsed if elapsed > 0 else max(0, total_secs - remaining)

        metrics = [
            ("⚖️", f"{w.get('initial_weight', '?')} kg", "Weight"),
            ("🔁", str(w.get('total_reps', 0)),             "Reps"),
            ("📦", f"{w.get('sets_completed', '?')}/{w.get('total_sets', '?')}",  "Sets"),
            ("⏱", self._fmt_duration(display_dur),           "Duration"),
        ]

        stats_row = QHBoxLayout()
        stats_row.setSpacing(4)
        for icon, val, lbl in metrics:
            stats_row.addWidget(self._metric_chip(icon, val, lbl))
        lay.addLayout(stats_row)

        return card

    def _metric_chip(self, icon, value, label):
        chip = QWidget()
        chip.setStyleSheet("background:rgba(0,168,232,0.07); border-radius:8px;")
        lay = QVBoxLayout(chip)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)

        val_lbl = QLabel(f"{icon} {value}")
        val_lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
        val_lbl.setStyleSheet("color:#00A8E8; background:transparent;")
        val_lbl.setAlignment(Qt.AlignCenter)

        lbl_lbl = QLabel(label)
        lbl_lbl.setFont(QFont('Segoe UI', 8))
        lbl_lbl.setStyleSheet("color:rgba(255,255,255,0.4); background:transparent;")
        lbl_lbl.setAlignment(Qt.AlignCenter)

        lay.addWidget(val_lbl)
        lay.addWidget(lbl_lbl)
        return chip

    # ─────────────────────── Helpers ─────────────────────────────

    def _fmt_duration(self, total_secs):
        """Format seconds as Xm Ys — shows seconds when under 1 min"""
        total_secs = int(total_secs or 0)
        if total_secs <= 0:
            return "0s"
        m, s = divmod(total_secs, 60)
        if m == 0:
            return f"{s}s"
        if s == 0:
            return f"{m}m"
        return f"{m}m {s}s"

    def _fmt_duration_mins(self, total_secs):
        """For stats bar — compact format"""
        m = int(total_secs or 0) // 60
        return f"{m}m" if m > 0 else "< 1m"
