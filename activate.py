import sqlite3
connection = sqlite3.connect("database1.db")
print("Database connected successfully")
connection.close()