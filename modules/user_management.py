# modules/user_management.py
# إدارة المستخدمين
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QComboBox
)
from PyQt6.QtCore import Qt
import sqlite3

from modules.db_utils import DB_PATH

class UserManagement(QDialog):
    def __init__(self, current_user_role):
        super().__init__()
        self.current_user_role = current_user_role
        self.setWindowTitle("إدارة المستخدمين")
        self.resize(800, 500)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # --- إضافة مستخدم جديد ---
        if self.current_user_role == "admin":
            add_group = QHBoxLayout()
            
            add_group.addWidget(QLabel("اسم المستخدم:"))
            self.username_input = QLineEdit()
            add_group.addWidget(self.username_input)
            
            add_group.addWidget(QLabel("الاسم الكامل:"))
            self.fullname_input = QLineEdit()
            add_group.addWidget(self.fullname_input)
            
            add_group.addWidget(QLabel("كلمة المرور:"))
            self.password_input = QLineEdit()
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            add_group.addWidget(self.password_input)
            
            add_group.addWidget(QLabel("الصلاحية:"))
            self.role_combo = QComboBox()
            self.role_combo.addItems(["user", "admin"])
            add_group.addWidget(self.role_combo)
            
            btn_add = QPushButton("➕ إضافة مستخدم")
            btn_add.clicked.connect(self.add_user)
            add_group.addWidget(btn_add)
            
            layout.addLayout(add_group)

        # --- جدول المستخدمين ---
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["اسم المستخدم", "الاسم الكامل", "الصلاحية", "الإجراءات"])
        layout.addWidget(self.table)

        # زر التحديث
        btn_refresh = QPushButton("تحديث القائمة")
        btn_refresh.clicked.connect(self.load_users)
        layout.addWidget(btn_refresh)

        self.setLayout(layout)
        self.load_users()

    def load_users(self):
        """تحميل قائمة المستخدمين"""
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute("SELECT username, full_name, role FROM users ORDER BY username")
            users = cursor.fetchall()
            conn.close()

            self.table.setRowCount(len(users))
            self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

            for row_idx, user in enumerate(users):
                # عرض البيانات
                for col_idx, value in enumerate(user):
                    item = QTableWidgetItem(str(value))
                    self.table.setItem(row_idx, col_idx, item)

                # أزرار الإجراءات (فقط للمدير)
                if self.current_user_role == "admin":
                    actions_widget = self.create_actions_widget(user[0])
                    self.table.setCellWidget(row_idx, 3, actions_widget)
                else:
                    self.table.setItem(row_idx, 3, QTableWidgetItem("لا صلاحيات"))

            self.table.resizeColumnsToContents()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل المستخدمين:\n{str(e)}")

    def create_actions_widget(self, username):
        """إنشاء أزرار الإجراءات لكل مستخدم"""
        from PyQt6.QtWidgets import QWidget, QHBoxLayout
        
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(5, 2, 5, 2)
        
        # زر تعديل كلمة المرور
        btn_change_pass = QPushButton("🔑 تغيير كلمة المرور")
        btn_change_pass.clicked.connect(lambda: self.change_password(username))
        btn_change_pass.setStyleSheet("background-color: #3584e4; color: white;")
        
        # زر حذف (ما يحذف المدير نفسه)
        if username != "admin":  # منع حذف المستخدم الافتراضي
            btn_delete = QPushButton("🗑️ حذف")
            btn_delete.clicked.connect(lambda: self.delete_user(username))
            btn_delete.setStyleSheet("background-color: #c01c28; color: white;")
            layout.addWidget(btn_delete)
        
        layout.addWidget(btn_change_pass)
        layout.addStretch()
        
        return widget

    def add_user(self):
        """إضافة مستخدم جديد"""
        try:
            username = self.username_input.text().strip()
            fullname = self.fullname_input.text().strip()
            password = self.password_input.text().strip()
            role = self.role_combo.currentText()

            if not username or not fullname or not password:
                QMessageBox.warning(self, "تحذير", "يرجى ملء جميع الحقول")
                return

            # التحقق من عدم تكرار اسم المستخدم
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                QMessageBox.warning(self, "تحذير", "اسم المستخدم مسجل مسبقاً")
                conn.close()
                return

            # إضافة المستخدم
            conn.execute("""
                INSERT INTO users (username, password, full_name, role)
                VALUES (?, ?, ?, ?)
            """, (username, password, fullname, role))
            conn.commit()
            conn.close()

            QMessageBox.information(self, "نجاح", "تم إضافة المستخدم بنجاح")
            
            # تفريغ الحقول
            self.username_input.clear()
            self.fullname_input.clear()
            self.password_input.clear()
            
            # تحديث القائمة
            self.load_users()

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة المستخدم:\n{str(e)}")

    def change_password(self, username):
        """تغيير كلمة مرور المستخدم"""
        from PyQt6.QtWidgets import QInputDialog
        
        new_password, ok = QInputDialog.getText(
            self, 
            "تغيير كلمة المرور", 
            f"أدخل كلمة المرور الجديدة للمستخدم: {username}",
            QLineEdit.EchoMode.Password
        )
        
        if ok and new_password:
            try:
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET password = ? WHERE username = ?", (new_password, username))
                conn.commit()
                conn.close()
                QMessageBox.information(self, "نجاح", "تم تغيير كلمة المرور بنجاح")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل في تغيير كلمة المرور:\n{str(e)}")

    def delete_user(self, username):
        """حذف مستخدم"""
        reply = QMessageBox.question(
            self,
            "تأكيد الحذف",
            f"هل أنت متأكد من حذف المستخدم: {username}؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                conn = sqlite3.connect(DB_PATH)
                # منع حذف المستخدم الافتراضي
                if username == "admin":
                    QMessageBox.warning(self, "ممنوع", "لا يمكن حذف المستخدم الافتراضي")
                    conn.close()
                    return
                    
                conn.execute("DELETE FROM users WHERE username = ?", (username,))
                conn.commit()
                conn.close()
                
                QMessageBox.information(self, "نجاح", "تم حذف المستخدم بنجاح")
                self.load_users()
                
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل في حذف المستخدم:\n{str(e)}")