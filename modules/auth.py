# modules/auth.py
# واجهة تسجيل الدخول
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox
)
from PyQt6.QtCore import Qt
from modules.db_utils import DB_PATH
import sqlite3

class AuthWindow(QWidget):
    def __init__(self, on_success):
        super().__init__()
        self.on_success = on_success
        self.setWindowTitle("تسجيل الدخول")
        self.resize(300, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        title = QLabel("🔐 تسجيل الدخول")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold; margin: 10px;")
        layout.addWidget(title)

        self.username = QLineEdit()
        self.username.setPlaceholderText("اسم المستخدم")

        self.password = QLineEdit()
        self.password.setPlaceholderText("كلمة المرور")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)

        btn_login = QPushButton("دخول")
        btn_login.clicked.connect(self.attempt_login)

        layout.addWidget(QLabel("اسم المستخدم:"))
        layout.addWidget(self.username)
        layout.addWidget(QLabel("كلمة المرور:"))
        layout.addWidget(self.password)
        layout.addWidget(btn_login)

        layout.addStretch()
        self.setLayout(layout)

    def attempt_login(self):
        username = self.username.text().strip()
        password = self.password.text()

        if not username or not password:
            QMessageBox.warning(self, "خطأ", "يرجى إدخال اسم المستخدم وكلمة المرور")
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute(
            "SELECT full_name, role FROM users WHERE username=? AND password=?",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            self.on_success(username, user[0], user[1])
            self.close()
        else:
            QMessageBox.critical(self, "خطأ", "اسم المستخدم أو كلمة المرور غير صحيحة")