# qr_scanner.py  —  Display-side QR code generator
# The display screen SHOWS this QR. The Android app SCANS it.
# No camera required here.

import qrcode
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap, QImage

GYM_DISPLAY_QR_PAYLOAD = "GYM_DISPLAY_LOGIN"


def generate_qr_pixmap(data: str, size: int = 260) -> QPixmap:
    """Render the static gym QR code as a QPixmap."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#00A8E8", back_color="#001016").convert("RGB")
    img = img.resize((size, size))
    raw = img.tobytes("raw", "RGB")
    qt_img = QImage(raw, img.width, img.height, QImage.Format_RGB888)
    return QPixmap.fromImage(qt_img)


class QRDisplayWidget(QWidget):
    """
    Embeddable widget that shows the static gym QR code.
    Drop this into any screen that needs to show the scannable code.
    """

    def __init__(self, parent=None, size: int = 220):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        qr_label = QLabel()
        qr_label.setPixmap(generate_qr_pixmap(GYM_DISPLAY_QR_PAYLOAD, size=size))
        qr_label.setAlignment(Qt.AlignCenter)
        qr_label.setStyleSheet("background: transparent;")

        caption = QLabel("Scan with Thynkloop mobile app to connect")
        caption.setFont(QFont("Segoe UI", 10))
        caption.setStyleSheet("color: #80C8E0; background: transparent;")
        caption.setAlignment(Qt.AlignCenter)

        layout.addWidget(qr_label)
        layout.addWidget(caption)