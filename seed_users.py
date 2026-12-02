import utilities as db
db.migrate()
db.execute("INSERT OR IGNORE INTO users (name, role) VALUES (?, ?)", ("Alex", "Admin"))
print(db.fetch_all("SELECT * FROM users WHERE role = ?", ("Admin",)))