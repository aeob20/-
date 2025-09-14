# modules/main_window.py
# الشاشة الرئيسية مع إدارة الجهات
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton,
    QMessageBox, QToolBar, QDialog
)
from PyQt6.QtCore import QTimer

class MainWindow(QMainWindow):
    def __init__(self, username, full_name, role):
        super().__init__()
        self.username = username
        self.full_name = full_name
        self.role = role
        
        self.setWindowTitle("نظام إدارة المراسلات الذكي")
        self.resize(800, 600)
        self.setup_ui()
        
        # التحقق من المتابعة التلقائية
        QTimer.singleShot(1000, self.check_followup)

    def setup_ui(self):
        # شريط الأدوات
        toolbar = QToolBar()
        self.addToolBar(toolbar)
        
        # زر الخروج
        btn_logout = QPushButton("خروج")
        btn_logout.clicked.connect(self.logout)
        toolbar.addWidget(btn_logout)

        # المحتوى الرئيسي
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # معلومات المستخدم
        user_info = QLabel(f"👨‍💼 المستخدم: {self.full_name} ({self.role})")
        user_info.setStyleSheet("font-size: 14px; color: #26a269; margin: 10px;")
        layout.addWidget(user_info)

        # تنبيه المتابعة
        self.followup_label = QLabel("🔍 جاري التحقق من المتابعة...")
        self.followup_label.setStyleSheet("background-color: #fff0c0; padding: 10px; border-radius: 5px;")
        self.followup_label.setWordWrap(True)
        layout.addWidget(self.followup_label)

        # العنوان
        title = QLabel("🎉 مرحباً بك في نظام إدارة المراسلات!")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a5fb4;")
        layout.addWidget(title)

        # أزرار الواجهة
        btn_incoming = QPushButton("📥 كتاب وارد جديد")
        btn_incoming.clicked.connect(lambda: self.open_letter_form("وارد"))
        btn_outgoing = QPushButton("📤 كتاب صادر جديد")
        btn_outgoing.clicked.connect(lambda: self.open_letter_form("صادر"))
        btn_search = QPushButton("🔎 بحث عن كتاب")
        btn_search.clicked.connect(self.open_search)
        btn_reports = QPushButton("📊 التقارير الشهرية")
        btn_reports.clicked.connect(self.open_reports)
        
        # زر إدارة الجهات
        btn_entities = QPushButton("🏢 إدارة الجهات")
        btn_entities.clicked.connect(self.open_entity_manager)
        
        # زر إدارة المستخدمين (فقط للمدير)
        btn_users = QPushButton("👥 إدارة المستخدمين")
        btn_users.clicked.connect(self.open_user_management)
        if self.role != "admin":
            btn_users.setEnabled(False)
            btn_users.setText("👥 إدارة المستخدمين (مدير فقط)")

        layout.addWidget(btn_incoming)
        layout.addWidget(btn_outgoing)
        layout.addWidget(btn_search)
        layout.addWidget(btn_reports)
        layout.addWidget(btn_entities)
        layout.addWidget(btn_users)

        # رسالة ترحيبية
        info = QLabel("النظام قيد التطوير - النسخة التجリアル")
        info.setStyleSheet("color: gray; margin-top: 20px;")
        layout.addWidget(info)

    def check_followup(self):
        """التحقق من المتابعة التلقائية"""
        try:
            from modules.followup_utils import check_overdue_letters, format_followup_alert
            
            overdue_books = check_overdue_letters()
            
            if overdue_books:
                alert_msg = format_followup_alert(overdue_books)
                self.followup_label.setText(alert_msg)
                self.followup_label.setStyleSheet("background-color: #ffcccc; padding: 10px; border-radius: 5px;")
            else:
                self.followup_label.setText("✅ لا توجد كتب متأخرة تحتاج رد")
                self.followup_label.setStyleSheet("background-color: #c0f0c0; padding: 10px; border-radius: 5px;")
                
        except Exception as e:
            self.followup_label.setText(f"❌ خطأ في التحقق من المتابعة: {str(e)}")
            self.followup_label.setStyleSheet("background-color: #ffcccc; padding: 10px; border-radius: 5px;")

    def open_letter_form(self, letter_type):
        """فتح نموذج إدخال كتاب"""
        from modules.letter_form import LetterForm
        form = LetterForm(mode="new", letter_type=letter_type, parent=self)
        if form.exec() == QDialog.DialogCode.Accepted:
            self.check_followup()

    def open_search(self):
        """فتح نافذة البحث"""
        from modules.search_window import SearchWindow
        search_window = SearchWindow()
        search_window.exec()

    def open_reports(self):
        """فتح نافذة التقارير"""
        from modules.reports import MonthlyReport
        try:
            report_window = MonthlyReport()
            report_window.exec()
        except:
            QMessageBox.information(self, "قيد التطوير", "ميزة التقارير قيد التطوير")

    def open_entity_manager(self):
        """فتح إدارة الجهات"""
        from modules.entity_manager import EntityManager
        entity_window = EntityManager()
        entity_window.exec()

    def open_user_management(self):
        """فتح إدارة المستخدمين"""
        from modules.user_management import UserManagement
        user_window = UserManagement(self.role)
        user_window.exec()

    def logout(self):
        reply = QMessageBox.question(
            self, "تأكيد الخروج",
            "هل أنت متأكد من تسجيل الخروج؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.close()
            from main import show_main_window
            from modules.auth import AuthWindow
            auth_window = AuthWindow(show_main_window)
            auth_window.show()