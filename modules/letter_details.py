# modules/letter_details.py
# تفاصيل الكتاب مع زر الطباعة
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QTextEdit, QMessageBox
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
import sqlite3
import os

from modules.db_utils import DB_PATH
from modules.print_utils import print_letter_to_pdf, print_letter_direct

class LetterDetails(QDialog):
    def __init__(self, letter_type, letter_id):
        super().__init__()
        self.letter_type = letter_type
        self.letter_id = letter_id
        self.setWindowTitle(f"تفاصيل الكتاب - {letter_type}")
        self.resize(600, 550)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # جلب بيانات الكتاب
        data = self.load_letter_data()
        
        if not data:
            layout.addWidget(QLabel("❌ لم يتم العثور على الكتاب"))
        else:
            # حفظ البيانات للاستخدام في الطباعة
            self.current_data = {
                'letter_number': data[0],
                'source_entity': data[1],
                'letter_date': data[2],
                'type': self.letter_type,
                'folder_path': data[5] if len(data) > 5 else None
            }
            
            # عرض المعلومات الأساسية
            layout.addWidget(QLabel(f"📱 نوع الكتاب: {self.letter_type}"))
            layout.addWidget(QLabel(f"🔢 رقم الكتاب: {data[0]}"))
            layout.addWidget(QLabel(f"🏢 الجهة المصدرة: {data[1]}"))
            layout.addWidget(QLabel(f"📅 التاريخ: {data[2]}"))
            
            # إذا كان هناك شخص معنى
            if len(data) > 3 and data[3]:
                layout.addWidget(QLabel(f"👤 الشخص المعنى: {data[3]}"))
            
            # إذا كان هناك محتوى مختصر
            if len(data) > 4 and data[4]:
                layout.addWidget(QLabel("📄 المحتوى المختصر:"))
                summary_text = QTextEdit()
                summary_text.setPlainText(data[4])
                summary_text.setReadOnly(True)
                summary_text.setMaximumHeight(100)
                layout.addWidget(summary_text)

            # عرض معلومات الصور
            if len(data) > 5 and data[5]:  # folder_path
                self.show_image_info(layout, data[5])

        # أزرار الطباعة والإجراءات
        self.setup_action_buttons(layout)

        # زر الإغلاق
        btn_close = QPushButton("إغلاق")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

        self.setLayout(layout)

    def show_image_info(self, layout, folder_path):
        """عرض معلومات الصور"""
        try:
            if os.path.exists(folder_path):
                images = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                if images:
                    layout.addWidget(QLabel(f"📸 عدد الصور: {len(images)}"))
                else:
                    layout.addWidget(QLabel("❌ لا توجد صور في المجلد"))
            else:
                layout.addWidget(QLabel("❌ مجلد الصور غير موجود"))
        except Exception as e:
            layout.addWidget(QLabel(f"❌ خطأ في فحص الصور: {str(e)}"))

    def setup_action_buttons(self, layout):
        """إعداد أزرار الإجراءات"""
        actions_layout = QHBoxLayout()
        
        # زر طباعة كـ PDF
        btn_print_pdf = QPushButton("🖨️ طباعة كـ PDF")
        btn_print_pdf.clicked.connect(self.print_to_pdf)
        btn_print_pdf.setStyleSheet("background-color: #26a269; color: white;")
        
        # زر طباعة مباشرة
        btn_print_direct = QPushButton("🖨️ طباعة مباشرة")
        btn_print_direct.clicked.connect(self.print_direct)
        btn_print_direct.setStyleSheet("background-color: #3584e4; color: white;")
        
        actions_layout.addWidget(btn_print_pdf)
        actions_layout.addWidget(btn_print_direct)
        actions_layout.addStretch()
        
        layout.addLayout(actions_layout)

    def print_to_pdf(self):
        """طباعة الكتاب كـ PDF"""
        try:
            folder_path = self.current_data.get('folder_path')
            if not folder_path or not os.path.exists(folder_path):
                QMessageBox.warning(self, "تحذير", "مجلد الصور غير موجود")
                return

            images = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if not images:
                QMessageBox.warning(self, "تحذير", "لا توجد صور لطباعتها")
                return

            # استخدام دالة الطباعة من print_utils
            from modules.print_utils import print_letter_to_pdf
            
            # إنشاء مجلد الطباعة
            from modules.db_utils import PRINTED_FOLDER
            os.makedirs(PRINTED_FOLDER, exist_ok=True)
            
            # اسم ملف PDF
            pdf_name = f"{self.current_data['letter_number'].replace('/', '_')}_{self.current_data['type']}_{self.current_data['letter_date']}.pdf"
            pdf_path = os.path.join(PRINTED_FOLDER, pdf_name)

            if print_letter_to_pdf(folder_path, self.current_data, pdf_path):
                QMessageBox.information(self, "نجاح", f"تم إنشاء ملف PDF:\n{pdf_path}")
                
                # فتح الملف
                import subprocess
                import platform
                
                if platform.system() == "Windows":
                    os.startfile(pdf_path)
                else:
                    subprocess.call(["xdg-open", pdf_path])
            else:
                QMessageBox.critical(self, "خطأ", "فشل في إنشاء ملف PDF")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في الطباعة:\n{str(e)}")

    def print_direct(self):
        """طباعة مباشرة على الطابعة"""
        try:
            folder_path = self.current_data.get('folder_path')
            if not folder_path or not os.path.exists(folder_path):
                QMessageBox.warning(self, "تحذير", "مجلد الصور غير موجود")
                return

            images = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if not images:
                QMessageBox.warning(self, "تحذير", "لا توجد صور لطباعتها")
                return

            # استخدام دالة الطباعة المباشرة
            from modules.print_utils import print_letter_direct
            
            if print_letter_direct(folder_path, self.current_data):
                QMessageBox.information(self, "نجاح", "تم إرسال الطباعة إلى الطابعة")
            else:
                QMessageBox.critical(self, "خطأ", "فشل في إرسال الطباعة")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في الطباعة:\n{str(e)}")

    def load_letter_data(self):
        """تحميل بيانات الكتاب"""
        try:
            table = "incoming_letters" if self.letter_type == "وارد" else "outgoing_letters"
            conn = sqlite3.connect(DB_PATH)
            
            # جلب البيانات مع folder_path
            cursor = conn.execute(f"""
                SELECT letter_number, source_entity, letter_date, 
                       related_person, content_summary, folder_path
                FROM {table} WHERE id = ?
            """, (self.letter_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            return row
        except:
            return None