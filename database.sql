CREATE DATABASE IF NOT EXISTS studyshare CHARACTER SET utf8mb4;
USE studyshare;

CREATE TABLE utilisateur (
  id_utilisateur INT AUTO_INCREMENT PRIMARY KEY,
  nom VARCHAR(50) NOT NULL,
  prenom VARCHAR(50) NOT NULL,
  email VARCHAR(100) NOT NULL UNIQUE,
  mot_de_passe VARCHAR(255) NOT NULL,
  role ENUM('etudiant','professeur','admin') DEFAULT 'etudiant',
  statut ENUM('actif','bloque') DEFAULT 'actif',
  date_inscription DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE matiere (
  id_matiere INT AUTO_INCREMENT PRIMARY KEY,
  nom VARCHAR(100) NOT NULL,
  niveau VARCHAR(20) NOT NULL
);

CREATE TABLE categorie (
  id_categorie INT AUTO_INCREMENT PRIMARY KEY,
  nom VARCHAR(50) NOT NULL
);

CREATE TABLE ressource (
  id_ressource INT AUTO_INCREMENT PRIMARY KEY,
  titre VARCHAR(150) NOT NULL,
  description TEXT,
  nom_fichier VARCHAR(255) NOT NULL,
  format VARCHAR(10),
  taille INT,
  nb_vues INT DEFAULT 0,
  nb_telechargements INT DEFAULT 0,
  statut ENUM('publie','masque') DEFAULT 'publie',
  date_publication DATETIME DEFAULT CURRENT_TIMESTAMP,
  id_auteur INT NOT NULL,
  id_matiere INT NOT NULL,
  id_categorie INT NOT NULL,
  FOREIGN KEY (id_auteur) REFERENCES utilisateur(id_utilisateur),
  FOREIGN KEY (id_matiere) REFERENCES matiere(id_matiere),
  FOREIGN KEY (id_categorie) REFERENCES categorie(id_categorie)
);

CREATE TABLE favori (
  id_utilisateur INT,
  id_ressource INT,
  date_ajout DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_utilisateur, id_ressource),
  FOREIGN KEY (id_utilisateur) REFERENCES utilisateur(id_utilisateur) ON DELETE CASCADE,
  FOREIGN KEY (id_ressource) REFERENCES ressource(id_ressource) ON DELETE CASCADE
);

-- Ajout : signalements de ressources par les utilisateurs
DROP TABLE IF EXISTS signalement;
CREATE TABLE signalement (
  id_signalement INT AUTO_INCREMENT PRIMARY KEY,
  id_ressource INT NOT NULL,
  id_utilisateur INT NOT NULL,
  motif VARCHAR(100) NOT NULL,
  details TEXT,
  traite TINYINT(1) DEFAULT 0,
  date_signalement DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_ressource) REFERENCES ressource(id_ressource) ON DELETE CASCADE,
  FOREIGN KEY (id_utilisateur) REFERENCES utilisateur(id_utilisateur) ON DELETE CASCADE
);

INSERT INTO categorie (nom) VALUES ('Cours'),('TD'),('Examen'),('Résumé'),('Corrigé');
INSERT INTO matiere (nom, niveau) VALUES ('Java','sem1'),('Heuristique','sem1'),('Machine Learning','sem1'),('Programmation web','sem1'),('Deep Learning','sem2');
-- Ajouter le niveau et le diplôme aux ressources
ALTER TABLE ressource
ADD COLUMN niveau VARCHAR(20) NOT NULL DEFAULT '1ère année',
ADD COLUMN diplome VARCHAR(10) NOT NULL DEFAULT 'IDSD';



-- une table intermédiaire matiere_niveau permettra d'associer plusieurs niveaux à une matière.
CREATE TABLE matiere_niveau (
    id_matiere INT NOT NULL,
    niveau VARCHAR(20) NOT NULL,
    PRIMARY KEY (id_matiere, niveau),
    FOREIGN KEY (id_matiere)
        REFERENCES matiere(id_matiere)
        ON DELETE CASCADE
);
-- Niveau de départ des matières existantes (à ajuster depuis la page admin)
INSERT INTO matiere_niveau (id_matiere, niveau)
SELECT id_matiere, '1ère année' FROM matiere;
-- La colonne niveau de matiere devient inutile : les niveaux sont dans matiere_niveau
ALTER TABLE matiere DROP COLUMN niveau;

--création de l'utilisateur admin
UPDATE utilisateur SET role = 'admin' WHERE email = "boukadidamariem63@gmail.com";
SELECT id_utilisateur, email, role FROM utilisateur;
-- Nouvelle catégorie TP (sans doublon)
USE studyshare;

INSERT INTO categorie (nom)
SELECT 'TP' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM categorie WHERE nom = 'TP');

SELECT * FROM categorie;