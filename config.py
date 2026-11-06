class Config:
    SECRET_KEY = "change-moi-plus-tard"       #	Clé secrète utilisée pour sécuriser les sessions.
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 Mo max par fichier
    UPLOAD_FOLDER = "static/uploads"      # Dossier où les fichiers téléchargés seront stockés.  

    DB_HOST = "localhost"    # Adresse du serveur de base de données/MYSQL
    DB_USER = "root"         # Nom d'utilisateur pour se connecter à la base de données.
    DB_PASSWORD = ""          # vide avec XAMPP
    DB_NAME = "studyshare"    # Nom de la base de données.


#CONFIG:centralise tous les paramètres nécessaires au fonctionnement de l'app.