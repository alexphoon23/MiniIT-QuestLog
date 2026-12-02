import sqlite3

conn = sqlite3.connect("database.db")

cursor = conn.cursor()

cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, role TEXT)")
cursor.execute("INSERT INTO users (name, role) VALUES (?, ?)", ("Alex", "Admin"))

conn.commit()

cursor.execute("SELECT * FROM users WHERE role = ?", ("Admin",))
rows = cursor.fetchall() 
print(rows)

cursor.close()
conn.close()