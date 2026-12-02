from flask import Flask, jsonify,render_template,redirect,url_for,request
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
                LIMIT 1
            """

            cursor.execute(sql)
            resultat = cursor.fetchone()

        # Affichage du template HTML avec les données récupérées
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

@app.route('/form', methods=['GET', 'POST'])
def formulaire():

    if request.method == 'POST':

        # Récupération des données du formulaire
        titre = request.form.get('titre')
        duree = request.form.get('duree')
        langue = request.form.get('langue')
        interdit = request.form.get('interdit')
        resume = request.form.get('resume')
        affiche = request.form.get('affiche')

        # Affichage des informations dans la console
        print("----- NOUVEAU FILM -----")
        print("Titre :", titre)
        print("Durée :", duree, "minutes")
        print("Langue :", langue)
        print("Interdit aux moins de 16 ans :", interdit)
        print("Résumé :", resume)
        print("Affiche :", affiche)
        print("------------------------")

    return render_template('formulaire.html', titre=titre)

if __name__ == '__main__':
    app.run(debug=True)
