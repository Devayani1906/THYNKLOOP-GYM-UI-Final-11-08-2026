from PyQt5.QtCore import QThread, pyqtSignal
from rfid_login import check_rfid_user
import time


class RFIDService(QThread):

    userDetected = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self._running = True

    def run(self):
        print("[RFID SERVICE] Started")

        while self._running:

            try:
                user = check_rfid_user()

                if user:
                    print(f"[RFID SERVICE] User Detected : {user['username']}")
                    self.userDetected.emit(user)

            except Exception as e:
                print("[RFID SERVICE ERROR]", e)
                time.sleep(1)

    def stop(self):
        print("[RFID SERVICE] Stopping...")
        self._running = False
        self.wait(1000)