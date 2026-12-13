import sqlite3
from datetime import datetime, timedelta

# 1. Створюємо підключення до БД
connection = sqlite3.connect('database.db')
db = connection.cursor()
connection.execute("PRAGMA foreign_keys = ON;")

# Створюємо таблицю ДжерелаПодій
db.execute('''
CREATE TABLE IF NOT EXISTS EventSources (
id INTEGER PRIMARY KEY,
name TEXT NOT NULL UNIQUE,
location TEXT NOT NULL,
type TEXT NOT NULL)''')

# Створюємо таблицю ТипиПодій
db.execute('''
CREATE TABLE IF NOT EXISTS EventTypes  (
id INTEGER PRIMARY KEY,
type_name TEXT NOT NULL UNIQUE,
severity TEXT NOT NULL)''')

# Створюємо таблицю ПодіїБезпеки
db.execute('''
CREATE TABLE IF NOT EXISTS SecurityEvents  (
id INTEGER PRIMARY KEY,
timestamp DATETIME NOT NULL,
source_id  INTEGER NOT NULL,
event_type_id  INTEGER NOT NULL,
message TEXT NOT NULL,
ip_address TEXT,
username TEXT,
FOREIGN KEY (source_id) REFERENCES EventSources(id),
FOREIGN KEY (event_type_id) REFERENCES EventTypes(id))''')

# 2. Внесли дані до таблиці EventTypes:
event_types = [
        ('Login Success', 'Informational'),
        ('Login Failed', 'Warning'),
        ('Port Scan Detected', 'Warning'),
        ('Malware Alert', 'Critical')
    ]
db.executemany('INSERT OR IGNORE INTO EventTypes (type_name, severity) VALUES (?, ?)', event_types)

# 3. Внесли декілька тестових значень у таблицю EventSources
event_sources = [
        ('Firewall_A', '192.168.1.1 (Perimeter)', 'Firewall'),
        ('Web_Server_Logs', '10.0.0.12 (DMZ)', 'Web Server'),
        ('IDS_Sensor_B', '10.0.0.50 (Internal Core)', 'IDS'),
        ('Auth_Server_Main', '10.0.1.5 (DC-1)', 'Active Directory')
 ]
db.executemany('INSERT OR IGNORE INTO EventSources (name, location, type) VALUES (?, ?, ?)', event_sources)

# Внесли 10+ тестових значень до таблиці SecurityEvents
existing_events = db.execute('SELECT COUNT(*) FROM SecurityEvents').fetchone()[0]
if existing_events == 0:
    now = datetime.now()
    test_events = []

# Невдалі спроби входу з одного IP за останню годину
    for i in range(6):
        t = (now - timedelta(minutes=i * 5)).strftime('%Y-%m-%d %H:%M:%S')
        test_events.append((t, 4, 2, f'Invalid password attempt #{i + 1} for root', '185.220.101.4', 'root'))

# Тестові події
    t_now = now.strftime('%Y-%m-%d %H:%M:%S')
    t_old = (now - timedelta(days=2)).strftime('%Y-%m-%d %H:%M:%S')

    test_events.extend([
        (t_now, 4, 1, 'User admin logged in via SSH', '192.168.1.10', 'admin'),
        (t_now, 1, 3, 'SYN flood / port scan detected on ports 20-1024', '45.33.32.156', None),
        (t_now, 3, 4, 'Trojan.GenericKD detected in /tmp/payload.bin', '10.0.0.15', 'www-data'),
        (t_now, 2, 4, 'SQL Injection attempt blocked in /login.php', '91.200.12.74', None),
        (t_now, 2, 1, 'User manager accessed dashboard', '192.168.1.25', 'manager'),
        (t_old, 4, 2, 'Old failed login attempt', '172.16.0.5', 'guest')
    ])

    db.executemany('''
        INSERT INTO SecurityEvents (timestamp, source_id, event_type_id, message, ip_address, username)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', test_events)

connection.commit()

res = db.execute("SELECT * FROM EventTypes")
for row in res.fetchall():
    print(row)

# 4.a.	Функція для реєстрації нового джерела подій
def register_event_source(name, location, source_type):
    db = connection.cursor()
    try:
        db.execute('INSERT INTO EventSources (name, location, type) VALUES (?, ?, ?)',(name, location, source_type))
        connection.commit()
        print(f"Зареєстровано нове джерело '{name}'.")
    except sqlite3.IntegrityError:
        print(f"Помилка: \nДжерело з назвою '{name}' вже існує.")

# b.	Функція для реєстрації нового типу подій.
def register_event_type(type_name, severity):
    db = connection.cursor()
    try:
        db.execute('INSERT INTO EventTypes (type_name, severity) VALUES (?, ?)',(type_name, severity))
        connection.commit()
        print(f"Зареєстровано новий тип події '{type_name}'.")
    except sqlite3.IntegrityError:
        print(f"Помилка: Тип події '{type_name}' вже існує.")

# c.	Функція для запису нової події безпеки (з автоматичним заповненням timestamp).
def log_security_event(source_id, event_type_id, message, ip_address=None, username=None, custom_timestamp=None):
    db = connection.cursor()
    timestamp = custom_timestamp or datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        db.execute('''INSERT INTO SecurityEvents (timestamp, source_id, event_type_id, message, ip_address, username) VALUES (?, ?, ?, ?, ?, ?) ''', (timestamp, source_id, event_type_id, message, ip_address, username))
        connection.commit()
    except sqlite3.IntegrityError as err:
        print(f"Помилка зовнішнього ключа (check source_id or event_type_id): {err}")

# d.	Функції запиту даних: i.	Отримати всі події "Login Failed" за останні 24 години.
def get_recent_failed_logins():
    db = connection.cursor()
    time_24h_ago = (datetime.now() - timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S')

    db.execute('''SELECT se.id, se.timestamp, es.name, se.ip_address, se.username, se.message
        FROM SecurityEvents se
        JOIN EventTypes et ON se.event_type_id = et.id
        JOIN EventSources es ON se.source_id = es.id
        WHERE et.type_name = 'Login Failed' AND se.timestamp >= ?
        ORDER BY se.timestamp DESC''',(time_24h_ago,))
    results = db.fetchall()
    return results

# ii.	Виявити IP-адреси, з яких було більше 5 невдалих спроб входу за 1 годину (потенційна атака підбору пароля).
def detect_brute_force_ips():
    db = connection.cursor()
    time_1h_ago = (datetime.now() - timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')

    db.execute('''SELECT se.ip_address, COUNT(*) as attempts
        FROM SecurityEvents se
        JOIN EventTypes et ON se.event_type_id = et.id
        WHERE et.type_name = 'Login Failed' 
          AND se.timestamp >= ?
          AND se.ip_address IS NOT NULL
        GROUP BY se.ip_address
        HAVING attempts > 5''', (time_1h_ago,))
    results = db.fetchall()
    return results

# iii.	Отримати всі події з рівнем серйозності "Critical" за останній тиждень, згруповані за джерелом.
def get_weekly_critical_events_by_source():
    db = connection.cursor()
    time_7d_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')

    db.execute('''
        SELECT es.name AS source_name, COUNT(se.id) AS critical_count, GROUP_CONCAT(se.message, ' | ')
        FROM SecurityEvents se
        JOIN EventTypes et ON se.event_type_id = et.id
        JOIN EventSources es ON se.source_id = es.id
        WHERE et.severity = 'Critical' AND se.timestamp >= ?
        GROUP BY es.id, es.name
    ''', (time_7d_ago,))

    results = db.fetchall()
    return results


# 4.d.iv. Знайти всі події, що містять певне ключове слово у повідомленні (message).
def search_events_by_keyword(keyword):
    db = connection.cursor()

    db.execute('''SELECT se.id, se.timestamp, es.name, et.type_name, se.message
        FROM SecurityEvents se
        JOIN EventSources es ON se.source_id = es.id
        JOIN EventTypes et ON se.event_type_id = et.id
        WHERE se.message LIKE ? ''', (f'%{keyword}%',))
    results = db.fetchall()
    return results

# Testing
if __name__ == '__main__':
    print("\n--- 1. Події 'Login Failed' за останні 24 години ---")
    for row in get_recent_failed_logins():
        print(row)

    print("\n--- 2. Підозра на Brute Force (> 5 спроб за 1 год) ---")
    for row in detect_brute_force_ips():
        print(f"IP: {row[0]} | Кількість спроб: {row[1]}")

    print("\n--- 3. Critical події за тиждень (згруповані за джерелом) ---")
    for row in get_weekly_critical_events_by_source():
        print(f"Джерело: {row[0]} | Кількість: {row[1]} | Логи: {row[2]}")

    print("\n--- 4. Пошук за ключовим словом 'Injection' ---")
    for row in search_events_by_keyword('Injection'):
        print(row)

connection.close()