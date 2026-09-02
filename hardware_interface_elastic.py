#!/usr/bin/env python3
"""
Elastic Hardware Interface

UI-free wrapper around the tested Elastic hardware logic.

Responsibilities:
- CH340/CH341 serial connection
- UART feedback parsing
- Real-time pull length
- Elastic stage calculation
- Dynamic hardware weight updates
- 100 mm -> 600 mm -> 100 mm rep detection
- Motor packet generation
- Stop/reset to 5 kg
"""

import serial
import serial.tools.list_ports


# ============================================================
# PROTOCOL CONSTANTS
# ============================================================

START_BYTE = 0x02
END_BYTE = 0x03

CMD_SET_PARAMS = 0x0B
CMD_REQ_FEEDBACK = 0x0C

FEEDBACK_PACKET_LENGTH = 11
BAUD_RATE = 115200


# ============================================================
# ELASTIC CONSTANTS
# ============================================================

LOW_MM = 100
HIGH_MM = 600
TOTAL_DISTANCE = HIGH_MM - LOW_MM

DEFAULT_WEIGHT = 5
DEFAULT_INTERVALS = 1


# ============================================================
# HARDWARE INTERFACE
# ============================================================

class HardwareInterfaceElastic:

    def __init__(self):

        # ----------------------------------------------------
        # SERIAL
        # ----------------------------------------------------

        self.serial_port = None

        # ----------------------------------------------------
        # REAL-TIME FEEDBACK
        # ----------------------------------------------------

        self.pull_length = 0
        self.pull_speed = 0
        self.real_time_force = 0
        self.motor_temperature = 0
        self.hardware_state = 0

        # ----------------------------------------------------
        # ELASTIC CONFIGURATION
        # ----------------------------------------------------

        self.start_weight = DEFAULT_WEIGHT
        self.intervals = DEFAULT_INTERVALS

        self.current_weight = DEFAULT_WEIGHT
        self.current_stage = 1
        self.last_sent_force_n = None

        # ----------------------------------------------------
        # REP STATE
        # ----------------------------------------------------

        self.rep_count = 0
        self.reached_top = False
        self.running = False

        # ----------------------------------------------------
        # UI CALLBACKS
        # ----------------------------------------------------

        # length, speed, force
        self.on_data = None

        # length only
        self.on_length_changed = None

        # weight, stage, length
        self.on_weight_changed = None

        # rep count
        self.on_rep_changed = None

        # optional connection status
        self.on_connection_changed = None

        self.init_serial_port()


    # ========================================================
    # SERIAL PORT
    # ========================================================

    def find_ch340_port(self):

        ports = list(
            serial.tools.list_ports.comports()
        )

        for port in ports:

            if (
                port.vid == 0x1A86
                and
                port.pid == 0x7523
            ):
                return port.device

        return None


    def init_serial_port(self):

        selected_port = self.find_ch340_port()

        if selected_port:

            try:

                self.serial_port = serial.Serial(
                    selected_port,
                    BAUD_RATE,
                    timeout=0.05,
                    write_timeout=0.1
                )

                print(
                    f"✅ Elastic hardware connected "
                    f"to {selected_port}"
                )

                if self.on_connection_changed:
                    self.on_connection_changed(
                        True,
                        selected_port
                    )

                return True

            except Exception as e:

                self.serial_port = None

                print(
                    f"❌ Elastic hardware connection "
                    f"error: {e}"
                )

        else:

            print(
                "⚠️ CH340/CH341 USB-Serial "
                "device not found"
            )

        if self.on_connection_changed:
            self.on_connection_changed(
                False,
                None
            )

        return False


    def reconnect_serial_port(self):

        if self.serial_port:

            try:
                self.serial_port.close()

            except Exception:
                pass

            self.serial_port = None

        print(
            "🔄 Elastic hardware reconnecting..."
        )

        return self.init_serial_port()


    # ========================================================
    # PACKET HELPERS
    # ========================================================

    @staticmethod
    def calculate_checksum(payload_bytes):

        checksum = 0

        for byte in payload_bytes:
            checksum ^= byte

        return checksum & 0xFF


    def build_hardware_force_packet(
        self,
        weight_kg,
        concentric_n=None,
        eccentric_n=None,
        stiffness=0,
        vibration=0,
        ssr=0
    ):

        # Same tested Elastic force calculation:
        # both concentric and eccentric use current weight.

        if concentric_n is None:

            concentric_n = int(
                round(weight_kg * 9.81)
            )

        if eccentric_n is None:

            eccentric_n = int(
                round(weight_kg * 9.81)
            )

        concentric_n = max(
            0,
            min(1130, concentric_n)
        )

        eccentric_n = max(
            0,
            min(1130, eccentric_n)
        )

        stiffness = max(
            0,
            min(300, stiffness)
        )

        vibration = max(
            0,
            min(10, vibration)
        )

        ssr_byte = (
            0xFF
            if ssr
            else 0x00
        )

        payload = [

            CMD_SET_PARAMS,

            concentric_n & 0xFF,
            (concentric_n >> 8) & 0xFF,

            eccentric_n & 0xFF,
            (eccentric_n >> 8) & 0xFF,

            stiffness & 0xFF,
            (stiffness >> 8) & 0xFF,

            vibration & 0xFF,

            ssr_byte
        ]

        checksum = self.calculate_checksum(
            payload
        )

        return bytes(
            [START_BYTE]
            +
            payload
            +
            [checksum, END_BYTE]
        )


    def build_feedback_request_packet(self):

        # Same feedback request used by
        # the tested Elastic code.

        return bytes([
            START_BYTE,
            CMD_REQ_FEEDBACK,
            CMD_REQ_FEEDBACK,
            END_BYTE
        ])


    # ========================================================
    # MOTOR COMMAND
    # ========================================================

    def send_weight_to_hardware(self):

        if (
            not self.serial_port
            or
            not self.serial_port.is_open
        ):

            if not self.reconnect_serial_port():
                return False

        force_n = int(
            self.current_weight * 9.8
        )

        eccentric_force_n = int(
            force_n / 2
        )

        packet = self.build_hardware_force_packet(
            self.current_weight,
            concentric_n=force_n,
            eccentric_n=eccentric_force_n,
            stiffness=0,
            vibration=0,
            ssr=1
        )

        try:

            self.serial_port.write(
                packet
            )

            self.serial_port.flush()

            print(
                f"[ELASTIC HARDWARE] "
                f"Weight: {self.current_weight} kg "
                f"({force_n} N) | "
                f"Stage: {self.current_stage}/"
                f"{self.intervals} | "
                f"Packet: "
                f"{packet.hex(' ').upper()}"
            )

            return True

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ Motor write error: {e}"
            )

            self.reconnect_serial_port()

            return False

        except Exception as e:

            print(
                f"❌ Motor command error: {e}"
            )

            return False


    def send_stop_to_hardware(self):

        if (
            not self.serial_port
            or
            not self.serial_port.is_open
        ):

            if not self.reconnect_serial_port():
                return False

        packet = self.build_hardware_force_packet(
            0
        )

        try:

            self.serial_port.write(
                packet
            )

            self.serial_port.flush()

            print(
                f"[ELASTIC STOP] "
                f"0 N | Packet: "
                f"{packet.hex(' ').upper()}"
            )

            return True

        except Exception as e:

            print(
                f"❌ Elastic stop error: {e}"
            )

            return False


    # ========================================================
    # FEEDBACK REQUEST
    # ========================================================

    def send_feedback_request(self):

        if (
            not self.serial_port
            or
            not self.serial_port.is_open
        ):

            self.reconnect_serial_port()

            return

        packet = self.build_feedback_request_packet()

        try:

            self.serial_port.write(
                packet
            )

            self.serial_port.flush()

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ Feedback request error: {e}"
            )

            self.reconnect_serial_port()


    # ========================================================
    # UART FEEDBACK
    # ========================================================

    def read_uart_data(self):

        if (
            not self.serial_port
            or
            not self.serial_port.is_open
        ):

            self.reconnect_serial_port()

            return

        try:

            while (
                self.serial_port.in_waiting
                >=
                FEEDBACK_PACKET_LENGTH
            ):

                packet = self.serial_port.read(
                    FEEDBACK_PACKET_LENGTH
                )

                if (
                    len(packet)
                    !=
                    FEEDBACK_PACKET_LENGTH
                ):
                    continue

                if (
                    packet[0]
                    !=
                    START_BYTE
                    or
                    packet[10]
                    !=
                    END_BYTE
                ):
                    continue

                self.hardware_state = packet[1]

                self.pull_length = (
                    packet[2]
                    |
                    (
                        packet[3]
                        << 8
                    )
                )

                self.pull_speed = int.from_bytes(
                    packet[4:6],
                    byteorder="little",
                    signed=True
                )

                self.real_time_force = (
                    packet[6]
                    |
                    (
                        packet[7]
                        << 8
                    )
                )

                self.motor_temperature = (
                    packet[8]
                    |
                    (
                        packet[9]
                        << 8
                    )
                )

                # --------------------------------------------
                # UI REAL-TIME DATA
                # --------------------------------------------

                if self.on_data:

                    self.on_data(
                        self.pull_length,
                        self.pull_speed,
                        self.real_time_force
                    )

                if self.on_length_changed:

                    self.on_length_changed(
                        self.pull_length
                    )

                # --------------------------------------------
                # ELASTIC LOGIC
                # --------------------------------------------

                self.process_length(
                    self.pull_length
                )

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ UART connection lost: {e}"
            )

            self.reconnect_serial_port()

        except Exception as e:

            print(
                f"❌ Elastic UART read error: {e}"
            )


    # ========================================================
    # ELASTIC STAGE CALCULATION
    # ========================================================

    @property
    def interval_size(self):

        return (
            TOTAL_DISTANCE
            /
            max(1, self.intervals)
        )


    def get_stage_from_length(
        self,
        length
    ):

        if length <= LOW_MM:

            return 1

        # No hard stop at 600 mm.
        # Stage remains clamped at the maximum interval.

        stage = int(
            (
                length
                -
                LOW_MM
            )
            /
            self.interval_size
        ) + 1

        return max(
            1,
            min(
                self.intervals,
                stage
            )
        )


    # ========================================================
    # REAL-TIME ELASTIC LOGIC
    # ========================================================

    def process_length(
        self,
        length
    ):

        if not self.running:
            return

        # ----------------------------------------------------
        # REP DETECTION
        #
        # 100 -> 600 -> 100 = 1 REP
        #
        # 600 is only a milestone.
        # Rope can continue beyond 600 mm.
        # ----------------------------------------------------

        if not self.reached_top:

            if length >= HIGH_MM:

                self.reached_top = True

                print(
                    "[ELASTIC] TOP REACHED "
                    "(>= 600 mm)"
                )

        else:

            if length <= LOW_MM:

                self.reached_top = False

                self.rep_count += 1

                print(
                    f"[ELASTIC] REP: "
                    f"{self.rep_count}"
                )

                if self.on_rep_changed:

                    self.on_rep_changed(
                        self.rep_count
                    )

        # ----------------------------------------------------
        # CONTINUOUS ELASTIC WEIGHT
        # ----------------------------------------------------

        new_stage = self.get_stage_from_length(
            length
        )

        normalized_position = (
            (length - LOW_MM)
            / TOTAL_DISTANCE
        )

        normalized_position = max(
            0.0,
            min(1.0, normalized_position)
        )

        new_weight = (
            self.start_weight
            +
            (
                (self.start_weight * self.intervals)
                - self.start_weight
            )
            * normalized_position
        )

        new_force_n = int(
            round(new_weight * 9.8)
        )

        if (
            self.last_sent_force_n is None
            or
            new_force_n != self.last_sent_force_n
        ):

            old_weight = self.current_weight

            self.current_stage = new_stage

            self.current_weight = round(
                new_weight,
                2
            )

            self.last_sent_force_n = new_force_n

            print(
                f"[ELASTIC WEIGHT] "
                f"Length: {length} mm | "
                f"Weight: {old_weight:.2f} kg -> "
                f"{self.current_weight:.2f} kg"
            )

            self.send_weight_to_hardware()

            if self.on_weight_changed:

                self.on_weight_changed(
                    self.current_weight,
                    self.current_stage,
                    length
                )


    # ========================================================
    # START ELASTIC SESSION
    # ========================================================

    def configure_elastic(
        self,
        weight,
        intervals
    ):

        self.start_weight = weight

        self.intervals = max(
            1,
            int(intervals)
        )

        self.current_weight = weight

        self.current_stage = 1

        self.last_sent_force_n = None

        self.rep_count = 0

        self.reached_top = False

        self.running = True

        print()
        print(
            "================================"
        )
        print(
            "ELASTIC MODE STARTED"
        )
        print(
            "================================"
        )

        print(
            f"Start Weight: "
            f"{self.start_weight} kg"
        )

        print(
            f"Intervals: "
            f"{self.intervals}"
        )

        print(
            f"End Weight: "
            f"{self.start_weight * self.intervals} kg"
        )

        print(
            f"Interval Size: "
            f"{self.interval_size:.2f} mm"
        )

        # Immediately apply Stage 1 weight.

        self.send_weight_to_hardware()


    # ========================================================
    # STOP / RESET
    # ========================================================

    def stop_elastic(
        self,
        reset_weight=DEFAULT_WEIGHT
    ):

        print(
            "[ELASTIC] STOPPED"
        )

        self.running = False

        self.reached_top = False

        self.rep_count = 0

        self.current_stage = 1

        # First send safe stop.

        self.send_stop_to_hardware()

        # Then restore requested reset weight.
        # Default = 5 kg.

        self.start_weight = reset_weight

        self.current_weight = reset_weight

        self.intervals = DEFAULT_INTERVALS

        self.send_weight_to_hardware()

        print(
            f"[ELASTIC] RESET TO "
            f"{reset_weight} KG"
        )


    # ========================================================
    # STATUS
    # ========================================================

    def is_connected(self):

        return (
            self.serial_port is not None
            and
            self.serial_port.is_open
        )


    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):

        self.running = False

        if (
            self.serial_port
            and
            self.serial_port.is_open
        ):

            try:

                self.serial_port.close()

                print(
                    "🔌 Elastic hardware disconnected"
                )

            except Exception:
                pass

        self.serial_port = None
