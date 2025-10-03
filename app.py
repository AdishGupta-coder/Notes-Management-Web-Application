import os
from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session, jsonify
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime
from helpers import apology, login_required

NOTES_FOLDER = "notes"

app = Flask(__name__, template_folder='templates')

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///noteshub.db")


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        if not request.form.get("username"):
            return apology("must provide username", 403)

        elif not request.form.get("password"):
            return apology("must provide password", 403)

        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        if len(rows) != 1 or not check_password_hash(
            rows[0]["password"], request.form.get("password")
        ):
            return apology("invalid username and/or password", 403)

        session["user_id"] = rows[0]["id"]

        return redirect("/")

    else:
        return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not request.form.get("username"):
            return apology("must provide username", 400)

        elif not request.form.get("password"):
            return apology("must provide password", 400)

        elif request.form.get("password") != request.form.get("confirmation"):
            return apology("must confirm password", 400)

        else:
            try:
                db.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?);", request.form.get(
                        "username"), generate_password_hash(request.form.get("password"), method='scrypt', salt_length=16)
                )
                return redirect("/")
            except:
                return apology("Already Registered", 400)

    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    db.execute("DELETE FROM notes WHERE path IS NULL OR path = ''")
    session.clear()
    return redirect("/login")


@app.route("/password", methods=["GET", "POST"])
@login_required
def changepw():
    if request.method == "GET":
        return render_template("password.html")

    rows = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])

    oldpw = request.form.get("oldpw")
    newpw = request.form.get("newpw")
    confirm = request.form.get("confirm")

    if not check_password_hash(rows[0]["password"], oldpw):
        return apology("Old password must be correct", 403)

    if newpw == oldpw:
        return apology("New password must be different", 403)

    if not confirm == newpw:
        return apology("must confrim password", 403)

    db.execute("UPDATE users SET password = ? WHERE id = ?", generate_password_hash(
        newpw, method='scrypt', salt_length=16), session["user_id"])

    return redirect("/")


@app.route("/")
@login_required
def index():
    db.execute("DELETE FROM notes WHERE path IS NULL OR path = ''")
    rows = db.execute("SELECT * FROM notes WHERE user_id = ?", session["user_id"])
    return render_template("index.html", rows=rows)

@app.route("/discover", methods=["GET", "POST"])
@login_required
def discover():
    db.execute("DELETE FROM notes WHERE path IS NULL OR path = ''")
    if request.method == 'GET':
        username = request.args.get('username', '')
        if username == '':
            rows=[]
        else:
            userdata = db.execute("SELECT * FROM users WHERE username = ?", username)
            if(userdata):
                id = userdata[0]["id"]
                rows = db.execute("SELECT * FROM notes WHERE privacy = 'public' AND user_id = ?", id)
            else:
                rows=[]
        return render_template("discover.html", rows=rows)

    elif request.method == 'POST':
        q = request.json.get('q', '')
        users = db.execute("SELECT * FROM users WHERE username LIKE ?", ('%'+q+'%'))
        return render_template("search.html", users=users)


@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes():
    if request.method == 'GET':
        db.execute("INSERT INTO notes (user_id) VALUES (?)", session["user_id"])
        id = db.execute("SELECT * FROM notes ORDER BY id DESC LIMIT 1")[0]["id"]
        content = ""
        perms = True
        privacy = None
        name = ""
        method = "GET"

    else:
        if request.is_json:
            id = request.json.get('id')
        else:
            id = request.form.get('id')

        name = db.execute("SELECT * FROM notes WHERE id = ?", id)[0]["name"]
        owner = db.execute("SELECT * FROM notes WHERE id = ?", id)[0]["user_id"]
        filepath = db.execute("SELECT * FROM notes WHERE id = ?", id)[0]["path"]
        privacy = db.execute("SELECT * FROM notes WHERE id = ?", id)[0]["privacy"]
        method = "POST"
        with open(filepath, 'r') as file:
            content = file.read()

        if session["user_id"] != owner:
            perms = False
        else:
            perms = True

    return render_template("notes.html", content=content, name=name, id=id, perms=perms, privacy=privacy, method=method)




@app.route("/save", methods=["POST"])
@login_required
def save():
    filenames = []
    notes = db.execute("SELECT * FROM notes WHERE user_id = ?", session["user_id"])
    for note in notes:
        filenames.append(note["name"])
    content = request.json.get('content')
    filename = request.json.get('filename')
    privacy = request.json.get('privacy')
    method = request.json.get('method')
    id = request.json.get('id')
    if (filename in filenames) and (method == "GET"):
        return jsonify({'message': 'File with this name already exists', 'color': 'red'}), 400
    folder = os.path.join(NOTES_FOLDER, str(session["user_id"]))
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, (filename + ".txt"))
    oldfile = db.execute("SELECT * FROM notes WHERE id = ?", id)
    if oldfile:
        oldpath = oldfile[0].get("path")
        if oldpath:
            if os.path.exists(oldpath) and (filepath != oldpath):
                os.remove(oldpath)
    try:
        with open(filepath, 'w') as file:
            file.write(content)
        db.execute("UPDATE notes SET name = ?, privacy = ?, path = ? WHERE id = ?;", filename, privacy, filepath, id)
    except:
        return jsonify({'message': 'Filename contains forbidden characters', 'color': 'red'}), 400
    return jsonify({'message': 'File saved successfully', 'color': 'green'}), 200


@app.route("/delete", methods=["POST"])
@login_required
def delete():
    id = request.form.get('id')
    filepath = db.execute("SELECT * FROM notes WHERE id = ?", id)[0]["path"]
    os.remove(filepath)
    db.execute("DELETE FROM notes WHERE id = ?", id)
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
