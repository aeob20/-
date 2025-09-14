# modules/reports.py
# التقارير الشهرية
# مير كودكس 🇮🇶

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QDateEdit, QMessageBox,
    QTextEdit, QFileDialog
)
from PyQt6.QtCore import QDate, Qt
import sqlite3
from datetime import datetime
import os

from modules.db_utils import DB_PATH

class MonthlyReport(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("التقرير الشهري")
        self.resize(1000, 700)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # --- اختيار الفترة ---
        period_layout = QHBoxLayout()
        period_layout.addWidget(QLabel("من تاريخ:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        period_layout.addWidget(self.date_from)
        
        period_layout.addWidget(QLabel("إلى تاريخ:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        period_layout.addWidget(self.date_to)
        
        btn_generate = QPushButton("📋 إنشاء التقرير")
        btn_generate.clicked.connect(self.generate_report)
        period_layout.addWidget(btn_generate)
        
        btn_export = QPushButton("📤 تصدير كـ PDF")
        btn_export.clicked.connect(self.export_to_pdf)
        period_layout.addWidget(btn_export)
        
        layout.addLayout(period_layout)

        # --- ملخص التقرير ---
        summary_layout = QHBoxLayout()
        
        self.incoming_count = QLabel("وارد: 0")
        self.outgoing_count = QLabel("صادر: 0")
        self.follow_up_count = QLabel("يحتاج متابعة: 0")
        
        summary_layout.addWidget(QLabel("📊 الإحصائيات:"))
        summary_layout.addWidget(self.incoming_count)
        summary_layout.addWidget(self.outgoing_count)
        summary_layout.addWidget(self.follow_up_count)
        
        layout.addLayout(summary_layout)

        # --- جدول التفاصيل ---
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "النوع", "رقم الكتاب", "الجهة", "التاريخ", "الشخص المعنى", "الحاجة متابعة"
        ])
        layout.addWidget(self.table)

        self.setLayout(layout)

    def generate_report(self):
        """إنشاء التقرير حسب الفترة المحددة"""
        date_from = self.date_from.date().toString("yyyy-MM-dd")
        date_to = self.date_to.date().toString("yyyy-MM-dd")

        conn = sqlite3.connect(DB_PATH)
        all_records = []

        # جلب الكتب الواردة
        cursor_incoming = conn.execute("""
            SELECT 'وارد' as type, letter_number, source_entity, letter_date, related_person, follow_up_required
            FROM incoming_letters 
            WHERE letter_date BETWEEN ? AND ?
            ORDER BY letter_date DESC
        """, (date_from, date_to))
        incoming_records = cursor_incoming.fetchall()
        all_records.extend(incoming_records)

        # جلب الكتب الصادرة
        cursor_outgoing = conn.execute("""
            SELECT 'صادر' as type, letter_number, source_entity, letter_date, related_person, follow_up_required
            FROM outgoing_letters 
            WHERE letter_date BETWEEN ? AND ?
            ORDER BY letter_date DESC
        """, (date_from, date_to))
        outgoing_records = cursor_outgoing.fetchall()
        all_records.extend(outgoing_records)

        conn.close()

        # تحديث الإحصائيات
        incoming_total = len([r for r in all_records if r[0] == 'وارد'])
        outgoing_total = len([r for r in all_records if r[0] == 'صادر'])
        follow_up_total = len([r for r in all_records if r[5] == 1])

        self.incoming_count.setText(f"وارد: {incoming_total}")
        self.outgoing_count.setText(f"صادر: {outgoing_total}")
        self.follow_up_count.setText(f"يحتاج متابعة: {follow_up_total}")

        # عرض التفاصيل في الجدول
        self.table.setRowCount(len(all_records))
        for row_idx, row in enumerate(all_records):
            for col_idx, value in enumerate(row[:5]):  # أول 5 أعمدة
                item = QTableWidgetItem(str(value))
                self.table.setItem(row_idx, col_idx, item)
            
            # عمود الحاجة متابعة
            follow_up_text = "نعم" if row[5] else "لا"
            follow_up_item = QTableWidgetItem(follow_up_text)
            if row[5]:
                follow_up_item.setBackground(Qt.GlobalColor.red)
                follow_up_item.setForeground(Qt.GlobalColor.white)
            self.table.setItem(row_idx, 5, follow_up_item)

        self.table.resizeColumnsToContents()

    def export_to_pdf(self):
        """تصدير التقرير كـ PDF"""
        try:
            # جلب البيانات الحالية
            date_from = self.date_from.date().toString("yyyy-MM-dd")
            date_to = self.date_to.date().toString("yyyy-MM-dd")
            
            # إنشاء نص التقرير
            report_text = f"""
تقرير مراسلات شهري
==================
الفترة: من {date_from} إلى {date_to}
----------------------------------

الإحصائيات:
وارد: {self.incoming_count.text().split(':')[1].strip()}
صادر: {self.outgoing_count.text().split(':')[1].strip()}
يحتاج متابعة: {self.follow_up_count.text().split(':')[1].strip()}

التفاصيل:
----------------------------------
"""
            
            # إضافة تفاصيل الجدول
            for row in range(self.table.rowCount()):
                line = ""
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    if item:
                        line += f"{item.text()}\t"
                    else:
                        line += "\t"
                report_text += line + "\n"

            # حفظ الملف
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "حفظ التقرير", 
                f"تقرير_مراسلات_{date_from}_إلى_{date_to}.txt",
                "ملفات نصية (*.txt)"
            )
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(report_text)
                QMessageBox.information(self, "نجاح", f"تم حفظ التقرير في:\n{file_path}")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في حفظ التقرير:\n{str(e)}")