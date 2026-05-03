import sqlite3
import os
import json
from datetime import datetime, date
from contextlib import contextmanager
from config import DATABASE_PATH, DATABASE_DIR
from core.encryption import encryption_manager

class DatabaseManager:
    def __init__(self):
        self.ensure_database_directory()
        self.initialize_database()
    
    def ensure_database_directory(self):
        if not os.path.exists(DATABASE_DIR):
            os.makedirs(DATABASE_DIR)
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def initialize_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 创建主密码表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS master_password (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    salt BLOB NOT NULL,
                    password_hash TEXT NOT NULL
                )
            ''')
            
            # 创建标签表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL DEFAULT 'expense' -- 'income' or 'expense'
                )
            ''')
            
            # 创建收支记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    type TEXT NOT NULL, -- 'income' or 'expense'
                    tags TEXT, -- JSON格式的标签列表
                    note TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建预算表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL, -- 格式: 'YYYY-MM'
                    total_budget TEXT NOT NULL,
                    tag_budgets TEXT, -- JSON格式的标签预算
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 插入默认标签
            default_tags = [
                ('工资', 'income'),
                ('奖金', 'income'),
                ('投资收益', 'income'),
                ('其他收入', 'income'),
                ('餐饮', 'expense'),
                ('交通', 'expense'),
                ('购物', 'expense'),
                ('娱乐', 'expense'),
                ('医疗', 'expense'),
                ('教育', 'expense'),
                ('住房', 'expense'),
                ('其他支出', 'expense')
            ]
            
            for name, tag_type in default_tags:
                try:
                    cursor.execute(
                        'INSERT OR IGNORE INTO tags (name, type) VALUES (?, ?)',
                        (name, tag_type)
                    )
                except:
                    pass
            
            conn.commit()
    
    # 主密码相关方法
    def set_master_password(self, password):
        key, salt = encryption_manager.derive_key_from_password(password)
        password_hash = encryption_manager.encrypt('verified')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 检查是否已有主密码
            cursor.execute('SELECT id FROM master_password')
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute('''
                    UPDATE master_password SET salt = ?, password_hash = ? WHERE id = ?
                ''', (salt, password_hash.decode('utf-8'), existing['id']))
            else:
                cursor.execute('''
                    INSERT INTO master_password (salt, password_hash) VALUES (?, ?)
                ''', (salt, password_hash.decode('utf-8')))
            
            # 保存密钥到文件（用于后续加密数据）
            encryption_manager.save_key(key)
            encryption_manager.set_key(key)
            
            conn.commit()
        return True
    
    def verify_master_password(self, password):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT salt, password_hash FROM master_password')
            result = cursor.fetchone()
            
            if not result:
                # 没有设置主密码，首次登录设置
                return False
            
            salt = result['salt']
            stored_hash = result['password_hash']
            
            # 从密码派生密钥
            key, _ = encryption_manager.derive_key_from_password(password, salt)
            
            # 尝试解密存储的哈希
            try:
                # 临时设置密钥进行解密
                temp_fernet = __import__('cryptography.fernet', fromlist=['Fernet']).Fernet(key)
                decrypted = temp_fernet.decrypt(stored_hash.encode('utf-8')).decode('utf-8')
                
                if decrypted == 'verified':
                    # 密码正确，设置全局密钥
                    encryption_manager.set_key(key)
                    return True
            except:
                pass
            
            return False
    
    def has_master_password(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as count FROM master_password')
            result = cursor.fetchone()
            return result['count'] > 0
    
    # 标签相关方法
    def get_all_tags(self, tag_type=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if tag_type:
                cursor.execute('SELECT id, name, type FROM tags WHERE type = ? ORDER BY name', (tag_type,))
            else:
                cursor.execute('SELECT id, name, type FROM tags ORDER BY type, name')
            
            return [dict(row) for row in cursor.fetchall()]
    
    def add_tag(self, name, tag_type='expense'):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('INSERT INTO tags (name, type) VALUES (?, ?)', (name, tag_type))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None
    
    def delete_tag(self, tag_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM tags WHERE id = ?', (tag_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    # 收支记录相关方法
    def add_transaction(self, date_str, amount, trans_type, tags=None, note=''):
        # 加密敏感数据
        encrypted_amount = encryption_manager.encrypt(str(amount)).decode('utf-8')
        encrypted_tags = encryption_manager.encrypt(json.dumps(tags or [])).decode('utf-8')
        encrypted_note = encryption_manager.encrypt(note).decode('utf-8')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transactions (date, amount, type, tags, note)
                VALUES (?, ?, ?, ?, ?)
            ''', (date_str, encrypted_amount, trans_type, encrypted_tags, encrypted_note))
            conn.commit()
            return cursor.lastrowid
    
    def update_transaction(self, trans_id, date_str, amount, trans_type, tags=None, note=''):
        encrypted_amount = encryption_manager.encrypt(str(amount)).decode('utf-8')
        encrypted_tags = encryption_manager.encrypt(json.dumps(tags or [])).decode('utf-8')
        encrypted_note = encryption_manager.encrypt(note).decode('utf-8')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE transactions SET date = ?, amount = ?, type = ?, tags = ?, note = ?
                WHERE id = ?
            ''', (date_str, encrypted_amount, trans_type, encrypted_tags, encrypted_note, trans_id))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_transaction(self, trans_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM transactions WHERE id = ?', (trans_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_transactions(self, start_date=None, end_date=None, trans_type=None, tags=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            query = 'SELECT id, date, amount, type, tags, note FROM transactions WHERE 1=1'
            params = []
            
            if start_date:
                query += ' AND date >= ?'
                params.append(start_date)
            
            if end_date:
                query += ' AND date <= ?'
                params.append(end_date)
            
            if trans_type:
                query += ' AND type = ?'
                params.append(trans_type)
            
            query += ' ORDER BY date DESC'
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # 解密数据
            decrypted_transactions = []
            for row in rows:
                trans = dict(row)
                try:
                    trans['amount'] = float(encryption_manager.decrypt(trans['amount']))
                    trans['tags'] = json.loads(encryption_manager.decrypt(trans['tags']))
                    trans['note'] = encryption_manager.decrypt(trans['note'])
                    
                    # 过滤标签
                    if tags:
                        if not set(tags).intersection(set(trans['tags'])):
                            continue
                    
                    decrypted_transactions.append(trans)
                except:
                    # 解密失败，跳过
                    continue
            
            return decrypted_transactions
    
    def get_transaction_by_id(self, trans_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, date, amount, type, tags, note FROM transactions WHERE id = ?', (trans_id,))
            row = cursor.fetchone()
            
            if row:
                trans = dict(row)
                try:
                    trans['amount'] = float(encryption_manager.decrypt(trans['amount']))
                    trans['tags'] = json.loads(encryption_manager.decrypt(trans['tags']))
                    trans['note'] = encryption_manager.decrypt(trans['note'])
                    return trans
                except:
                    return None
            return None
    
    # 预算相关方法
    def get_budget(self, month=None):
        if month is None:
            month = datetime.now().strftime('%Y-%m')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, month, total_budget, tag_budgets FROM budgets WHERE month = ?
            ''', (month,))
            row = cursor.fetchone()
            
            if row:
                budget = dict(row)
                try:
                    budget['total_budget'] = float(encryption_manager.decrypt(budget['total_budget']))
                    if budget['tag_budgets']:
                        budget['tag_budgets'] = json.loads(encryption_manager.decrypt(budget['tag_budgets']))
                    else:
                        budget['tag_budgets'] = {}
                except:
                    budget['total_budget'] = 0
                    budget['tag_budgets'] = {}
                return budget
            return None
    
    def set_budget(self, month, total_budget, tag_budgets=None):
        encrypted_total = encryption_manager.encrypt(str(total_budget)).decode('utf-8')
        encrypted_tags = encryption_manager.encrypt(json.dumps(tag_budgets or {})).decode('utf-8')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 检查是否已有该月预算
            cursor.execute('SELECT id FROM budgets WHERE month = ?', (month,))
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute('''
                    UPDATE budgets SET total_budget = ?, tag_budgets = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE month = ?
                ''', (encrypted_total, encrypted_tags, month))
            else:
                cursor.execute('''
                    INSERT INTO budgets (month, total_budget, tag_budgets)
                    VALUES (?, ?, ?)
                ''', (month, encrypted_total, encrypted_tags))
            
            conn.commit()
            return True
    
    # 统计相关方法
    def get_statistics(self, start_date, end_date, trans_type=None):
        transactions = self.get_transactions(start_date, end_date, trans_type)
        
        total_amount = 0
        tag_summary = {}
        
        for trans in transactions:
            total_amount += trans['amount']
            for tag in trans['tags']:
                if tag not in tag_summary:
                    tag_summary[tag] = 0
                tag_summary[tag] += trans['amount']
        
        return {
            'total_amount': total_amount,
            'transaction_count': len(transactions),
            'tag_summary': tag_summary
        }

# 全局数据库管理器实例
db_manager = DatabaseManager()
