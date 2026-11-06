import pymysql        #permet à Python de communiquer avec MySQL.
from config import Config     #récupère les paramètres de connexion(du config pour utiliser dans la db).


def get_db():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",          #permet de gérer les caractères spéciaux et les emojis.
        cursorclass=pymysql.cursors.DictCursor,    #renvoie chaque ligne comme un dictionnaire (row["titre"])
    )

#DONC Cette fonction permet de connecter l'app Flask à la bd MySQL (StudyShare).