import os
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for, flash,abort, send_from_directory)
from werkzeug.utils import secure_filename
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                         login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from db import get_db

import pymysql
import uuid

app = Flask(__name__)            #creation de l'application Flask
app.config.from_object(Config)        #definition de la configuration de l'application à partir de la classe Config
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")    #donne à Flask le chemin complet du dossier static/uploads, pour que les fichiers soient toujours enregistrés au bon endroit.
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)  # creer le dossier de stockage des fichiers uploadés s'il n'existe pas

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


def run_write(sql, params):
    """Exécute un INSERT/UPDATE/DELETE. Renvoie False si la base refuse (ex. ligne encore utilisée)."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
        return True
    except pymysql.err.IntegrityError:
        conn.rollback()
        return False
    finally:
        conn.close()


@app.route("/admin/referentiels")
@role_required("admin")
def referentiels():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM matiere ORDER BY niveau, nom")
            matieres = cur.fetchall()
            cur.execute("SELECT * FROM categorie ORDER BY nom")
            categories = cur.fetchall()
    finally:
        conn.close()
    return render_template("admin_referentiels.html", matieres=matieres, categories=categories)


# ---------- Matières ----------
@app.route("/admin/matiere/ajouter", methods=["POST"])
@role_required("admin")
def matiere_ajouter():
    nom = request.form["nom"].strip()
    niveau = request.form["niveau"].strip()
    if not nom or not niveau:
        flash("Nom et niveau obligatoires.", "danger")
    else:
        run_write("INSERT INTO matiere (nom, niveau) VALUES (%s, %s)", (nom, niveau))
        flash("Matière ajoutée.", "success")
    return redirect(url_for("referentiels"))


@app.route("/admin/matiere/<int:id>/modifier", methods=["POST"])
@role_required("admin")
def matiere_modifier(id):
    nom = request.form["nom"].strip()
    niveau = request.form["niveau"].strip()
    if not nom or not niveau:
        flash("Nom et niveau obligatoires.", "danger")
    else:
        run_write("UPDATE matiere SET nom=%s, niveau=%s WHERE id_matiere=%s", (nom, niveau, id))
        flash("Matière modifiée.", "success")
    return redirect(url_for("referentiels"))


@app.route("/admin/matiere/<int:id>/supprimer", methods=["POST"])
@role_required("admin")
def matiere_supprimer(id):
    if run_write("DELETE FROM matiere WHERE id_matiere=%s", (id,)):
        flash("Matière supprimée.", "success")
    else:
        flash("Impossible de supprimer : des ressources utilisent cette matière.", "danger")
    return redirect(url_for("referentiels"))


# ---------- Catégories ----------
@app.route("/admin/categorie/ajouter", methods=["POST"])
@role_required("admin")
def categorie_ajouter():
    nom = request.form["nom"].strip()
    if not nom:
        flash("Le nom est obligatoire.", "danger")
    else:
        run_write("INSERT INTO categorie (nom) VALUES (%s)", (nom,))
        flash("Catégorie ajoutée.", "success")
    return redirect(url_for("referentiels"))


@app.route("/admin/categorie/<int:id>/modifier", methods=["POST"])
@role_required("admin")
def categorie_modifier(id):
    nom = request.form["nom"].strip()
    if not nom:
        flash("Le nom est obligatoire.", "danger")
    else:
        run_write("UPDATE categorie SET nom=%s WHERE id_categorie=%s", (nom, id))
        flash("Catégorie modifiée.", "success")
    return redirect(url_for("referentiels"))


@app.route("/admin/categorie/<int:id>/supprimer", methods=["POST"])
@role_required("admin")
def categorie_supprimer(id):
    if run_write("DELETE FROM categorie WHERE id_categorie=%s", (id,)):
        flash("Catégorie supprimée.", "success")
    else:
        flash("Impossible de supprimer : des ressources utilisent cette catégorie.", "danger")
    return redirect(url_for("referentiels"))


ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "doc", "ppt", "xlsx", "txt"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(fichier):
    """Enregistre le fichier sous un nom unique. Renvoie (nom_stocké, extension, taille)."""
    ext = fichier.filename.rsplit(".", 1)[1].lower()
    stored = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(app.config["UPLOAD_FOLDER"], stored)
    fichier.save(path)
    return stored, ext, os.path.getsize(path)


def delete_file(stored):
    path = os.path.join(app.config["UPLOAD_FOLDER"], stored)
    if os.path.exists(path):
        os.remove(path)


def get_referentiels():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM matiere ORDER BY niveau, nom")
            matieres = cur.fetchall()
            cur.execute("SELECT * FROM categorie ORDER BY nom")
            categories = cur.fetchall()
    finally:
        conn.close()
    return matieres, categories


def get_ressource(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM ressource WHERE id_ressource = %s", (id,))
            return cur.fetchone()
    finally:
        conn.close()


def lire_formulaire(matieres, categories):
    titre = request.form.get("titre", "").strip()
    description = request.form.get("description", "").strip()
    id_matiere = request.form.get("id_matiere", "")
    id_categorie = request.form.get("id_categorie", "")
    erreurs = []
    if not titre:
        erreurs.append("Le titre est obligatoire.")
    if id_matiere not in {str(m["id_matiere"]) for m in matieres}:
        erreurs.append("Matière invalide.")
    if id_categorie not in {str(c["id_categorie"]) for c in categories}:
        erreurs.append("Catégorie invalide.")
    return titre, description, id_matiere, id_categorie, erreurs


@app.route("/ajouter", methods=["GET", "POST"])
@role_required("etudiant", "professeur", "admin")
def ajouter():
    matieres, categories = get_referentiels()
    if request.method == "POST":
        titre, description, id_matiere, id_categorie, erreurs = lire_formulaire(matieres, categories)
        fichier = request.files.get("fichier")
        if not fichier or not fichier.filename:
            erreurs.append("Veuillez choisir un fichier.")
        elif not allowed_file(fichier.filename):
            erreurs.append("Format non autorisé (PDF, DOCX, PPTX, DOC, PPT, XLSX, TXT).")

        if erreurs:
            for e in erreurs:
                flash(e, "danger")
            form = {"titre": titre, "description": description,
                    "id_matiere": id_matiere, "id_categorie": id_categorie}
            return render_template("ressource_form.html", ressource=form, edition=False,
                                   matieres=matieres, categories=categories)

        stored, ext, taille = save_upload(fichier)
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO ressource (titre, description, nom_fichier, format, taille, "
                    "id_auteur, id_matiere, id_categorie) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (titre, description, stored, ext, taille,
                     current_user.id, id_matiere, id_categorie),
                )
            conn.commit()
        finally:
            conn.close()
        flash("Ressource publiée.", "success")
        return redirect(url_for("mes_publications"))

    return render_template("ressource_form.html", ressource=None, edition=False,
                           matieres=matieres, categories=categories)


@app.route("/modifier/<int:id>", methods=["GET", "POST"])
@login_required
def modifier(id):
    ressource = get_ressource(id)
    if not ressource:
        abort(404)
    if current_user.role != "admin" and ressource["id_auteur"] != current_user.id:
        abort(403)

    matieres, categories = get_referentiels()
    if request.method == "POST":
        titre, description, id_matiere, id_categorie, erreurs = lire_formulaire(matieres, categories)
        fichier = request.files.get("fichier")
        nouveau = bool(fichier and fichier.filename)
        if nouveau and not allowed_file(fichier.filename):
            erreurs.append("Format non autorisé (PDF, DOCX, PPTX, DOC, PPT, XLSX, TXT).")

        if erreurs:
            for e in erreurs:
                flash(e, "danger")
            form = {"titre": titre, "description": description,
                    "id_matiere": id_matiere, "id_categorie": id_categorie,
                    "nom_fichier": ressource["nom_fichier"]}
            return render_template("ressource_form.html", ressource=form, edition=True,
                                   matieres=matieres, categories=categories)

        conn = get_db()
        try:
            with conn.cursor() as cur:
                if nouveau:
                    stored, ext, taille = save_upload(fichier)
                    cur.execute(
                        "UPDATE ressource SET titre=%s, description=%s, id_matiere=%s, "
                        "id_categorie=%s, nom_fichier=%s, format=%s, taille=%s "
                        "WHERE id_ressource=%s",
                        (titre, description, id_matiere, id_categorie, stored, ext, taille, id),
                    )
                else:
                    cur.execute(
                        "UPDATE ressource SET titre=%s, description=%s, id_matiere=%s, "
                        "id_categorie=%s WHERE id_ressource=%s",
                        (titre, description, id_matiere, id_categorie, id),
                    )
            conn.commit()
        finally:
            conn.close()
        if nouveau:
            delete_file(ressource["nom_fichier"])
        flash("Ressource modifiée.", "success")
        return redirect(url_for("mes_publications"))

    return render_template("ressource_form.html", ressource=ressource, edition=True,
                           matieres=matieres, categories=categories)


@app.route("/supprimer/<int:id>", methods=["POST"])
@login_required
def supprimer(id):
    ressource = get_ressource(id)
    if not ressource:
        abort(404)
    if current_user.role != "admin" and ressource["id_auteur"] != current_user.id:
        abort(403)

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM ressource WHERE id_ressource = %s", (id,))
        conn.commit()
    finally:
        conn.close()
    delete_file(ressource["nom_fichier"])
    flash("Ressource supprimée.", "success")
    return redirect(url_for("mes_publications"))


@app.route("/mes-publications")
@login_required
def mes_publications():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT r.*, m.nom AS matiere, c.nom AS categorie "
                "FROM ressource r "
                "JOIN matiere m ON r.id_matiere = m.id_matiere "
                "JOIN categorie c ON r.id_categorie = c.id_categorie "
                "WHERE r.id_auteur = %s ORDER BY r.date_publication DESC",
                (current_user.id,),
            )
            ressources = cur.fetchall()
    finally:
        conn.close()
    return render_template("mes_publications.html", ressources=ressources)


@app.errorhandler(413)
def fichier_trop_gros(e):
    flash("Fichier trop volumineux (10 Mo maximum).", "danger")
    return redirect(url_for("mes_publications"))
#______________________________________fin etape 6__________________________________________

#______________________________________debut etape 7________________________________________
def get_ressource_detail(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT r.*, m.nom AS matiere, m.niveau AS niveau, c.nom AS categorie, "
                "u.nom AS auteur_nom, u.prenom AS auteur_prenom "
                "FROM ressource r "
                "JOIN matiere m ON r.id_matiere = m.id_matiere "
                "JOIN categorie c ON r.id_categorie = c.id_categorie "
                "JOIN utilisateur u ON r.id_auteur = u.id_utilisateur "
                "WHERE r.id_ressource = %s",
                (id,),
            )
            return cur.fetchone()
    finally:
        conn.close()


def peut_voir(ressource):
    """Une ressource masquée n'est visible que par son auteur et l'admin."""
    if ressource["statut"] == "publie":
        return True
    return current_user.role == "admin" or ressource["id_auteur"] == current_user.id


@app.route("/ressource/<int:id>")
@login_required
def detail(id):
    ressource = get_ressource_detail(id)
    if not ressource or not peut_voir(ressource):
        abort(404)

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE ressource SET nb_vues = nb_vues + 1 WHERE id_ressource = %s", (id,))
        conn.commit()
    finally:
        conn.close()
    ressource["nb_vues"] += 1

    return render_template("detail.html", r=ressource)


@app.route("/telecharger/<int:id>")
@login_required
def telecharger(id):
    ressource = get_ressource_detail(id)
    if not ressource or not peut_voir(ressource):
        abort(404)

    chemin = os.path.join(app.config["UPLOAD_FOLDER"], ressource["nom_fichier"])
    if not os.path.exists(chemin):
        flash("Le fichier est introuvable sur le serveur.", "danger")
        return redirect(url_for("detail", id=id))

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE ressource SET nb_telechargements = nb_telechargements + 1 "
                "WHERE id_ressource = %s", (id,))
        conn.commit()
    finally:
        conn.close()

    nom = secure_filename(ressource["titre"]) or "ressource"
    return send_from_directory(
        app.config["UPLOAD_FOLDER"], ressource["nom_fichier"],
        as_attachment=True, download_name=f"{nom}.{ressource['format']}",
    )


@app.errorhandler(404)
def introuvable(e):
    return "Page ou ressource introuvable (404).", 404
#_______________________fin etape 7___________________________________


if __name__ == "__main__":
    app.run(debug=True)