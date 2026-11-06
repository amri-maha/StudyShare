import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                         login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from db import get_db

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Veuillez vous connecter."
login_manager.login_message_category = "warning"


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id_utilisateur"]
        self.nom = row["nom"]
        self.prenom = row["prenom"]
        self.email = row["email"]
        self.role = row["role"]
        self.statut = row["statut"]


@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM utilisateur WHERE id_utilisateur = %s", (user_id,))
            row = cur.fetchone()
    finally:
        conn.close()
    return User(row) if row else None


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nom = request.form["nom"].strip()
        prenom = request.form["prenom"].strip()
        email = request.form["email"].strip().lower()
        mdp = request.form["mot_de_passe"]
        role = request.form.get("role", "etudiant")

        if role not in ("etudiant", "professeur"):
            role = "etudiant"
        if len(mdp) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.", "danger")
            return render_template("register.html")

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM utilisateur WHERE email = %s", (email,))
                if cur.fetchone():
                    flash("Cet email est déjà utilisé.", "danger")
                    return render_template("register.html")
                cur.execute(
                    "INSERT INTO utilisateur (nom, prenom, email, mot_de_passe, role) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (nom, prenom, email, generate_password_hash(mdp), role),
                )
            conn.commit()
        finally:
            conn.close()

        flash("Compte créé, vous pouvez vous connecter.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        mdp = request.form["mot_de_passe"]

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM utilisateur WHERE email = %s", (email,))
                row = cur.fetchone()
        finally:
            conn.close()

        if row and check_password_hash(row["mot_de_passe"], mdp):
            if row["statut"] == "bloque":
                flash("Votre compte est bloqué.", "danger")
                return render_template("login.html")
            login_user(User(row))
            flash("Connexion réussie.", "success")
            return redirect(url_for("index"))
        flash("Email ou mot de passe incorrect.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("index"))


@app.route("/admin-test")
@role_required("admin")
def admin_test():
    return "Page réservée à l'administrateur."


@app.errorhandler(403)
def forbidden(e):
    return "Accès interdit (403) : vous n'avez pas le droit d'ouvrir cette page.", 403


if __name__ == "__main__":
    app.run(debug=True)