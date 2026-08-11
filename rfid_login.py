from mfrc522 import SimpleMFRC522
import RPi.GPIO as GPIO
import time

from firebase_auth import db, login

GPIO.setwarnings(False)

reader = SimpleMFRC522()

last_uid = None
last_scan_time = 0


def check_rfid_user():
    """
    Wait for an RFID card.
    If the card exists in Firebase,
    login and return the user object.
    """

    global last_uid, last_scan_time

    try:
        print("[DEBUG] Waiting for RFID card...")
        uid = str(reader.read_id())
        print("[DEBUG] Card detected!")
        print("[DEBUG] UID:", uid)

        current_time = time.time()

        # Ignore duplicate scans within 3 seconds
        if uid == last_uid and (current_time - last_scan_time) < 3:
            return None

        last_uid = uid
        last_scan_time = current_time

        print(f"\n[RFID] Card UID : {uid}")

        # Search Firebase
        employee = db.child("employees").child(uid).get().val()

        if employee is None:
            print("[RFID] Card not registered.")
            return None

        print("[RFID] Employee Found")

        email = employee.get("email")
        password = employee.get("password")
        name = employee.get("name")

        firebase_user = login(email, password)

        if firebase_user is None:
            print("[RFID] Firebase Login Failed")
            return None

        print(f"[RFID] Welcome {name}")

        return {
            "uid": firebase_user["localId"],
            "localId": firebase_user["localId"],
            "username": name,
            "name": name,
            "email": email,
            "idToken": firebase_user["idToken"],
            "rfid_uid": uid,
        }

    except Exception as e:
        print("[RFID ERROR]", e)
        return None


def cleanup_rfid():
    GPIO.cleanup()