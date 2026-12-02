import sqlite3
connection = sqlite3.connect("database.db")
print("Database connected successfully")
connection.close()