#!/usr/bin/env python3
"""
Eccentric Hardware Interface

Extracted from:
Hardware_test_Eccentric_Final_15_50_1p2_slow_return.py

UI code removed.
Hardware logic preserved.
"""

import serial
import serial.tools.list_ports


# ============================================================
# ECCENTRIC CONFIGURATION
# ============================================================

MIN_W, MAX_W, MAX_RETURN = 10, 25, 80

STOP_RESET_W = 5

RATIO, SSR_LIMIT = 2, 20

START, CMD, END, BAUD = 0x02, 0x0B, 0x03, 115200

PULL_TARGET_MM = 600

RETURN_BP_1 = 450
RETURN_BP_2 = 350

RETURN_REP_MM = 300


# ============================================================
# ECCENTRIC HARDWARE
# ============================================================

class EccentricHardware:

    def __init__(self):

        # ----------------------------------------------------
        # SERIAL
        # ----------------------------------------------------

        self.serial_port = None

        # ----------------------------------------------------
        # WORKOUT
        # ----------------------------------------------------

        self.current_weight = STOP_RESET_W
        self.weight_change = 5
        self.set_type = "up"

        self.reps_per_set = 8
        self.total_sets = 3
        self.current_set = 1

        self.rep_count = 0
        self.rep_high_reached = False

        # ----------------------------------------------------
        # RETURN / BREAKPOINT STATE
        # ----------------------------------------------------

        self.return_phase = False

        self.return_bp1_done = False
        self.return_bp2_done = False

        self.slow_return_active = False

        # ----------------------------------------------------
        # REALTIME DATA
        # ----------------------------------------------------

        self.pull_length = 0
        self.pull_speed = 0
        self.real_time_force = 0

        # ----------------------------------------------------
        # CALLBACKS
        # ----------------------------------------------------

        self.on_data = None
        self.on_rep = None
        self.on_set_complete = None
        self.on_weight_changed = None

        # ----------------------------------------------------
        # CONNECT
        # ----------------------------------------------------

        self.reconnect()


    # ========================================================
    # SERIAL
    # ========================================================

    def find_port(self):

        for p in serial.tools.list_ports.comports():

            if (
                p.vid == 0x1A86
                and p.pid == 0x7523
            ):
                return p.device

        return None


    def reconnect(self):

        if self.serial_port:

            try:
                self.serial_port.close()

            except Exception:
                pass

        self.serial_port = None

        port = self.find_port()

        if not port:

            print("⚠️ CH340/CH341 not found")

            return False

        try:

            self.serial_port = serial.Serial(
                port,
                BAUD,
                timeout=1
            )

            print(
                f"✅ Hardware connected to {port}"
            )

            return True

        except Exception as e:

            print(
                f"❌ Serial open error: {e}"
            )

            return False


    # ========================================================
    # FORCE CALCULATION
    # ========================================================

    @staticmethod
    def kg_to_n(kg):

        return int(
            round(kg * 9.8)
        )


    def forces(self, pull_kg):

        return_kg = min(
            pull_kg * RATIO,
            MAX_RETURN
        )

        return (
            self.kg_to_n(pull_kg),
            self.kg_to_n(return_kg),
            return_kg
        )


    @staticmethod
    def ssr_for(return_kg):

        return (
            0xFF
            if return_kg >= SSR_LIMIT
            else 0x00
        )


    # ========================================================
    # MOTOR PACKET
    # ========================================================

    def build_packet(self, pull_kg, return_kg=None):
        if return_kg is None:
            pull_n, return_n, return_kg = self.forces(pull_kg)
        else:
            pull_n = self.kg_to_n(pull_kg)
            return_n = self.kg_to_n(return_kg)

        ssr = self.ssr_for(return_kg)

        packet = bytearray([
            START,
            CMD
        ])

        # Pull force
        packet.extend(
            pull_n.to_bytes(
                2,
                'little'
            )
        )

        # Return force
        packet.extend(
            return_n.to_bytes(
                2,
                'little'
            )
        )

        # Stiffness
        packet.extend(
            (0).to_bytes(
                2,
                'little'
            )
        )

        # Vibration
        packet.append(0)

        # SSR
        packet.append(ssr)

        # XOR checksum: Byte 1 to Byte 9
        checksum = 0

        for b in packet[1:10]:

            checksum ^= b

        packet.append(checksum)

        # End byte
        packet.append(END)

        assert len(packet) == 12

        return (
            packet,
            pull_n,
            return_n,
            return_kg,
            ssr
        )


    # ========================================================
    # SEND MOTOR COMMAND
    # ========================================================

    def send_motor_command(
        self,
        pull_kg=None,
        return_kg=None
    ):

        pull_kg = (
            self.current_weight
            if pull_kg is None
            else pull_kg
        )

        if (
            not self.serial_port
            or not self.serial_port.is_open
        ):

            if not self.reconnect():

                return False

        try:

            (
                packet,
                pull_n,
                return_n,
                return_kg,
                ssr
            ) = self.build_packet(
                pull_kg,
                return_kg
            )

            written = self.serial_port.write(
                packet
            )

            print(
                f"📤 Pull={pull_kg:.0f}kg/{pull_n}N | "
                f"Return={return_kg:.1f}kg/"
                f"{return_n}N | "
                f"SSR={'ON' if ssr else 'OFF'}"
            )

            print(
                f"📦 Packet ({len(packet)} bytes): "
                f"{packet.hex(' ').upper()}"
            )

            return written == 12

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ Motor UART error: {e}"
            )

            self.reconnect()

            return False

        except Exception as e:

            print(
                f"❌ Motor command error: {e}"
            )

            return False


    # ========================================================
    # FEEDBACK REQUEST
    # ========================================================

    def send_feedback_request(self):

        if (
            not self.serial_port
            or not self.serial_port.is_open
        ):

            if not self.reconnect():

                return

        try:

            # Preserved exactly from the test code
            self.serial_port.write(
                bytes([
                    START,
                    0x0C,
                    0x0E,
                    END
                ])
            )

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ Feedback request error: {e}"
            )

            self.reconnect()


    # ========================================================
    # READ REALTIME UART DATA
    # ========================================================

    def read_uart_data(self):

        if (
            not self.serial_port
            or not self.serial_port.is_open
        ):

            self.reconnect()

            return

        try:

            if (
                self.serial_port.in_waiting >= 11
            ):

                p = self.serial_port.read(11)

                if (
                    len(p) == 11
                    and p[0] == START
                    and p[10] == END
                ):

                    raw_l = int.from_bytes(
                        p[2:4],
                        'little'
                    )

                    raw_s = int.from_bytes(
                        p[4:6],
                        'little'
                    )

                    self.pull_length = (
                        raw_l
                        if raw_l < 32768
                        else raw_l - 65536
                    )

                    self.pull_speed = (
                        raw_s
                        if raw_s < 32768
                        else raw_s - 65536
                    )

                    self.real_time_force = (
                        int.from_bytes(
                            p[6:8],
                            'little'
                        )
                    )

                    if (
                        self.pull_length >= 0
                        and self.pull_speed >= 0
                    ):

                        if self.on_data:

                            self.on_data(
                                self.pull_length,
                                self.pull_speed,
                                self.real_time_force
                            )

                        self.process_rep()

        except (
            serial.SerialException,
            OSError
        ) as e:

            print(
                f"⚠️ UART read error: {e}"
            )

            self.reconnect()

        except Exception as e:

            print(
                f"❌ Feedback parse error: {e}"
            )


    # ========================================================
    # ECCENTRIC REP LOGIC
    # ========================================================

    def process_rep(self):

        # ----------------------------------------------------
        # PULL PHASE
        # ----------------------------------------------------

        if not self.return_phase:

            if (
                self.pull_length
                >= PULL_TARGET_MM
            ):

                self.return_phase = True

                self.rep_high_reached = True

                self.return_bp1_done = False
                self.return_bp2_done = False

                self.slow_return_active = True

                print(
                    "⬆️ 600 mm reached → "
                    "return phase started"
                )

            return


        # ----------------------------------------------------
        # RETURN BREAKPOINT: 450 mm
        # ----------------------------------------------------

        if (
            not self.return_bp1_done
            and self.pull_length <= RETURN_BP_1
        ):

            self.return_bp1_done = True

            print(
                "🐢 450 mm → "
                "SSR-controlled slow return"
            )


        # ----------------------------------------------------
        # RETURN BREAKPOINT: 350 mm
        # ----------------------------------------------------

        if (
            not self.return_bp2_done
            and self.pull_length <= RETURN_BP_2
        ):

            self.return_bp2_done = True

            print(
                "🐢 350 mm → "
                "SSR-controlled slow return"
            )


        # ----------------------------------------------------
        # REP COMPLETE: 300 mm
        # ----------------------------------------------------

        if (
            self.pull_length
            <= RETURN_REP_MM
        ):

            self.return_phase = False

            self.return_bp1_done = False
            self.return_bp2_done = False

            self.slow_return_active = False

            self.rep_count += 1

            print(
                f"🏋️ REP #{self.rep_count} "
                f"(Set {self.current_set}/"
                f"{self.total_sets})"
            )

            if self.on_rep:

                self.on_rep(
                    self.rep_count
                )

            if (
                self.rep_count
                >= self.reps_per_set
            ):

                self.complete_set()


    # ========================================================
    # CONFIGURE WORKOUT
    # ========================================================

    def configure(
        self,
        weight,
        reps,
        sets
    ):

        self.starting_weight = max(
            MIN_W,
            min(
                MAX_W,
                weight
            )
        )

        self.current_weight = (
            self.starting_weight
        )

        self.reps_per_set = reps

        self.total_sets = sets

        self.current_set = 1

        self.rep_count = 0

        self.rep_high_reached = False

        self.return_phase = False

        self.return_bp1_done = False

        self.return_bp2_done = False

        self.slow_return_active = False

        print(
            f"🚀 Starting eccentric: "
            f"{self.starting_weight}kg "
            f"fixed for all "
            f"{sets} sets"
        )

        # 5 kg is the post-STOP reset/default state.
        # For 5 kg, keep both pull and return at 5 kg.
        # Normal Eccentric ratio remains unchanged for 10 kg and above.
        if self.starting_weight == STOP_RESET_W:
            self.send_motor_command(
            self.current_weight,
            STOP_RESET_W
        )
        else:
            self.send_motor_command(
            self.current_weight
            )


    # ========================================================
    # SET COMPLETE
    # ========================================================

    def complete_set(self):

        print(
            f"✅ SET {self.current_set} COMPLETE! "
            f"({self.rep_count} reps at "
            f"{self.current_weight}kg)"
        )

        self.rep_count = 0

        self.rep_high_reached = False


        # ----------------------------------------------------
        # ALL SETS COMPLETE
        # ----------------------------------------------------

        if (
            self.current_set
            >= self.total_sets
        ):

            print(
                "🎉 WORKOUT COMPLETE!"
            )

            if self.on_set_complete:

                self.on_set_complete(
                    True
                )

            return


        # ----------------------------------------------------
        # NEXT SET
        # ----------------------------------------------------

        self.current_set += 1


        # Eccentric:
        # weight NEVER changes between sets.

        self.current_weight = (
            self.starting_weight
        )


        print(
            f"⚙️ Next set: "
            f"{self.current_set}/"
            f"{self.total_sets} "
            f"at fixed "
            f"{self.current_weight}kg"
        )


        if self.on_set_complete:

            self.on_set_complete(
                False
            )


        self.send_motor_command(
            self.current_weight
        )


    # ========================================================
    # STOP / RESET
    # ========================================================

    def stop_and_reset(self):
        """
        Stop workout and reset actual hardware to 5 kg.
        """

        print(
            "🛑 STOP → "
            "hardware reset to 5 kg"
        )

        self.current_weight = STOP_RESET_W

        self.rep_count = 0
        self.rep_high_reached = False

        self.return_phase = False

        self.return_bp1_done = False
        self.return_bp2_done = False

        self.slow_return_active = False

        return self.send_motor_command(
            STOP_RESET_W,
            STOP_RESET_W
        )


    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):

        if self.serial_port:

            try:

                self.serial_port.close()

            except Exception:

                pass

            self.serial_port = None