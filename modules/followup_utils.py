# modules/followup_utils.py
# أدوات المتابعة التلقائية
# مير كودكس 🇮🇶

import sqlite3
from datetime import datetime, date
from PyQt6.QtWidgets import QMessageBox

from modules.db_utils import DB_PATH

def check_overdue_letters():
    """التحقق من الكتب المتأخرة"""
    try:
        conn = sqlite3.connect(DB_PATH)
        
        # جلب الكتب الواردة المهمة غير المجابة
        cursor = conn.execute("""
            SELECT letter_number, source_entity, follow_up_date, importance
            FROM incoming_letters 
            WHERE follow_up_required = 1 
              AND replied = 0
              AND importance IN ('مهم', 'عاجل')
        """)
        
        overdue_books = []
        today = date.today()
        
        for row in cursor.fetchall():
            letter_num, source, follow_date_str, importance = row
            try:
                follow_date = datetime.strptime(follow_date_str, "%Y-%m-%d").date()
                days_overdue = (today - follow_date).days
                
                if days_overdue >= 0:  # متأخر أو اليوم نفسه
                    overdue_books.append({
                        'number': letter_num,
                        'source': source,
                        'days': days_overdue,
                        'importance': importance
                    })
            except:
                continue
        
        conn.close()
        
        return overdue_books
        
    except Exception as e:
        print(f"خطأ في التحقق من المتابعة: {str(e)}")
        return []

def format_followup_alert(overdue_books):
    """تنسيق رسالة التنبيه"""
    if not overdue_books:
        return ""
    
    msg = "🔔 تنبيه متابعة\n\n"
    msg += "الكتب التالية تحتاج رد فوري:\n\n"
    
    for book in overdue_books:
        emoji = "🔴" if book['importance'] == 'عاجل' else "🟡"
        msg += f"{emoji} {book['number']} - {book['source']}\n"
        msg += f"   متأخر منذ {book['days']} يوم - {book['importance']}\n\n"
    
    msg += "يرجى اتخاذ الإجراء المناسب"
    return msg