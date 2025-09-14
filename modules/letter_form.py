# modules/letter_form.py
# نموذج إدخال/تعديل كتاب مع بحث ذكي عن الجهات
# مير كودكس 🇮🇶
import os
import sqlite3
import shutil
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QDateEdit, QPushButton, QFileDialog, QMessageBox,
    QCheckBox, QGroupBox, QGridLayout, QTextEdit, QCompleter, QInputDialog
)
from PyQt6.QtCore import QDate, Qt
from modules.db_utils import DB_PATH, BOOKS_FOLDER, get_all_entities, find_similar_entities, add_entity

class LetterForm(QDialog):
    def __init__(self, mode="new", letter_id=None, letter_type=None, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.letter_id = letter_id
        self.letter_type = letter_type
        self.folder_path = None
        self.init_ui()
        if mode == "edit" and letter_id:
            self.load_data()
        else:
            next_id = self.get_next_id()
            prefix = "ص" if self.letter_type == "صادر" else "و"
            self.letter_number.setText(f"{prefix}/{next_id:04d}")
            if letter_type == "صادر":
                self.type_combo.setCurrentText("صادر")
                self.toggle_fields()
    
    def get_next_id(self):
        """حساب الرقم التسلسلي التالي حسب النوع"""
        conn = sqlite3.connect(DB_PATH)
        table = "outgoing_letters" if self.letter_type == "صادر" else "incoming_letters"
        cursor = conn.execute(f"SELECT MAX(id) FROM {table}")
        result = cursor.fetchone()
        max_id = result[0] if result and result[0] else 0
        conn.close()
        return max_id + 1
    
    def init_ui(self):
        self.setWindowTitle("إدخال / تعديل كتاب")
        self.resize(650, 800)
        layout = QVBoxLayout()
        
        # --- نوع الكتاب ---
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("🔹 نوع الكتاب:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["وارد", "صادر"])
        if self.letter_type:
            self.type_combo.setCurrentText(self.letter_type)
        self.type_combo.currentTextChanged.connect(self.toggle_fields)
        type_layout.addWidget(self.type_combo)
        layout.addLayout(type_layout)
        
        # --- تفاصيل الكتاب ---
        form_group = QGroupBox("📚 تفاصيل الكتاب")
        form_layout = QGridLayout()
        
        # الرقم التسلسلي
        self.letter_number = QLineEdit()
        self.letter_number.setReadOnly(True)
        form_layout.addWidget(QLabel("الرقم التسلسلي:"), 0, 0)
        form_layout.addWidget(self.letter_number, 0, 1)
        
        # الجهة المصدرة مع البحث الذكي
        source_layout = QHBoxLayout()
        self.source = QComboBox()
        self.source.setEditable(True)
        self.source.setPlaceholderText("اختر أو اكتب الجهة المصدرة")
        self.load_entities_into_combo(self.source)
        self.source.editTextChanged.connect(self.check_similar_entities)
        source_layout.addWidget(QLabel("الجهة المصدرة:"))
        source_layout.addWidget(self.source, 1)
        
        # زر إضافة جهة جديدة
        btn_add_entity = QPushButton("➕")
        btn_add_entity.clicked.connect(lambda: self.add_new_entity(self.source))
        btn_add_entity.setMaximumWidth(30)
        source_layout.addWidget(btn_add_entity)
        form_layout.addLayout(source_layout, 1, 0, 1, 2)
        
        # الجهة المستلمة (تظهر فقط في الصادر)
        self.dest_label = QLabel("الجهة المستلمة:")
        dest_layout = QHBoxLayout()
        self.destination = QComboBox()
        self.destination.setEditable(True)
        self.destination.setPlaceholderText("اختر أو اكتب الجهة المستلمة")
        self.load_entities_into_combo(self.destination)
        self.destination.editTextChanged.connect(lambda text: self.check_similar_entities_dest(text))
        dest_layout.addWidget(self.dest_label)
        dest_layout.addWidget(self.destination, 1)
        btn_add_dest = QPushButton("➕")
        btn_add_dest.clicked.connect(lambda: self.add_new_entity(self.destination))
        btn_add_dest.setMaximumWidth(30)
        dest_layout.addWidget(btn_add_dest)
        form_layout.addLayout(dest_layout, 2, 0, 1, 2)
        
        # التاريخ
        self.date = QDateEdit()
        self.date.setDate(QDate.currentDate())
        self.date.setCalendarPopup(True)
        form_layout.addWidget(QLabel("تاريخ الكتاب:"), 3, 0)
        form_layout.addWidget(self.date, 3, 1)
        
        # الشخص المعنى
        self.person = QLineEdit()
        form_layout.addWidget(QLabel("الشخص المعنى:"), 4, 0)
        form_layout.addWidget(self.person, 4, 1)
        
        # محتوى مختصر
        self.summary = QTextEdit()
        self.summary.setMaximumHeight(60)
        form_layout.addWidget(QLabel("محتوى مختصر:"), 5, 0)
        form_layout.addWidget(self.summary, 5, 1)
        
        # --- نظام المتابعة ---
        followup_group = QGroupBox("🔔 نظام المتابعة")
        followup_layout = QGridLayout()
        
        # الأهمية
        followup_layout.addWidget(QLabel("الأهمية:"), 0, 0)
        self.importance_combo = QComboBox()
        self.importance_combo.addItems(["عادي", "مهم", "عاجل"])
        followup_layout.addWidget(self.importance_combo, 0, 1)
        
        # هل يحتاج متابعة؟
        self.follow_up_check = QCheckBox("يحتاج متابعة؟")
        self.follow_up_check.stateChanged.connect(self.toggle_follow_up_date)
        followup_layout.addWidget(self.follow_up_check, 1, 0, 1, 2)
        
        # تاريخ المتابعة
        followup_layout.addWidget(QLabel("تاريخ المتابعة:"), 2, 0)
        self.follow_up_date = QDateEdit()
        self.follow_up_date.setCalendarPopup(True)
        self.follow_up_date.setDate(QDate.currentDate().addDays(7))
        followup_layout.addWidget(self.follow_up_date, 2, 1)
        followup_group.setLayout(followup_layout)
        form_layout.addWidget(followup_group, 6, 0, 1, 2)
        
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)
        
        # --- اختيار المجلد ---
        folder_layout = QHBoxLayout()
        btn_folder = QPushButton("📁 اختيار مجلد الصور")
        btn_folder.clicked.connect(self.select_folder)
        self.folder_label = QLabel("لم يتم اختيار مجلد")
        folder_layout.addWidget(btn_folder)
        folder_layout.addWidget(self.folder_label)
        layout.addLayout(folder_layout)
        
        # --- أزرار الحفظ والإلغاء ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        save_btn = QPushButton("💾 حفظ الكتاب")
        save_btn.clicked.connect(self.save_letter)
        save_btn.setStyleSheet("background-color: #26a269; color: white; font-weight: bold;")
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.clicked.connect(self.close)
        cancel_btn.setStyleSheet("background-color: #c01c28; color: white;")
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.toggle_fields()
    
    def load_entities_into_combo(self, combo):
        """تحميل الجهات في القائمة المنسدلة"""
        try:
            entities = get_all_entities()
            combo.clear()
            combo.addItems(entities)
            completer = QCompleter(entities)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            combo.setCompleter(completer)
        except Exception:
            pass
    
    def check_similar_entities(self, text):
        """التحقق من الجهات المشابهة عند الكتابة"""
        if len(text.strip()) > 2:
            similar = find_similar_entities(text.strip())
            if similar:
                best_match, similarity = similar[0]
                if similarity > 0.8:
                    msg = QMessageBox.question(
                        self, "هل تقصد؟",
                        f"هل تقصد الجهة التالية؟\n\n{best_match}\n\n(التشابه: {similarity:.1%})",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if msg == QMessageBox.StandardButton.Yes:
                        self.source.setEditText(best_match)
    
    def check_similar_entities_dest(self, text):
        """التحقق من الجهات المشابهة لجهة المستلمة"""
        if len(text.strip()) > 2:
            similar = find_similar_entities(text.strip())
            if similar:
                best_match, similarity = similar[0]
                if similarity > 0.8:
                    msg = QMessageBox.question(
                        self, "هل تقصد؟",
                        f"هل تقصد الجهة التالية؟\n\n{best_match}\n\n(التشابه: {similarity:.1%})",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if msg == QMessageBox.StandardButton.Yes:
                        self.destination.setEditText(best_match)
    
    def add_new_entity(self, combo):
        """إضافة جهة جديدة"""
        entity_name, ok = QInputDialog.getText(self, "إضافة جهة جديدة", "أدخل اسم الجهة:")
        if ok and entity_name.strip():
            if add_entity(entity_name.strip()):
                self.load_entities_into_combo(combo)
                combo.setEditText(entity_name.strip())
                QMessageBox.information(self, "نجاح", "تم إضافة الجهة بنجاح")
            else:
                QMessageBox.warning(self, "تحذير", "الجهة موجودة مسبقاً أو حدث خطأ")
    
    def toggle_fields(self):
        """إظهار/إخفاء الحقول حسب نوع الكتاب"""
        is_outgoing = (self.type_combo.currentText() == "صادر")
        self.dest_label.setVisible(is_outgoing)
        self.destination.setVisible(is_outgoing)
        self.follow_up_date.setVisible(self.follow_up_check.isChecked())
    
    def toggle_follow_up_date(self):
        """إظهار تاريخ المتابعة إذا تم التأشير"""
        visible = self.follow_up_check.isChecked()
        self.follow_up_date.setVisible(visible)
    
    def select_folder(self):
        """اختيار مجلد يحتوي الصور"""
        folder = QFileDialog.getExistingDirectory(self, "اختر مجلد يحتوي صور الكتاب")
        if folder and os.path.isdir(folder):
            images = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if not images:
                QMessageBox.warning(self, "تحذير", "هذا المجلد لا يحتوي صور.")
                return
            self.folder_path = folder
            self.folder_label.setText(f"📁 {len(images)} صورة تم اختيارها")
    
    def load_data(self):
        """تحميل بيانات الكتاب للتعديل"""
        try:
            table = "incoming_letters" if self.letter_type == "وارد" else "outgoing_letters"
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute(f"""
                SELECT letter_number, source_entity, destination_entity,
                       letter_date, related_person, content_summary,
                       folder_path, follow_up_required, follow_up_date,
                       importance
                FROM {table} WHERE id = ?
            """, (self.letter_id,))
            row = cursor.fetchone()
            conn.close()
            if not row:
                QMessageBox.critical(self, "خطأ", "الكتاب غير موجود.")
                self.close()
                return
            
            self.letter_number.setText(row[0])
            self.source.setEditText(row[1] or "")
            self.destination.setEditText(row[2] or "")
            self.date.setDate(QDate.fromString(row[3], "yyyy-MM-dd"))
            self.person.setText(row[4] or "")
            self.summary.setPlainText(row[5] or "")
            
            if row[7]:  # follow_up_required
                self.follow_up_check.setChecked(True)
                if row[8]:
                    self.follow_up_date.setDate(QDate.fromString(row[8], "yyyy-MM-dd"))
                    self.follow_up_date.setVisible(True)
            
            if row[9]:
                self.importance_combo.setCurrentText(row[9])
            
            self.folder_path = row[6]
            if self.folder_path and os.path.exists(self.folder_path):
                images = [f for f in os.listdir(self.folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                self.folder_label.setText(f"📁 {len(images)} صورة محملة")
            
            self.toggle_fields()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التحميل: {str(e)}")
    
    def save_letter(self):
        """حفظ الكتاب (جديد أو معدّل)"""
        # ✅ الحصول على النصوص بشكل صحيح
        source_text = self.source.currentText().strip() if self.source.currentText() else ""
        destination_text = self.destination.currentText().strip() if self.destination.isVisible() and self.destination.currentText() else ""
        
        # ✅ التحقق من الإدخال
        if not source_text:
            QMessageBox.warning(self, "تحذير", "يرجى إدخال الجهة المصدرة.")
            return
            
        # إضافة الجهات الجديدة تلقائياً
        add_entity(source_text)
        if destination_text and self.type_combo.currentText() == "صادر":
            add_entity(destination_text)
        
        full_number = self.letter_number.text().strip()
        letter_number = full_number.split("/", 1)[1] if "/" in full_number else full_number
        
        letter_date = self.date.date().toString("yyyy-MM-dd")
        person = self.person.text().strip()
        summary = self.summary.toPlainText().strip()
        follow_up = self.follow_up_check.isChecked()
        follow_up_date = self.follow_up_date.date().toString("yyyy-MM-dd") if follow_up else None
        importance = self.importance_combo.currentText()
        
        # ✅ التحقق من مجلد الصور
        if not self.folder_path:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مجلد الصور.")
            return
        
        # إنشاء مجلد للكتاب
        type_abbr = "و" if self.type_combo.currentText() == "وارد" else "ص"
        clean_source = "".join(c for c in source_text if c.isalnum() or c in " _-")[:20]
        folder_name = f"{full_number}_{type_abbr}_{clean_source}"
        target_folder = os.path.join(BOOKS_FOLDER, folder_name)
        
        # نسخ الصور للمجلد الجديد فقط إذا كان جديد أو مسار المجلد تغير
        if self.mode == "new" or (self.mode == "edit" and self.folder_path != target_folder):
            os.makedirs(target_folder, exist_ok=True)
            for file in os.listdir(self.folder_path):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    src = os.path.join(self.folder_path, file)
                    dst = os.path.join(target_folder, file)
                    shutil.copy2(src, dst)
        
        # تحديد الجدول الصحيح
        table = "incoming_letters" if self.type_combo.currentText() == "وارد" else "outgoing_letters"
        
        try:
            conn = sqlite3.connect(DB_PATH)
            if self.mode == "new":
                conn.execute(f"""
                    INSERT INTO {table} (
                        letter_number, source_entity, destination_entity,
                        letter_date, related_person, content_summary,
                        folder_path, follow_up_required, follow_up_date,
                        importance
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    full_number, 
                    source_text, 
                    destination_text if self.type_combo.currentText() == "صادر" else None, 
                    letter_date, 
                    person or None, 
                    summary or None,
                    target_folder, 
                    follow_up, 
                    follow_up_date, 
                    importance
                ))
            else:
                # تحديث الكتاب الحالي
                conn.execute(f"""
                    UPDATE {table} SET
                        source_entity=?, 
                        destination_entity=?, 
                        letter_date=?, 
                        related_person=?, 
                        content_summary=?, 
                        folder_path=?, 
                        follow_up_required=?, 
                        follow_up_date=?, 
                        importance=?
                    WHERE id=?
                """, (
                    source_text,
                    destination_text if self.type_combo.currentText() == "صادر" else None,
                    letter_date,
                    person or None,
                    summary or None,
                    target_folder,
                    follow_up,
                    follow_up_date,
                    importance,
                    self.letter_id
                ))
            conn.commit()
            conn.close()
            QMessageBox.information(self, "نجاح", "تم حفظ الكتاب بنجاح.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "فشل", f"خطأ في الحفظ: {str(e)}")

    def exec(self):
        """دعم exec() للنظام"""
        return super().exec()