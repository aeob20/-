# modules/entity_manager.py
# إدارة الجهات بذكاء
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QInputDialog
)
from PyQt6.QtCore import Qt

from modules.db_utils import DB_PATH, get_all_entities

class EntityManager(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("إدارة الجهات")
        self.resize(800, 500)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # --- إضافة جهة جديدة ---
        add_layout = QHBoxLayout()
        add_layout.addWidget(QLabel("اسم الجهة الجديدة:"))
        self.entity_input = QLineEdit()
        self.entity_input.setPlaceholderText("مثال: وزارة الصحة")
        add_layout.addWidget(self.entity_input)
        
        btn_add = QPushButton("➕ إضافة جهة")
        btn_add.clicked.connect(self.add_entity)
        add_layout.addWidget(btn_add)
        
        layout.addLayout(add_layout)

        # --- جدول الجهات ---
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["اسم الجهة", "عدد الاستخدامات", "الإجراءات"])
        layout.addWidget(self.table)

        # زر التحديث
        btn_refresh = QPushButton("تحديث القائمة")
        btn_refresh.clicked.connect(self.load_entities)
        layout.addWidget(btn_refresh)

        self.setLayout(layout)
        self.load_entities()

    def load_entities(self):
        """تحميل قائمة الجهات مع إحصائيات الاستخدام"""
        try:
            from sqlite3 import connect
            conn = connect(DB_PATH)
            
            # جلب الجهات مع عدد الاستخدامات
            cursor = conn.execute("""
                SELECT e.name, 
                       (SELECT COUNT(*) FROM incoming_letters WHERE source_entity = e.name) +
                       (SELECT COUNT(*) FROM outgoing_letters WHERE source_entity = e.name) +
                       (SELECT COUNT(*) FROM outgoing_letters WHERE destination_entity = e.name) as usage_count
                FROM entities e
                ORDER BY usage_count DESC, e.name
            """)
            
            entities = cursor.fetchall()
            conn.close()

            self.table.setRowCount(len(entities))
            self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

            for row_idx, (name, usage_count) in enumerate(entities):
                # اسم الجهة
                name_item = QTableWidgetItem(name)
                self.table.setItem(row_idx, 0, name_item)
                
                # عدد الاستخدامات
                usage_item = QTableWidgetItem(str(usage_count))
                usage_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_idx, 1, usage_item)
                
                # أزرار الإجراءات
                actions_widget = self.create_actions_widget(name)
                self.table.setCellWidget(row_idx, 2, actions_widget)

            self.table.resizeColumnsToContents()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل الجهات:\n{str(e)}")

    def create_actions_widget(self, entity_name):
        """إنشاء أزرار الإجراءات لكل جهة"""
        from PyQt6.QtWidgets import QWidget, QHBoxLayout
        
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(5, 2, 5, 2)
        
        # زر تعديل الاسم
        btn_edit = QPushButton("✏️ تعديل")
        btn_edit.clicked.connect(lambda: self.edit_entity(entity_name))
        btn_edit.setStyleSheet("background-color: #3584e4; color: white;")
        
        # زر حذف
        btn_delete = QPushButton("🗑️ حذف")
        btn_delete.clicked.connect(lambda: self.delete_entity(entity_name))
        btn_delete.setStyleSheet("background-color: #c01c28; color: white;")
        
        layout.addWidget(btn_edit)
        layout.addWidget(btn_delete)
        layout.addStretch()
        
        return widget

    def add_entity(self):
        """إضافة جهة جديدة"""
        try:
            name = self.entity_input.text().strip()
            if not name:
                QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم الجهة")
                return

            from modules.db_utils import add_entity
            if add_entity(name):
                QMessageBox.information(self, "نجاح", "تم إضافة الجهة بنجاح")
                self.entity_input.clear()
                self.load_entities()
            else:
                QMessageBox.warning(self, "تحذير", "الجهة موجودة مسبقاً")
                
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة الجهة:\n{str(e)}")

    def edit_entity(self, old_name):
        """تعديل اسم جهة"""
        new_name, ok = QInputDialog.getText(
            self,
            "تعديل الجهة",
            "أدخل الاسم الجديد:",
            text=old_name
        )
        
        if ok and new_name.strip() and new_name.strip() != old_name:
            try:
                from sqlite3 import connect
                conn = connect(DB_PATH)
                
                # التحقق من عدم تكرار الاسم الجديد
                cursor = conn.execute("SELECT * FROM entities WHERE name = ?", (new_name.strip(),))
                if cursor.fetchone():
                    QMessageBox.warning(self, "تحذير", "الاسم الجديد موجود مسبقاً")
                    conn.close()
                    return
                
                # تحديث الاسم في جدول الجهات
                conn.execute("UPDATE entities SET name = ? WHERE name = ?", (new_name.strip(), old_name))
                
                # تحديث الاسم في جداول الكتب
                conn.execute("UPDATE incoming_letters SET source_entity = ? WHERE source_entity = ?", (new_name.strip(), old_name))
                conn.execute("UPDATE outgoing_letters SET source_entity = ? WHERE source_entity = ?", (new_name.strip(), old_name))
                conn.execute("UPDATE outgoing_letters SET destination_entity = ? WHERE destination_entity = ?", (new_name.strip(), old_name))
                
                conn.commit()
                conn.close()
                
                QMessageBox.information(self, "نجاح", "تم تعديل اسم الجهة بنجاح")
                self.load_entities()
                
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل في تعديل الجهة:\n{str(e)}")

    def delete_entity(self, name):
        """حذف جهة"""
        try:
            # التحقق من الاستخدام
            from sqlite3 import connect
            conn = connect(DB_PATH)
            
            # التحقق من عدد الكتب المرتبطة
            cursor = conn.execute("""
                SELECT COUNT(*) FROM (
                    SELECT id FROM incoming_letters WHERE source_entity = ?
                    UNION ALL
                    SELECT id FROM outgoing_letters WHERE source_entity = ?
                    UNION ALL
                    SELECT id FROM outgoing_letters WHERE destination_entity = ?
                )
            """, (name, name, name))
            
            usage_count = cursor.fetchone()[0]
            conn.close()
            
            if usage_count > 0:
                reply = QMessageBox.question(
                    self,
                    "تأكيد الحذف",
                    f"الجهة '{name}' مستخدمة في {usage_count} كتاب.\nهل تريد الحذف رغم ذلك؟",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            
            # الحذف
            conn = connect(DB_PATH)
            conn.execute("DELETE FROM entities WHERE name = ?", (name,))
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "نجاح", "تم حذف الجهة بنجاح")
            self.load_entities()
            
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في حذف الجهة:\n{str(e)}")