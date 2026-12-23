from flask import Flask, render_template
from library_routes import library, init_library_table  

app = Flask(__name__)

app.register_blueprint(library)
init_library_table()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/signup")
def signup():
    return render_template("signup.html")

if __name__ == "__main__":
    app.run(debug=True)