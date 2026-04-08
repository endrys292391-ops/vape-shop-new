import sqlite3
import json
import os
import subprocess

def get_conn(): 
    return sqlite3.connect('shop.db')

def init_db():
    conn = get_conn(); c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS products 
                 (sku TEXT PRIMARY KEY, type TEXT, brand TEXT, name TEXT, price REAL, variants TEXT, stock INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, items_json TEXT, total REAL, status TEXT, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit(); conn.close()

def update_json_export():
    from config import WEB_FOLDER_PATH
    conn = get_conn(); c = conn.cursor()
    # Индексы: 0:sku, 1:name, 2:price, 3:type, 4:variants, 5:stock
    c.execute('SELECT sku, name, price, type, variants, stock FROM products')
    rows = c.fetchall()
    
    data = []
    for r in rows:
        data.append({
            "sku": r[0],
            "name": r[1],
            "price": r[2],
            "category": r[3], # Поле 'type' из БД идет в 'category' для сайта
            "variants": r[4].split(',') if r[4] else [],
            "stock": r[5]
        })
    conn.close()
    
    with open(WEB_FOLDER_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    
    # Авто-деплой на GitHub
    try:
        web_dir = os.path.dirname(os.path.abspath(WEB_FOLDER_PATH))
        subprocess.run(["git", "add", "products.json"], cwd=web_dir, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Stock update"], cwd=web_dir, capture_output=True)
        subprocess.run(["git", "push"], cwd=web_dir, capture_output=True)
        print("✅ Данные обновлены и отправлены на GitHub")
    except Exception as e:
        print(f"⚠️ Ошибка Git (вероятно, не настроен push без пароля): {e}")

def add_product(sku, p_type, name, price, variants, stock=0):
    conn = db.get_conn()
    conn.execute('INSERT OR REPLACE INTO products (sku, type, name, price, variants, stock) VALUES (?,?,?,?,?,?)', 
                 (sku, p_type, name, price, variants, stock))
    conn.commit(); conn.close()
    update_json_export()