
from flask import Flask, jsonify, render_template, redirect, url_for, request
import pymysql
import pymysql.cursors
from config import Config

app = Flask(__name__)


def get_db_connection():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route('/')
def home():
    connection = None

    try:
        # Connexion à la base de données
        connection = get_db_connection()

        with connection.cursor() as cursor:

            sql = """
                SELECT
                    seance.id AS id_seance,
                    seance.date AS horaire,
                    seance.langue,
                    film.id AS id_film,
                    film.nom_film AS titre_film,
                    salle.id AS id_salle,
                    salle.num_salle AS numero_salle
                FROM seance
                JOIN film
                    ON film.id_seance = seance.id
                JOIN salle
                    ON salle.id_film = film.id
                ORDER BY ABS(
                    TIMESTAMPDIFF(SECOND, NOW(), seance.date)
                ) ASC
            """

            cursor.execute(sql)
            print(sql)
            resultat = cursor.fetchone()
            print(resultat)

        # Affichage du template HTML
        return render_template('index.html', seance=resultat)

    except pymysql.MySQLError as error:
        return jsonify({
            "statut": "erreur",
            "message": str(error)
        }), 500

    finally:
        if connection is not None:
            connection.close()


# Route sans variable : redirection vers l'accueil
@app.route('/film/')
def film_sans_variable():
    return redirect(url_for('home'))


# Route avec variable : affichage des informations du film
@app.route('/film/<int:id_film>')
def film_avec_variable(id_film):

    connection = None

    # Association entre les identifiants des films et leurs affiches
    affiches = {
        1: "affiche-croquette.jpg",
        2: "affiche-smile.jpg",
        3: "affiche-leemiller.png",
        4: "backrooms.webp"
    }

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:

            sql = """
                SELECT
                    film.id AS id_film,
                    film.nom_film AS titre_film,
                    film.resume AS resume,
                    seance.date AS horaire,
                    seance.langue,
                    salle.num_salle AS numero_salle
                FROM film
                LEFT JOIN seance
                    ON film.id_seance = seance.id
                LEFT JOIN salle
                    ON salle.id_film = film.id
                WHERE film.id = %s
            """

            cursor.execute(sql, (id_film,))
            resultat = cursor.fetchone()

        if resultat is None:
            return "Film introuvable", 404

        # Choix de l'affiche selon l'identifiant du film
        nom_affiche = affiches.get(
            id_film, "affiche-defaut.png"
        )

        return render_template(
            'film.html',
            film=resultat,
            affiche=nom_affiche
        )

    except pymysql.MySQLError as error:
        return f"Erreur SQL : {str(error)}", 500

    finally:
        if connection is not None:
            connection.close()


@app.route('/seance/<int:numSalle>')
def seances(numSalle):

    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:

            sql = """
                SELECT
                    seance.id AS id_seance,
                    seance.date AS horaire,
                    seance.langue,
                    film.id AS id_film,
                    film.nom_film AS titre_film,
                    film.resume,
                    salle.num_salle AS numero_salle

                FROM salle

                INNER JOIN film
                    ON salle.id_film = film.id

                INNER JOIN seance
                    ON film.id_seance = seance.id

                WHERE salle.num_salle = %s

                ORDER BY seance.date ASC
            """

            cursor.execute(sql, (numSalle,))
            resultat = cursor.fetchall()

            print("Salle demandée :", numSalle)
            print("Séances trouvées :", resultat)

        return render_template(
            'seance.html',
            seances=resultat,
            numSalle=numSalle
        )

    except pymysql.MySQLError as error:
        return f"Erreur SQL : {str(error)}", 500

    finally:
        if connection is not None:
            connection.close()


@app.route('/getseance/<int:numSalle>')
def getseances(numSalle):

    connection = None

    try:
        # Connexion à la base de données
        connection = get_db_connection()

        with connection.cursor() as cursor:

            sql = """
                SELECT
                    seance.date AS horaire,
                    film.nom_film AS titre,
                    seance.langue AS version,
                    '' AS interdiction

                FROM seance

                JOIN film
                    ON film.id_seance = seance.id

                JOIN salle
                    ON salle.id_film = film.id

                WHERE salle.num_salle = %s

                ORDER BY seance.date ASC
            """

            cursor.execute(sql, (numSalle,))
            resultat = cursor.fetchall()

            # Transformation des résultats en JSON
            seances_json = []

            for seance in resultat:

                seances_json.append({
                    "horaire": seance["horaire"].strftime("%Hh%M"),
                    "titre": seance["titre"],
                    "version": seance["version"],
                    "interdiction": seance["interdiction"]
                })

        # Retourner uniquement le JSON
        return jsonify(seances_json)

    except pymysql.MySQLError as error:
        return jsonify({
            "erreur": str(error)
        }), 500

    finally:
        if connection is not None:
            connection.close()




@app.route('/admin/add_film', methods=['GET', 'POST'])
def add_film():

    connection = None

    if request.method == 'POST':

        # Récupération des champs
        titre = request.form.get('titre', '').strip()
        duree = request.form.get('duree', '').strip()
        langue = request.form.get('langue', '').strip()
        interdit = 1 if request.form.get('interdit') == 'oui' else 0
        resume = request.form.get('resume', '').strip()
        affiche = request.form.get('affiche', '').strip()

        # Vérification du titre
        if not titre:
            return render_template(
                'admin/add_film.html',
                erreur="Le titre est obligatoire."
            )

        if len(titre) > 100:
            return render_template(
                'admin/add_film.html',
                erreur="Le titre ne doit pas dépasser 100 caractères."
            )

        # Vérification de la durée
        try:
            duree = int(duree)
        except (ValueError, TypeError):
            return render_template(
                'admin/add_film.html',
                erreur="La durée doit être un nombre entier."
            )

        if duree < 1 or duree > 600:
            return render_template(
                'admin/add_film.html',
                erreur="La durée doit être comprise entre 1 et 600 minutes."
            )

        # Vérification de la langue
        langues_autorisees = [
            "Français",
            "Anglais",
            "Espagnol",
            "Allemand",
            "Japonais",
            "Chinois",
            "Autre"
        ]

        if langue not in langues_autorisees:
            return render_template(
                'admin/add_film.html',
                erreur="La langue sélectionnée est invalide."
            )

        # Vérification du résumé
        if not resume:
            return render_template(
                'admin/add_film.html',
                erreur="Le résumé est obligatoire."
            )

        if len(resume) > 600:
            return render_template(
                'admin/add_film.html',
                erreur="Le résumé ne doit pas dépasser 600 caractères."
            )

        # Vérification de l'affiche
        if not affiche:
            return render_template(
                'admin/add_film.html',
                erreur="L'affiche est obligatoire."
            )

        try:
            connection = get_db_connection()

            with connection.cursor() as cursor:

                sql = """
                    INSERT INTO film
                    (nom_film, duree, interdit, resume, langue, affiche)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """

                valeurs = (
                    titre,
                    duree,
                    interdit,
                    resume,
                    langue,
                    affiche
                )

                cursor.execute(sql, valeurs)
                connection.commit()

            return render_template(
                'admin/add_film.html',
                film_enregistre=titre
            )

        except pymysql.MySQLError as error:

            if connection:
                connection.rollback()

            print("Erreur SQL :", error)

            return render_template(
                'admin/add_film.html',
                erreur="Erreur lors de l'enregistrement du film."
            )

        finally:
            if connection:
                connection.close()

    return render_template('admin/add_film.html')




if __name__ == '__main__':
    app.run(debug=True)
