# modules/db_utils.py
# إعداد قاعدة البيانات مع نظام الجهات الذكية
# مير كودكس 🇮🇶

import sqlite3
import os
from difflib import SequenceMatcher

def get_best_data_path():
    """اختيار أفضل مسار لحفظ البيانات"""
    paths = [
        "E:/MirLetters_Data",
        "D:/MirLetters_Data", 
        "C:/MirLetters_Data",
        "."
    ]
    
    for path in paths:
        try:
            os.makedirs(path, exist_ok=True)
            test_file = os.path.join(path, "test_write.txt")
            with open(test_file, "w") as f:
                f.write("test")
            os.remove(test_file)
            print(f"✅ استخدام المسار: {path}")
            return path
        except:
            continue
    
    return "."

# استخدام المسار المختار
DATA_PATH = get_best_data_path()
DB_PATH = os.path.join(DATA_PATH, "mir_letters.db")
BOOKS_FOLDER = os.path.join(DATA_PATH, "books")
PRINTED_FOLDER = os.path.join(DATA_PATH, "printed")
BACKUPS_FOLDER = os.path.join(DATA_PATH, "backups")
ARCHIVE_FOLDER = os.path.join(DATA_PATH, "archive")

# إنشاء المجلدات
os.makedirs(BOOKS_FOLDER, exist_ok=True)
os.makedirs(PRINTED_FOLDER, exist_ok=True)
os.makedirs(BACKUPS_FOLDER, exist_ok=True)
os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

def init_db():
    """إنشاء الجداول إن ما كانت موجودة"""
    conn = sqlite3.connect(DB_PATH)
    
    # جدول المستخدمين
    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin'))
    )
    """)
    
    # جدول الجهات الرئيسية
    conn.execute("""
    CREATE TABLE IF NOT EXISTS entities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # جدول تشابه الجهات (للمطابقة الذكية)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS entity_aliases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        main_entity_id INTEGER,
        alias_name TEXT UNIQUE NOT NULL,
        FOREIGN KEY (main_entity_id) REFERENCES entities (id)
    )
    """)
    
    # جدول الكتب الواردة
    conn.execute("""
    CREATE TABLE IF NOT EXISTS incoming_letters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        letter_number TEXT UNIQUE NOT NULL,
        source_entity TEXT NOT NULL,
        destination_entity TEXT,
        letter_date TEXT NOT NULL,
        related_person TEXT,
        content_summary TEXT,
        folder_path TEXT NOT NULL,
        follow_up_required INTEGER DEFAULT 0,
        follow_up_date TEXT,
        importance TEXT DEFAULT 'عادي' CHECK(importance IN ('عادي', 'مهم', 'عاجل')),
        replied INTEGER DEFAULT 0,
        reply_content TEXT,
        replied_date TEXT,
        added_by TEXT
    )
    """)
    
    # جدول الكتب الصادرة
    conn.execute("""
    CREATE TABLE IF NOT EXISTS outgoing_letters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        letter_number TEXT UNIQUE NOT NULL,
        source_entity TEXT NOT NULL,
        destination_entity TEXT,
        letter_date TEXT NOT NULL,
        related_person TEXT,
        content_summary TEXT,
        folder_path TEXT NOT NULL,
        follow_up_required INTEGER DEFAULT 0,
        follow_up_date TEXT,
        replied_to_incoming_id INTEGER,
        replied_to_incoming_number TEXT,
        added_by TEXT
    )
    """)
    
    # إضافة المستخدم الافتراضي
    cursor = conn.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        conn.execute("""
        INSERT INTO users (username, password, full_name, role)
        VALUES ('admin', '12345', 'المدير العام', 'admin')
        """)
        print("✅ تم إنشاء المستخدم الافتراضي: admin / 12345")

    conn.commit()
    conn.close()

# دوال الجهات الذكية
def add_entity(entity_name):
    """إضافة جهة جديدة"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("INSERT OR IGNORE INTO entities (name) VALUES (?)", (entity_name,))
        conn.commit()
        conn.close()
        return True
    except:
        return False

def get_all_entities():
    """جلب جميع الجهات"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute("SELECT name FROM entities ORDER BY name")
        entities = [row[0] for row in cursor.fetchall()]
        conn.close()
        return entities
    except:
        return []

def find_similar_entities(input_name, threshold=0.8):
    """البحث عن الجهات المشابهة"""
    try:
        all_entities = get_all_entities()
        similar = []
        
        for entity in all_entities:
            similarity = SequenceMatcher(None, input_name.lower(), entity.lower()).ratio()
            if similarity >= threshold:
                similar.append((entity, similarity))
        
        # ترتيب من الأعلى إلى الأسفل
        similar.sort(key=lambda x: x[1], reverse=True)
        return similar
    except:
        return []

def get_best_entity_match(input_name):
    """الحصول على أفضل مطابقة لجهة"""
    similar = find_similar_entities(input_name)
    if similar:
        return similar[0][0]  # أفضل مطابقة
    return input_name

# نفذ إنشاء الجداول عند الاستيراد
init_db()