# main.py
# نقطة بداية نظام إدارة المراسلات
# من تطوير: مير كودكس - ميكا أكاديمي 🇮🇶

import sys
import os

# نجهز المجلدات المطلوبة
FOLDERS = ["books", "printed", "backups", "archive", "resources"]
for folder in FOLDERS:
    os.makedirs(folder, exist_ok=True)

from PyQt6.QtWidgets import QApplication
from modules.auth import AuthWindow
from modules.main_window import MainWindow

def show_main_window(username, full_name, role):
    """عرض الشاشة الرئيسية بعد تسجيل الدخول"""
    global main_window
    main_window = MainWindow(username, full_name, role)
    main_window.show()

def main():
    app = QApplication(sys.argv)
    
    # فتح واجهة تسجيل الدخول
    auth_window = AuthWindow(show_main_window)
    auth_window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()