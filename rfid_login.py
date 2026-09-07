import time
import RPi.GPIO as GPIO
from mfrc522 import MFRC522
from firebase_auth import db, login

RST_PIN_BOARD = 22
SPI_BUS = 0
SPI_DEVICE = 0
SPI_SPEED = 1000000

GPIO.setwarnings(False)


def _hardware_reset():
    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(RST_PIN_BOARD, GPIO.OUT)
    GPIO.output(RST_PIN_BOARD, GPIO.LOW)
    time.sleep(0.10)
    GPIO.output(RST_PIN_BOARD, GPIO.HIGH)
    time.sleep(0.10)


def _init_reader():
    _hardware_reset()
    r = MFRC522(
        bus=SPI_BUS,
        device=SPI_DEVICE,
        spd=SPI_SPEED,
        pin_mode=GPIO.BOARD,
        pin_rst=RST_PIN_BOARD,
        debugLevel="WARNING",
    )
    try:
        r.AntennaOn()
        print("[RFID INIT] Antenna enabled.")
    except Exception as e:
        print("[RFID INIT] AntennaOn failed:", e)
    return r


def _uid_to_num(uid_bytes):
    n = 0
    for b in uid_bytes:
        n = (n * 256) + b
    return n


def _read_id_no_block(r):
    """Single non-blocking scan attempt. Returns uid string or None."""
    status, _ = r.MFRC522_Request(r.PICC_REQIDL)

    if status != r.MI_OK:
        return None

    status, uid = r.MFRC522_Anticoll()

    if status == r.MI_OK and uid and len(uid) >= 4:
        return str(_uid_to_num(uid))

    return None


reader = _init_reader()

last_uid = None
last_scan_time = 0


def check_rfid_user():
    """
    Poll for an RFID card once.
    If a card is found and exists in Firebase, login and return user object.
    Returns None if no card, duplicate scan, or auth failure.
    """
    global last_uid, last_scan_time

    try:
        uid = _read_id_no_block(reader)

        if uid is None:
            return None

        print("[DEBUG] Card detected! UID:", uid)

        current_time = time.time()
        if uid == last_uid and (current_time - last_scan_time) < 3:
            return None

        last_uid = uid
        last_scan_time = current_time

        print(f"[RFID] Card UID: {uid}")

        employee = db.child("employees").child(uid).get().val()

        if employee is None:
            print("[RFID] Card not registered.")
            return None

        print("[RFID] Employee found.")

        email = employee.get("email")
        password = employee.get("password")
        name = employee.get("name")

        firebase_user = login(email, password)

        if firebase_user is None:
            print("[RFID] Firebase login failed.")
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
    try:
        if hasattr(reader, "spi") and reader.spi:
            reader.spi.close()
    except Exception:
        pass
    GPIO.cleanup()