#!/usr/bin/env python3
"""Simple Hardware Test UI - Minimal version for testing UART integration"""
import os

# Force PyQt to use X11/XCB instead of Wayland.
# This is more stable for Raspberry Pi touchscreen + PyQt images/icons.
os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ.setdefault("DISPLAY", ":0")
os.environ.pop("WAYLAND_DISPLAY", None)
import sys
import serial
import serial.tools.list_ports
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                            QLabel, QPushButton, QSlider, QRadioButton, QStackedWidget)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont


class HardwareInterface:
    """Manages UART communication and rep detection"""
    
    def __init__(self):
        self.serial_port = None
        self.pull_length = 0
        self.pull_speed = 0
        self.real_time_force = 0
        self.rep_count = 0
        self.rep_high_reached = False
        self.current_weight = 50
        self.weight_change = 5
        self.set_type = "down"
        self.reps_per_set = 8
        self.current_set = 1
        self.total_sets = 3
        self.on_data_update = None
        self.on_rep_counted = None
        self.on_set_complete = None
        self.on_weight_adjusted = None
        self.init_serial_port()
        
    def init_serial_port(self):
        ports = list(serial.tools.list_ports.comports())
        selected_port = None
        for p in ports:
            if 'USB' in p.device or 'ACM' in p.device:
                selected_port = p.device
                break
        if not selected_port and len(ports) > 0:
            selected_port = ports[0].device
        
        if selected_port:
            try:
                self.serial_port = serial.Serial(selected_port, 115200, timeout=1)
                print(f"✅ Connected to {selected_port}")
            except Exception as e:
                print(f"❌ Error: {e}")
        else:
            print("⚠️ No serial ports found")
    
    def read_uart_data(self):
        if not self.serial_port or not self.serial_port.is_open:
            print(f"[DEBUG] Port Open: {self.serial_port.is_open if self.serial_port else False}")
            return
        try:
            print("[DEBUG] Checking in_waiting...")
            print(f"[DEBUG] Bytes waiting: {self.serial_port.in_waiting}")
            if self.serial_port.in_waiting >= 11:
                print("[DEBUG] Before read()")
                packet = self.serial_port.read(11)
                print("[DEBUG] After read()")
                if len(packet) == 11 and packet[0] == 0x02 and packet[10] == 0x03:
                    raw_pull_length = int.from_bytes(packet[2:4], byteorder='little')
                    raw_pull_speed = int.from_bytes(packet[4:6], byteorder='little')
                    self.real_time_force = int.from_bytes(packet[6:8], byteorder='little')
                    
                    signed_pull_length = raw_pull_length if raw_pull_length < 32768 else raw_pull_length - 65536
                    signed_pull_speed = raw_pull_speed if raw_pull_speed < 32768 else raw_pull_speed - 65536
                    
                    if signed_pull_length >= 0 and signed_pull_speed >= 0:
                        self.pull_length = signed_pull_length
                        self.pull_speed = signed_pull_speed
                        if self.on_data_update:
                            self.on_data_update({
                                'pull_length': self.pull_length,
                                'pull_speed': self.pull_speed,
                                'force': self.real_time_force
                            })
                        self.process_rep_detection()
        except Exception as e:
            print(f"❌ UART error: {e}")
            print(f"[DEBUG] Port Open After Error: {self.serial_port.is_open}")
            print(f"[DEBUG] Port Name: {self.serial_port.port}")
    
    def process_rep_detection(self):
        """Rep detection: 500mm → 300mm = 1 rep"""
        if self.rep_high_reached:
            if self.pull_length <= 300:
                self.rep_high_reached = False
                self.rep_count += 1
                print(f"🏋️ REP #{self.rep_count} (Set {self.current_set}/{self.total_sets})")
                if self.on_rep_counted:
                    self.on_rep_counted(self.rep_count)
                
                # Check if set is complete
                if self.rep_count >= self.reps_per_set:
                    self.handle_set_complete()
        else:
            if self.pull_length >= 500:
                self.rep_high_reached = True
    
    def handle_set_complete(self):
        """Called when a set is completed"""
        print(f"✅ SET {self.current_set} COMPLETE! ({self.rep_count} reps at {self.current_weight}kg)")
        
        # Move to next set
        self.current_set += 1
        self.rep_count = 0
        
        # Check if all sets are done
        if self.current_set > self.total_sets:
            print("🎉 WORKOUT COMPLETE!")
            if self.on_set_complete:
                self.on_set_complete(True)  # All sets done
            return
        
        # Adjust weight for next set
        if self.set_type == "up":
            new_weight = min(120, self.current_weight + self.weight_change)
        else:
            new_weight = max(5, self.current_weight - self.weight_change)
        
        delta = new_weight - self.current_weight
        self.current_weight = new_weight
        
        print(f"⚙️ Next set: {self.current_weight}kg ({delta:+d}kg)")
        
        if self.on_weight_adjusted:
            self.on_weight_adjusted(new_weight, delta)
        
        if self.on_set_complete:
            self.on_set_complete(False)  # More sets remaining
        
        self.send_motor_command()
    
    def send_motor_command(self):
        if not self.serial_port or not self.serial_port.is_open:
            return
        concentric_force = int(self.current_weight * 9.8)
        eccentric_force = int(concentric_force / 2)
        try:
            packet = bytearray([0x02, 0x0B])
            packet.extend(concentric_force.to_bytes(2, 'little'))
            packet.extend(eccentric_force.to_bytes(2, 'little'))
            packet.extend([0, 0, 0, 255])
            packet.append(sum(packet[0:10]) % 256)
            packet.append(0x03)
            self.serial_port.write(packet)
            print(f"📤 Motor: {concentric_force}N / {eccentric_force}N")
        except Exception as e:
            print(f"❌ Motor error: {e}")
    
    def send_feedback_request(self):
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(bytes([0x02, 0x0C, 0x0E, 0x03]))
            except:
                pass
    
    def reset_workout(self):
        self.rep_count = 0
        self.current_set = 1
        self.rep_high_reached = False
    
    def close(self):
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()


class SettingsScreen(QWidget):
    def __init__(self, hardware, start_callback):
        super().__init__()
        self.hardware = hardware
        self.start_callback = start_callback
        self.weight = 50
        self.time_mins = 5
        self.set_type = "down"
        self.weight_change = 5
        self.reps_per_set = 8
        self.num_sets = 3
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        title = QLabel("Hardware Test - Settings")
        title.setFont(QFont('Arial', 32, QFont.Bold))
        title.setStyleSheet("color: #00A8E8;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        layout.addSpacing(20)
        
        # Weight slider
        layout.addWidget(self.create_slider("Weight", "kg", 5, 120, 50, lambda v, u, l: self.set_value('weight', v, u, l)))
        
        # Time slider
        layout.addWidget(self.create_slider("Time", "mins", 1, 60, 5, lambda v, u, l: self.set_value('time_mins', v, u, l)))
        
        # Set Type radio buttons
        set_layout = QHBoxLayout()
        set_type_label = QLabel("Set Type:")
        set_type_label.setStyleSheet("color: white; font-size: 14px;")
        set_layout.addWidget(set_type_label)
        self.up_radio = QRadioButton("Up Set")
        self.up_radio.setStyleSheet("color: white; font-size: 14px;")
        self.down_radio = QRadioButton("Down Set")
        self.down_radio.setStyleSheet("color: white; font-size: 14px;")
        self.down_radio.setChecked(True)
        self.up_radio.toggled.connect(lambda: setattr(self, 'set_type', "up" if self.up_radio.isChecked() else "down"))
        set_layout.addWidget(self.up_radio)
        set_layout.addWidget(self.down_radio)
        set_layout.addStretch()
        layout.addLayout(set_layout)
        
        # Weight Change slider
        layout.addWidget(self.create_slider("Weight Change", "kg", 1, 50, 5, lambda v, u, l: self.set_value('weight_change', v, u, l)))
        
        # Reps per Set slider
        layout.addWidget(self.create_slider("Reps per Set", "reps", 1, 20, 8, lambda v, u, l: self.set_value('reps_per_set', v, u, l)))
        
        # Number of Sets slider
        layout.addWidget(self.create_slider("Number of Sets", "sets", 1, 10, 3, lambda v, u, l: self.set_value('num_sets', v, u, l)))
        
        layout.addStretch()
        
        # Start button
        start_btn = QPushButton("▶ START WORKOUT")
        start_btn.setFixedHeight(70)
        start_btn.setFont(QFont('Arial', 20, QFont.Bold))
        start_btn.setStyleSheet("QPushButton{background:#00A8E8;color:black;border-radius:15px;}QPushButton:hover{background:#0096D1;}")
        start_btn.clicked.connect(self.start_workout)
        layout.addWidget(start_btn)
        self.setLayout(layout)
    
    def create_slider(self, label, unit, min_val, max_val, default, callback):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        header = QHBoxLayout()
        label_widget = QLabel(label)
        label_widget.setFont(QFont('Arial', 14))
        label_widget.setStyleSheet("color: white;")
        value_label = QLabel(f"{default} {unit}")
        value_label.setFont(QFont('Arial', 14, QFont.Bold))
        value_label.setStyleSheet("color: #00A8E8;")
        header.addWidget(label_widget)
        header.addStretch()
        header.addWidget(value_label)
        layout.addLayout(header)
        
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default)
        slider.setFixedHeight(40)
        slider.setStyleSheet("""
            QSlider::groove:horizontal{background:#333;height:6px;border-radius:3px;}
            QSlider::handle:horizontal{background:#00A8E8;border:2px solid white;width:25px;height:25px;margin:-10px 0;border-radius:12px;}
            QSlider::handle:horizontal:hover{background:#0096D1;}
            QSlider::sub-page:horizontal{background:#00A8E8;height:6px;border-radius:3px;}
        """)
        slider.valueChanged.connect(lambda v: callback(v, unit, value_label))
        layout.addWidget(slider)
        return widget
    
    def set_value(self, attr, value, unit, label):
        setattr(self, attr, value)
        label.setText(f"{value} {unit}")
    
    def start_workout(self):
        self.hardware.current_weight = self.weight
        self.hardware.weight_change = self.weight_change
        self.hardware.reps_per_set = self.reps_per_set
        self.hardware.total_sets = self.num_sets
        self.hardware.set_type = self.set_type
        self.hardware.reset_workout()
        self.hardware.send_motor_command()
        print(f"🚀 Starting: {self.weight}kg, {self.time_mins}min, {self.set_type} set, ±{self.weight_change}kg between sets, {self.reps_per_set} reps × {self.num_sets} sets")
        self.start_callback(self.time_mins, self.reps_per_set, self.num_sets)


class WorkoutScreen(QWidget):
    def __init__(self, hardware, stop_callback):
        super().__init__()
        self.hardware = hardware
        self.stop_callback = stop_callback
        self.reps_per_set = 8
        self.total_sets = 3
        self.current_set = 1
        self.remaining_seconds = 300
        self.is_paused = False
        self.workout_complete = False
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        title = QLabel("Standard Training")
        title.setFont(QFont('Arial', 42, QFont.Bold))
        title.setStyleSheet("color: #00A8E8;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        top_row = QHBoxLayout()
        self.reps_card = self.create_card("Reps", "0", f"0/{self.reps_per_set}")
        self.sets_card = self.create_card("Sets", f"1/{self.total_sets}", "")
        self.weight_card = self.create_card("Weight", "50 kg", "")
        top_row.addWidget(self.reps_card[0])
        top_row.addWidget(self.sets_card[0])
        top_row.addWidget(self.weight_card[0])
        layout.addLayout(top_row)
        
        hw_row = QHBoxLayout()
        self.pull_label = self.create_data_card("Pull Length", "0 mm")
        self.speed_label = self.create_data_card("Pull Speed", "0 mm/s")
        self.force_label = self.create_data_card("Force", "0 N")
        hw_row.addWidget(self.pull_label[0])
        hw_row.addWidget(self.speed_label[0])
        hw_row.addWidget(self.force_label[0])
        layout.addLayout(hw_row)
        
        self.timer_label = QLabel("00:05:00")
        self.timer_label.setFont(QFont('Arial', 72, QFont.Bold))
        self.timer_label.setStyleSheet("color: #00A8E8;")
        self.timer_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.timer_label)
        
        # Progress label
        self.progress_label = QLabel("")
        self.progress_label.setFont(QFont('Arial', 16))
        self.progress_label.setStyleSheet("color: #00FF00;")
        self.progress_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.progress_label)
        
        layout.addStretch()
        
        buttons = QHBoxLayout()
        self.pause_btn = QPushButton("⏸ Pause")
        self.pause_btn.setFixedHeight(60)
        self.pause_btn.setFont(QFont('Arial', 16, QFont.Bold))
        self.pause_btn.setStyleSheet("background:rgba(0,168,232,0.3);color:#00A8E8;border:2px solid #00A8E8;border-radius:15px;")
        self.pause_btn.clicked.connect(self.toggle_pause)
        stop_btn = QPushButton("⏹ Stop")
        stop_btn.setFixedHeight(60)
        stop_btn.setFont(QFont('Arial', 16, QFont.Bold))
        stop_btn.setStyleSheet("background:#00A8E8;color:black;border-radius:15px;")
        stop_btn.clicked.connect(self.stop_callback)
        buttons.addWidget(self.pause_btn)
        buttons.addWidget(stop_btn)
        layout.addLayout(buttons)
        self.setLayout(layout)
    
    def create_card(self, title, value, subtitle):
        card = QWidget()
        card.setFixedSize(180, 120)
        card.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #007399,stop:1 #00A8E8);border-radius:15px;")
        layout = QVBoxLayout(card)
        t = QLabel(title)
        t.setFont(QFont('Arial', 12, QFont.Bold))
        t.setStyleSheet("color:white;")
        t.setAlignment(Qt.AlignCenter)
        v = QLabel(value)
        v.setFont(QFont('Arial', 36, QFont.Bold))
        v.setStyleSheet("color:white;")
        v.setAlignment(Qt.AlignCenter)
        s = QLabel(subtitle)
        s.setFont(QFont('Arial', 10))
        s.setStyleSheet("color:rgba(255,255,255,0.8);")
        s.setAlignment(Qt.AlignCenter)
        layout.addWidget(t)
        layout.addWidget(v)
        layout.addWidget(s)
        return (card, v, s)
    
    def create_data_card(self, title, value):
        card = QWidget()
        card.setFixedSize(200, 90)
        card.setStyleSheet("background:rgba(0,168,232,0.2);border:1px solid #00A8E8;border-radius:10px;")
        layout = QVBoxLayout(card)
        t = QLabel(title)
        t.setFont(QFont('Arial', 11, QFont.Bold))
        t.setStyleSheet("color:#888;")
        t.setAlignment(Qt.AlignCenter)
        v = QLabel(value)
        v.setFont(QFont('Arial', 18, QFont.Bold))
        v.setStyleSheet("color:white;")
        v.setAlignment(Qt.AlignCenter)
        layout.addWidget(t)
        layout.addWidget(v)
        return (card, v)
    
    def update_hardware_data(self, data):
        self.pull_label[1].setText(f"{data['pull_length']} mm")
        self.speed_label[1].setText(f"{data['pull_speed']} mm/s")
        self.force_label[1].setText(f"{data['force']} N")
    
    def update_rep_count(self, count):
        self.reps_card[1].setText(str(count))
        self.reps_card[2].setText(f"{count}/{self.reps_per_set}")
    
    def update_set_complete(self, all_done):
        if all_done:
            self.workout_complete = True
            self.timer_label.setText("COMPLETE!")
            self.timer_label.setStyleSheet("color: #00FF00;")
            self.progress_label.setText(f"🎉 Workout Complete! Total: {self.total_sets} sets × {self.reps_per_set} reps")
            self.pause_btn.setEnabled(False)
            QTimer.singleShot(3000, self.stop_callback)
        else:
            self.current_set = self.hardware.current_set
            self.sets_card[1].setText(f"{self.current_set}/{self.total_sets}")
            self.progress_label.setText(f"✅ Set {self.current_set - 1} Complete!")
            QTimer.singleShot(2000, lambda: self.progress_label.setText(""))
    
    def update_weight(self, weight, delta):
        self.weight_card[1].setText(f"{weight} kg")
    
    def update_timer(self):
        if self.workout_complete:
            return
        
        if not self.is_paused and self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            m, s = divmod(self.remaining_seconds, 60)
            h, m = divmod(m, 60)
            self.timer_label.setText(f"{h:02d}:{m:02d}:{s:02d}")
        elif self.remaining_seconds == 0:
            self.workout_complete = True
            self.timer_label.setText("TIME'S UP!")
            self.timer_label.setStyleSheet("color: #FF6B00;")
            self.progress_label.setText(f"⏰ Time completed! Sets done: {self.current_set - 1}/{self.total_sets}")
            self.pause_btn.setEnabled(False)
            QTimer.singleShot(3000, self.stop_callback)
    
    def toggle_pause(self):
        self.is_paused = not self.is_paused
        self.pause_btn.setText("▶ Resume" if self.is_paused else "⏸ Pause")
    
    def set_duration(self, minutes, reps_per_set, num_sets):
        self.remaining_seconds = minutes * 60
        self.reps_per_set = reps_per_set
        self.total_sets = num_sets
        self.current_set = 1
        self.workout_complete = False
        self.reps_card[2].setText(f"0/{reps_per_set}")
        self.sets_card[1].setText(f"1/{num_sets}")
        self.weight_card[1].setText(f"{self.hardware.current_weight} kg")
        self.progress_label.setText("")
        self.timer_label.setStyleSheet("color: #00A8E8;")
        self.pause_btn.setEnabled(True)


class HardwareTestApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hardware Test")
        self.setStyleSheet("background-color:#001016;")
        
        self.hardware = HardwareInterface()
        self.stacked = QStackedWidget()
        self.settings_screen = SettingsScreen(self.hardware, self.start_workout)
        self.workout_screen = WorkoutScreen(self.hardware, self.stop_workout)
        self.stacked.addWidget(self.settings_screen)
        self.stacked.addWidget(self.workout_screen)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stacked)
        self.setLayout(layout)
        
        self.hardware.on_data_update = self.workout_screen.update_hardware_data
        self.hardware.on_rep_counted = self.workout_screen.update_rep_count
        self.hardware.on_set_complete = self.workout_screen.update_set_complete
        self.hardware.on_weight_adjusted = self.workout_screen.update_weight
        
        self.uart_timer = QTimer()
        self.uart_timer.timeout.connect(self.hardware.read_uart_data)
        self.uart_timer.start(100)
        
        self.feedback_timer = QTimer()
        self.feedback_timer.timeout.connect(self.hardware.send_feedback_request)
        self.feedback_timer.start(200)
        
        self.countdown_timer = QTimer()
        self.countdown_timer.timeout.connect(self.workout_screen.update_timer)
    
    def start_workout(self, time_mins, reps_per_set, num_sets):
        self.workout_screen.set_duration(time_mins, reps_per_set, num_sets)
        self.stacked.setCurrentIndex(1)
        self.countdown_timer.start(1000)
    
    def stop_workout(self):
        self.countdown_timer.stop()
        self.hardware.reset_workout()
        self.stacked.setCurrentIndex(0)
    
    def closeEvent(self, event):
        self.hardware.close()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = HardwareTestApp()
    window.show()
    sys.exit(app.exec_())
