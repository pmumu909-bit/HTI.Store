"""
قاعدة البيانات - SQLite مباشر
إدارة الاتصال وإنشاء الجداول والبذر الأولي
"""
import sqlite3
import os
import hashlib
import secrets

DB_PATH = os.path.join(os.path.dirname(__file__), 'techstore.db')


def get_db():
    """الحصول على اتصال بقاعدة البيانات"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # النتائج كـ dict
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    """تشفير كلمة المرور"""
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 200000)
    return f"{salt}${hashed.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """التحقق من كلمة المرور"""
    try:
        salt, hashed = stored.split('$', 1)
        check = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 200000)
        return check.hex() == hashed
    except Exception:
        return False


def init_db():
    """إنشاء الجداول وإضافة البيانات الأولية"""
    conn = get_db()
    c = conn.cursor()

    # ===== جدول المستخدمين =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            is_admin INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_login DATETIME
        )
    """)

    # ===== جدول الفئات =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            icon TEXT DEFAULT '📦',
            description TEXT DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ===== جدول المنتجات =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            price REAL NOT NULL,
            old_price REAL,
            stock INTEGER DEFAULT 0,
            image TEXT DEFAULT 'default.jpg',
            brand TEXT DEFAULT '',
            category_id INTEGER,
            is_featured INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            sales_count INTEGER DEFAULT 0,
            views_count INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    """)

    # ===== جدول السلة =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # ===== جدول الطلبات =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            shipping_name TEXT,
            shipping_phone TEXT,
            shipping_address TEXT,
            shipping_city TEXT,
            subtotal REAL DEFAULT 0,
            shipping_cost REAL DEFAULT 0,
            total REAL DEFAULT 0,
            notes TEXT DEFAULT '',
            admin_notes TEXT DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # ===== جدول عناصر الطلبات =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            product_name TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    conn.commit()

    # ===== بيانات أولية =====
    _seed_data(conn)
    conn.close()
    print("✅ قاعدة البيانات جاهزة!")


def _seed_data(conn):
    """إدراج البيانات الأولية"""
    c = conn.cursor()

    # حساب المسؤول
    admin_email = 'abdallah2k@gmail.com'
    admin_password = 'abdallah2k'
    c.execute("SELECT id FROM users WHERE email = ? LIMIT 1", (admin_email,))
    target_user = c.fetchone()
    c.execute("SELECT id FROM users WHERE is_admin = 1 ORDER BY id LIMIT 1")
    admin_user = c.fetchone()
    if target_user:
        c.execute("""
            UPDATE users
            SET password_hash = ?, is_admin = 1, is_active = 1
            WHERE id = ?
        """, (hash_password(admin_password), target_user['id']))
    elif admin_user:
        c.execute("""
            UPDATE users
            SET email = ?, password_hash = ?, is_active = 1
            WHERE id = ?
        """, (admin_email, hash_password(admin_password), admin_user['id']))
    else:
        c.execute("""
            INSERT INTO users (name, email, password_hash, is_admin)
            VALUES (?, ?, ?, 1)
        """, ('مدير المتجر', admin_email, hash_password(admin_password)))
    print(f"✅ تم ضبط حساب المسؤول: {admin_email} / {admin_password}")

    # الفئات
    c.execute("SELECT COUNT(*) FROM categories")
    if c.fetchone()[0] == 0:
        cats = [
            ('هواتف ذكية', 'smartphones', '📱'),
            ('لابتوب وحاسوب', 'laptops', '💻'),
            ('سماعات', 'headphones', '🎧'),
            ('كاميرات', 'cameras', '📷'),
            ('إكسسوارات', 'accessories', '⌨️'),
            ('ساعات ذكية', 'smartwatches', '⌚'),
        ]
        c.executemany("INSERT INTO categories (name, slug, icon) VALUES (?,?,?)", cats)

    # المنتجات
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        c.execute("SELECT id, slug FROM categories")
        cat_map = {row['slug']: row['id'] for row in c.fetchall()}

        products = [
            ('iPhone 15 Pro Max', 'أحدث هاتف من آبل مع شريحة A17 Pro وكاميرا 48MP وتصميم تيتانيوم يدعم USB-C وDynamic Island.', 5999.99, 6499.99, 25, 'https://images.unsplash.com/photo-1695048133142-1a20484d2569?auto=format&fit=crop&w=900&q=80', 'Apple', cat_map.get('smartphones'), 1, 145),
            ('Samsung Galaxy S24 Ultra', 'هاتف سامسونج الرائد مع قلم S Pen مدمج وكاميرا 200MP وشاشة Dynamic AMOLED 2K.', 5499.99, None, 18, 'https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?auto=format&fit=crop&w=900&q=80', 'Samsung', cat_map.get('smartphones'), 1, 132),
            ('MacBook Pro M3', 'لابتوب آبل بمعالج M3 مع شاشة Liquid Retina XDR 14 بوصة وبطارية 22 ساعة.', 8999.99, None, 12, 'https://images.unsplash.com/photo-1541807084-5c52b6b3adef?auto=format&fit=crop&w=900&q=80', 'Apple', cat_map.get('laptops'), 1, 89),
            ('Dell XPS 15', 'لابتوب Dell بمعالج Core i9 وكرت RTX 4060 وشاشة OLED 4K 15.6 بوصة.', 7299.99, 7999.99, 8, 'https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=900&q=80', 'Dell', cat_map.get('laptops'), 0, 67),
            ('Sony WH-1000XM5', 'سماعة لاسلكية بأفضل تقنية إلغاء ضوضاء عالمياً مع جودة صوت Hi-Res وبطارية 30 ساعة.', 1299.99, None, 35, 'https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=900&q=80', 'Sony', cat_map.get('headphones'), 1, 210),
            ('AirPods Pro 2', 'سماعات آبل اللاسلكية مع إلغاء ضوضاء فعال وصوت مكاني وشريحة H2.', 899.99, 999.99, 50, 'https://images.unsplash.com/photo-1606220588913-b3aacb4d2f37?auto=format&fit=crop&w=900&q=80', 'Apple', cat_map.get('headphones'), 0, 198),
            ('Sony A7 IV', 'كاميرا Full Frame بدقة 33MP مع تتبع ذكي للعين وفيديو 4K/60fps.', 10999.99, None, 6, 'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=80', 'Sony', cat_map.get('cameras'), 0, 34),
            ('Apple Watch Series 9', 'ساعة آبل الذكية مع شريحة S9 وميزة Double Tap وشاشة Always-On أكثر إضاءة.', 1599.99, None, 30, 'https://images.unsplash.com/photo-1434494878577-86c23bcb06b9?auto=format&fit=crop&w=900&q=80', 'Apple', cat_map.get('smartwatches'), 1, 156),
            ('Logitech MX Master 3S', 'ماوس احترافي لاسلكي بعجلة MagSpeed ودقة 8000 DPI متوافق Mac/Windows.', 399.99, None, 45, 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=900&q=80', 'Logitech', cat_map.get('accessories'), 0, 178),
            ('iPad Pro M2', 'تابلت آبل بمعالج M2 وشاشة Liquid Retina XDR 12.9 بوصة يدعم Apple Pencil.', 4299.99, None, 20, 'https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?auto=format&fit=crop&w=900&q=80', 'Apple', cat_map.get('smartphones'), 0, 78),
            ('Samsung Galaxy Watch 6', 'ساعة ذكية بشاشة Super AMOLED ومتابعة صحية متقدمة وبطارية 40 ساعة.', 899.99, 1099.99, 22, 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=80', 'Samsung', cat_map.get('smartwatches'), 0, 95),
            ('Canon EOS R50', 'كاميرا مرايا خفيفة 24MP مثالية للمبتدئين مع تتبع الوجه وفيديو 4K.', 3999.99, None, 14, 'https://images.unsplash.com/photo-1510127034890-ba27508e9f1c?auto=format&fit=crop&w=900&q=80', 'Canon', cat_map.get('cameras'), 0, 52),
        ]
        c.executemany("""
            INSERT INTO products
            (name, description, price, old_price, stock, image, brand, category_id, is_featured, sales_count)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, products)

    # تحديث صور المنتجات الموجودة مسبقاً إذا كانت افتراضية
    product_images = {
        'iPhone 15 Pro Max': 'https://images.unsplash.com/photo-1695048133142-1a20484d2569?auto=format&fit=crop&w=900&q=80',
        'Samsung Galaxy S24 Ultra': 'https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?auto=format&fit=crop&w=900&q=80',
        'MacBook Pro M3': 'https://images.unsplash.com/photo-1541807084-5c52b6b3adef?auto=format&fit=crop&w=900&q=80',
        'Dell XPS 15': 'https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=900&q=80',
        'Sony WH-1000XM5': 'https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=900&q=80',
        'AirPods Pro 2': 'https://images.unsplash.com/photo-1606220588913-b3aacb4d2f37?auto=format&fit=crop&w=900&q=80',
        'Sony A7 IV': 'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=80',
        'Apple Watch Series 9': 'https://images.unsplash.com/photo-1434494878577-86c23bcb06b9?auto=format&fit=crop&w=900&q=80',
        'Logitech MX Master 3S': 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=900&q=80',
        'iPad Pro M2': 'https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?auto=format&fit=crop&w=900&q=80',
        'Samsung Galaxy Watch 6': 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=80',
        'Canon EOS R50': 'https://images.unsplash.com/photo-1510127034890-ba27508e9f1c?auto=format&fit=crop&w=900&q=80',
    }
    for product_name, image_url in product_images.items():
        c.execute("""
            UPDATE products
            SET image = ?
            WHERE name = ?
              AND (image IS NULL OR image = '' OR image = 'default.jpg')
        """, (image_url, product_name))

    conn.commit()
