from mfrc522 import SimpleMFRC522
import RPi.GPIO as GPIO

GPIO.setwarnings(False)

reader = SimpleMFRC522()

print("Place RFID card...")

try:
    while True:
        uid = reader.read_id()
        print("UID:", uid)
except KeyboardInterrupt:
    GPIO.cleanup()