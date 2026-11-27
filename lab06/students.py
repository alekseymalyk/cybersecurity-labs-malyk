# ЛР6 Етичний хакінг власного застосунку
# пошук студентів у базі SQLite: вразлива і захищена версія
# Малик Олексій, 6.04.122.010.23.1

import sqlite3
import os

DB = "students.db"
LOG = "attacks.log"


# створюю базу з тестовими даними (люди вигадані, крім мене)
def create_db():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("CREATE TABLE students (id INTEGER, name TEXT, grp TEXT, phone TEXT, email TEXT)")
    cur.execute("CREATE TABLE users (login TEXT, password TEXT)")
    students = [
        (1, "Малик Олексій", "6.04.122.010.23.1", "+380500000001", "oleksii.malyk@hneu.net"),
        (2, "Коваль Ірина", "6.04.122.010.23.1", "+380500000002", "iryna.koval@hneu.net"),
        (3, "Бондар Максим", "6.04.122.010.23.1", "+380500000003", "maksym.bondar@hneu.net"),
        (4, "Савчук Дарина", "6.04.122.010.23.2", "+380500000004", "daryna.savchuk@hneu.net"),
        (5, "Мельник Артем", "6.04.122.010.23.2", "+380500000005", "artem.melnyk@hneu.net"),
    ]
    for s in students:
        cur.execute("INSERT INTO students VALUES (?, ?, ?, ?, ?)", s)
    cur.execute("INSERT INTO users VALUES ('admin', 'Kharkiv2026!')")
    cur.execute("INSERT INTO users VALUES ('malyk', 'malyk2005')")
    con.commit()
    con.close()


# ВРАЗЛИВА версія: те, що ввів користувач, просто вставляю в текст запиту
def search_vulnerable(text):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    query = "SELECT name, grp FROM students WHERE name LIKE '%" + text + "%'"
    print("  SQL:", query)
    try:
        cur.execute(query)
        rows = cur.fetchall()
    except Exception as e:
        rows = []
        print("  Помилка бази:", e)
    con.close()
    return rows


# ЗАХИЩЕНА версія: параметризований запит, ввід передається окремо від SQL
def search_safe(text):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    query = "SELECT name, grp FROM students WHERE name LIKE ?"
    print("  SQL:", query, " параметр:", "%" + text + "%")
    cur.execute(query, ("%" + text + "%",))
    rows = cur.fetchall()
    con.close()
    return rows


# логую підозрілий ввід: лапка, коментар SQL або слова UNION, DROP
def log_attack(text):
    bad = ["'", "--", "union", "drop", ";"]
    found = False
    for word in bad:
        if word in text.lower():
            found = True
    if found:
        f = open(LOG, "a", encoding="utf-8")
        f.write("Підозрілий ввід: " + text + "\n")
        f.close()
        print("  [лог] спроба атаки записана в " + LOG)


def show(rows):
    if len(rows) == 0:
        print("  нічого не знайдено")
    for r in rows:
        print("  ", r[0], "|", r[1])


def test(text):
    print()
    print("Ввід:", text)
    log_attack(text)
    print("Вразлива версія:")
    show(search_vulnerable(text))
    print("Захищена версія:")
    show(search_safe(text))


create_db()
if os.path.exists(LOG):
    os.remove(LOG)
print("=== ЛР6: пошук студентів ===")
text = input("Кого шукати (Enter = демо атак): ")
if text != "":
    test(text)
else:
    print("--- 1. Звичайний пошук ---")
    test("Малик")
    print()
    print("--- 2. OR '1'='1: показати всіх ---")
    test("' OR '1'='1")
    print()
    print("--- 3. UNION: витягнути логіни і паролі з іншої таблиці ---")
    test("' UNION SELECT login, password FROM users --")
    print()
    print("--- 4. DROP TABLE: спроба видалити таблицю ---")
    test("'; DROP TABLE students; --")
    con = sqlite3.connect(DB)
    count = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    con.close()
    print("  Таблиця students на місці, записів:", count)
