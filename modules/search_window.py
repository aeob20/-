# modules/search_window.py
# نظام البحث عن الكتب مع تعديل وحذف - نسخة آمنة
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QDateEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QMessageBox, QWidget
)
from PyQt6.QtCore import QDate, Qt
import sqlite3
import os

from modules.db_utils import DB_PATH

class SearchWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("بحث عن الكتب")
        self.resize(1200, 600)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # --- نموذج البحث ---
        search_group = QHBoxLayout()
        
        # رقم الكتاب
        search_group.addWidget(QLabel("رقم الكتاب:"))
        self.letter_number = QLineEdit()
        self.letter_number.setPlaceholderText("مثال: و/0001 أو ص/0001")
        search_group.addWidget(self.letter_number)
        
        # الجهة المصدرة
        search_group.addWidget(QLabel("الجهة:"))
        self.source_entity = QLineEdit()
        self.source_entity.setPlaceholderText("اسم الجهة")
        search_group.addWidget(self.source_entity)
        
        # التاريخ من
        search_group.addWidget(QLabel("من تاريخ:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        search_group.addWidget(self.date_from)
        
        # التاريخ إلى
        search_group.addWidget(QLabel("إلى تاريخ:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        search_group.addWidget(self.date_to)
        
        # زر البحث
        btn_search = QPushButton("🔎 بحث")
        btn_search.clicked.connect(self.perform_search)
        search_group.addWidget(btn_search)
        
        layout.addLayout(search_group)

        # --- جدول النتائج ---
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "النوع", "رقم الكتاب", "الجهة المصدرة", "التاريخ", 
            "الشخص المعنى", "الإجراءات", "المعرف"
        ])
        self.table.setColumnHidden(6, True)
        self.table.doubleClicked.connect(self.show_letter_details)
        layout.addWidget(self.table)

        # زر تحديث
        btn_refresh = QPushButton("تحديث")
        btn_refresh.clicked.connect(self.perform_search)
        layout.addWidget(btn_refresh)

        self.setLayout(layout)
        self.perform_search()

    def perform_search(self):
        """تنفيذ البحث"""
        try:
            letter_num = self.letter_number.text().strip()
            source = self.source_entity.text().strip()
            date_from = self.date_from.date().toString("yyyy-MM-dd")
            date_to = self.date_to.date().toString("yyyy-MM-dd")

            self.table.setRowCount(0)

            conn = sqlite3.connect(DB_PATH)
            results = []

            # البحث في الوارد
            query_incoming = """
                SELECT 'وارد' as type, id, letter_number, source_entity, letter_date, related_person
                FROM incoming_letters WHERE 1=1
            """
            params_incoming = []

            if letter_num:
                query_incoming += " AND letter_number LIKE ?"
                params_incoming.append(f"%{letter_num}%")
            if source:
                query_incoming += " AND source_entity LIKE ?"
                params_incoming.append(f"%{source}%")
            query_incoming += " AND letter_date BETWEEN ? AND ?"
            params_incoming.extend([date_from, date_to])

            cursor_incoming = conn.execute(query_incoming, params_incoming)
            results.extend(cursor_incoming.fetchall())

            # البحث في الصادر
            query_outgoing = """
                SELECT 'صادر' as type, id, letter_number, source_entity, letter_date, related_person
                FROM outgoing_letters WHERE 1=1
            """
            params_outgoing = []

            if letter_num:
                query_outgoing += " AND letter_number LIKE ?"
                params_outgoing.append(f"%{letter_num}%")
            if source:
                query_outgoing += " AND source_entity LIKE ?"
                params_outgoing.append(f"%{source}%")
            query_outgoing += " AND letter_date BETWEEN ? AND ?"
            params_outgoing.extend([date_from, date_to])

            cursor_outgoing = conn.execute(query_outgoing, params_outgoing)
            results.extend(cursor_outgoing.fetchall())

            conn.close()

            # عرض النتائج
            self.table.setRowCount(len(results))
            for row_idx, row in enumerate(results):
                # عرض البيانات الأساسية
                for col_idx, value in enumerate(row[2:6]):
                    item = QTableWidgetItem(str(value))
                    if col_idx == 0:
                        item.setData(Qt.ItemDataRole.UserRole, {
                            "type": row[0],
                            "id": row[1]
                        })
                    self.table.setItem(row_idx, col_idx, item)
                
                # عمود الإجراءات
                actions_widget = self.create_actions_widget(row[0], row[1])
                self.table.setCellWidget(row_idx, 5, actions_widget)
                
                # حفظ المعرف في العمود المخفي
                id_item = QTableWidgetItem(str(row[1]))
                self.table.setItem(row_idx, 6, id_item)

            self.table.resizeColumnsToContents()
            
        except Exception as e:
            print(f"خطأ في البحث: {str(e)}")
            QMessageBox.warning(self, "تحذير", "حدث خطأ في البحث")

    def create_actions_widget(self, letter_type, letter_id):
        """إنشاء أزرار الإجراءات"""
        try:
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(5, 2, 5, 2)
            
            btn_edit = QPushButton("✏️ تعديل")
            btn_edit.clicked.connect(lambda: self.edit_letter(letter_type, letter_id))
            btn_edit.setStyleSheet("background-color: #3584e4; color: white;")
            
            btn_delete = QPushButton("🗑️ حذف")
            btn_delete.clicked.connect(lambda: self.delete_letter(letter_type, letter_id))
            btn_delete.setStyleSheet("background-color: #c01c28; color: white;")
            
            layout.addWidget(btn_edit)
            layout.addWidget(btn_delete)
            layout.addStretch()
            
            return widget
        except:
            # في حالة الخطأ نرجع زر بسيط
            widget = QWidget()
            layout = QHBoxLayout(widget)
            btn = QPushButton("إجراءات")
            layout.addWidget(btn)
            return widget

    def edit_letter(self, letter_type, letter_id):
        """تعديل كتاب"""
        try:
            from modules.letter_form import LetterForm
            form = LetterForm(mode="edit", letter_id=letter_id, letter_type=letter_type, parent=self)
            if form.exec() == QDialog.DialogCode.Accepted:
                self.perform_search()
        except Exception as e:
            print(f"خطأ في التعديل: {str(e)}")
            QMessageBox.warning(self, "تحذير", "حدث خطأ في عملية التعديل")

    def delete_letter(self, letter_type, letter_id):
        """حذف كتاب"""
        try:
            reply = QMessageBox.question(
                self,
                "تأكيد الحذف",
                f"هل أنت متأكد من حذف هذا الكتاب؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                conn = sqlite3.connect(DB_PATH)
                table = "incoming_letters" if letter_type == "وارد" else "outgoing_letters"
                
                cursor = conn.execute(f"DELETE FROM {table} WHERE id = ?", (letter_id,))
                if cursor.rowcount > 0:
                    conn.commit()
                    QMessageBox.information(self, "نجاح", "تم حذف الكتاب بنجاح.")
                    self.perform_search()
                else:
                    QMessageBox.warning(self, "تحذير", "لم يتم العثور على الكتاب.")
                
                conn.close()
        except Exception as e:
            print(f"خطأ في الحذف: {str(e)}")
            QMessageBox.critical(self, "خطأ", "حدث خطأ في عملية الحذف")

    def show_letter_details(self):
        """عرض تفاصيل الكتاب"""
        try:
            current_row = self.table.currentRow()
            if current_row >= 0:
                item = self.table.item(current_row, 0)
                if item and item.data(Qt.ItemDataRole.UserRole):
                    data = item.data(Qt.ItemDataRole.UserRole)
                    letter_type = data.get("type", "غير معروف")
                    letter_id = data.get("id", 0)
                    
                    # فتح نافذة بسيطة
                    from modules.letter_details import LetterDetails
                    details_window = LetterDetails(letter_type, letter_id)
                    details_window.exec()
        except Exception as e:
            print(f"خطأ في عرض التفاصيل: {str(e)}")
            # ما نوقف البرنامج
            pass