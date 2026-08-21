#!/usr/bin/env python3
"""
Hardware Interface for UART Communication
Manages serial communication, rep detection, and motor commands
"""

import serial
import serial.tools.list_ports


class HardwareInterface:
    """Manages UART communication and rep detection"""
    
    def __init__(self):
        self.serial_port = None
        self.pull_length = 0
        self.pull_speed = 0
        self.real_time_force = 0
        self.rep_count = 0
        self.rep_high_reached = False
        
        # Workout configuration
        self.current_weight = 50
        self.weight_change = 5
        self.set_type = "down"
        self.reps_per_set = 8
        self.current_set = 1
        self.total_sets = 3
        
        # Callbacks for UI updates
        self.on_rep_counted = None
        self.on_set_complete = None
        self.on_weight_adjusted = None
        
        self.init_serial_port()
    
    def find_ch340_port(self):
        """Scan available serial ports and return the device path for the CH340/CH341 (VID=0x1A86, PID=0x7523), or None if not found"""
        ports = list(serial.tools.list_ports.comports())

        # Find CH340 / CH341 USB-Serial device
        for p in ports:
            if p.vid == 0x1A86 and p.pid == 0x7523:
                return p.device

        return None

    def init_serial_port(self):
        """Initialize serial port connection"""

        selected_port = self.find_ch340_port()

        if selected_port:
            try:
                self.serial_port = serial.Serial(
                    selected_port,
                    115200,
                    timeout=1
                )

                print(f"✅ Hardware connected to {selected_port}")

            except Exception as e:
                print(f"❌ Hardware connection error: {e}")

        else:
            print("⚠️ CH340 USB-Serial device not found")

    def reconnect_serial_port(self):
        """Close the stale connection and try to re-find/reconnect to the CH340/CH341 device on its (possibly new) port"""
        if self.serial_port:
            try:
                self.serial_port.close()
            except Exception:
                pass
            self.serial_port = None

        selected_port = self.find_ch340_port()

        if selected_port:
            try:
                self.serial_port = serial.Serial(
                    selected_port,
                    115200,
                    timeout=1
                )
                print(f"🔄 Hardware reconnected to {selected_port}")
            except Exception as e:
                print(f"❌ Hardware reconnect error: {e}")
        else:
            print("⚠️ CH340 USB-Serial device not found (reconnect attempt)")
    
    def read_uart_data(self):
        """Read and parse UART data packets"""
        if not self.serial_port or not self.serial_port.is_open:
            self.reconnect_serial_port()
            return
        
        try:
            if self.serial_port.in_waiting >= 11:
                packet = self.serial_port.read(11)
                
                if len(packet) == 11 and packet[0] == 0x02 and packet[10] == 0x03:
                    raw_pull_length = int.from_bytes(packet[2:4], byteorder='little')
                    raw_pull_speed = int.from_bytes(packet[4:6], byteorder='little')
                    self.real_time_force = int.from_bytes(packet[6:8], byteorder='little')
                    
                    signed_pull_length = raw_pull_length if raw_pull_length < 32768 else raw_pull_length - 65536
                    signed_pull_speed = raw_pull_speed if raw_pull_speed < 32768 else raw_pull_speed - 65536
                    
                    if signed_pull_length >= 0 and signed_pull_speed >= 0:
                        self.pull_length = signed_pull_length
                        self.pull_speed = signed_pull_speed
                        print(
                            f"Length={self.pull_length}, "
                            f"Speed={self.pull_speed}, "
                            f"Force={self.real_time_force}"
                            )
                        self.process_rep_detection()
        
        except (serial.SerialException, OSError) as e:
            print(f"⚠️ UART connection lost ({e}), attempting reconnect...")
            self.reconnect_serial_port()
        except Exception as e:
            print(f"❌ UART read error: {e}")
    
    def process_rep_detection(self):
        """Rep detection: 500mm → 300mm = 1 rep"""
        if self.rep_high_reached:
            if self.pull_length <= 300:
                self.rep_high_reached = False
                self.rep_count += 1
                print(f"🏋️ REP #{self.rep_count} (Set {self.current_set}/{self.total_sets})")
                
                if self.on_rep_counted:
                    self.on_rep_counted(self.rep_count)
                
                if self.rep_count >= self.reps_per_set:
                    self.handle_set_complete()
        else:
            if self.pull_length >= 500:
                self.rep_high_reached = True
    
    def handle_set_complete(self):
        """Called when a set is completed"""
        print(f"✅ SET {self.current_set} COMPLETE! ({self.rep_count} reps at {self.current_weight}kg)")
        
        self.rep_count = 0
        self.rep_high_reached = False
        
        if self.set_type == "up":
            self.current_set += 1
        else:
            self.current_set -= 1
        
        if (self.set_type == "up" and self.current_set > self.total_sets) or \
           (self.set_type == "down" and self.current_set < 1):
            print("🎉 WORKOUT COMPLETE!")
            if self.on_set_complete:
                self.on_set_complete(True)
            return
        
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
            self.on_set_complete(False)
        
        self.send_motor_command()
    
    def send_motor_command(self):
        """Send motor control command"""
        if not self.serial_port or not self.serial_port.is_open:
            return
        
        concentric_force = int(self.current_weight * 9.8)
        eccentric_force = int(concentric_force / 2)
        
        try:
            packet = bytearray([0x02, 0x0B])
            # Concentric force
            packet.extend(concentric_force.to_bytes(2, 'little'))
            # Eccentric force
            packet.extend(eccentric_force.to_bytes(2, 'little'))
            # Stiffness, vibration, SSR
            packet.extend([0, 0, 0, 255])
            # XOR checksum: Byte 1 through Byte 9
            checksum = 0
            for byte in packet[1:10]:
                checksum ^= byte

            packet.append(checksum)
             # End byte
            packet.append(0x03)
            
            self.serial_port.write(packet)
            print(f"📤 Motor: {concentric_force}N / {eccentric_force}N")
        
        except Exception as e:
            print(f"❌ Motor command error: {e}")
    
    def send_feedback_request(self):
        """Request feedback data"""
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(bytes([0x02, 0x0C, 0x0E, 0x03]))
            except:
                pass
    
    def configure_workout(self, weight, set_type, reps_per_set, total_sets, weight_change):
        """Configure workout parameters"""
        self.current_weight = weight
        self.set_type = set_type
        self.reps_per_set = reps_per_set
        self.total_sets = total_sets
        self.weight_change = weight_change
        
        self.rep_count = 0
        self.rep_high_reached = False
        
        if set_type == "up":
            self.current_set = 1
        else:
            self.current_set = total_sets
        
        self.send_motor_command()
        
        print(f"🚀 Workout configured: {weight}kg, {set_type}-set, {reps_per_set} reps × {total_sets} sets, ±{weight_change}kg")
    
    def is_connected(self):
        """Check if hardware is connected"""
        return self.serial_port is not None and self.serial_port.is_open
    
    def close(self):
        """Close serial connection"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            print("🔌 Hardware disconnected")