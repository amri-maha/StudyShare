import os
from flask import Flask
from config import Config
from db import get_db

app = Flask(__name__)        #Crée l'application Flask.
app.config.from_object(Config)    #Charge les paramètres de configuration.    

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)  #Crée static/uploads(dossier de stockage) s'il n'existe pas.

@app.route("/")             #définit la page d'accueil.
def index():
    return "Hello StudyShare"

@app.route("/test-db")       #teste la connexion à MySQL et affiche les catégories.
def test_db():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM categorie")
            categories = cur.fetchall()
    finally:
        conn.close()
    return "<br>".join(f"{c['id_categorie']} - {c['nom']}" for c in categories)


if __name__ == "__main__":
    app.run(debug=True)        #démarre le serveur Flask.


#Donc c'est le fichier principal du notre projet. Il permet de créer et démarrer l'application Flask, 
# de configurer le projet et de tester la connexion à la base de données MySQL.