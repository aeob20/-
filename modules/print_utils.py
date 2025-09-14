# modules/print_utils.py
# أدوات الطباعة
# مير كودكس 🇮🇶

import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

def print_letter_to_pdf(folder_path, letter_info, output_path):
    """تحويل مجلد الصور إلى ملف PDF"""
    try:
        # جلب الصور من المجلد
        images = sorted([
            f for f in os.listdir(folder_path)
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ])
        
        if not images:
            return False

        # إنشاء ملف PDF
        c = canvas.Canvas(output_path, pagesize=A4)
        width, height = A4
        
        # إضافة معلومات الكتاب في الصفحة الأولى
        c.setFont("Helvetica", 12)
        c.drawString(50, height - 50, f"رقم الكتاب: {letter_info.get('letter_number', '')}")
        c.drawString(50, height - 70, f"الجهة: {letter_info.get('source_entity', '')}")
        c.drawString(50, height - 90, f"التاريخ: {letter_info.get('letter_date', '')}")
        c.drawString(50, height - 110, f"النوع: {letter_info.get('type', '')}")
        c.drawString(50, height - 130, "----------------------------------------")
        
        # إضافة الصور
        for i, image_name in enumerate(images):
            if i > 0:  # صفحة جديدة لكل صورة بعد الأولى
                c.showPage()
            
            image_path = os.path.join(folder_path, image_name)
            
            # حساب حجم الصورة للتناسب مع الصفحة
            img_width = width - 100
            img_height = height - 200
            
            # إضافة الصورة
            c.drawImage(image_path, 50, 100, width=img_width, height=img_height)
            
            # إضافة رقم الصفحة
            c.drawString(width - 100, 50, f"الصفحة {i+1} من {len(images)}")
        
        c.save()
        return True
        
    except Exception as e:
        print(f"خطأ في إنشاء PDF: {str(e)}")
        return False

def print_letter_direct(folder_path, letter_info):
    """طباعة مباشرة على الطابعة"""
    try:
        # هذا يتطلب تطبيق إضافي للطباعة المباشرة
        # للآن نستخدم تحويل إلى PDF كبدائل
        from modules.db_utils import PRINTED_FOLDER
        import tempfile
        
        # إنشاء ملف PDF مؤقت
        temp_pdf = os.path.join(tempfile.gettempdir(), f"letter_{letter_info.get('letter_number', 'temp')}.pdf")
        
        if print_letter_to_pdf(folder_path, letter_info, temp_pdf):
            # فتح ملف PDF للطباعة
            import subprocess
            import platform
            
            if platform.system() == "Windows":
                os.startfile(temp_pdf)
            else:
                subprocess.call(["xdg-open", temp_pdf])
            
            return True
        else:
            return False
            
    except Exception as e:
        print(f"خطأ في الطباعة: {str(e)}")
        return False