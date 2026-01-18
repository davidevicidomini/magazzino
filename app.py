from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime
from flask import render_template


app = Flask(__name__)
CORS(app)

# Database SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# =====================
# MODELLI
# =====================

class Prodotto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codice = db.Column(db.String(50), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    categoria = db.Column(db.String(50))
    quantita = db.Column(db.Integer, default=0)
    prezzo = db.Column(db.Float)
    soglia_minima = db.Column(db.Integer, default=0)

class Movimento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prodotto_id = db.Column(db.Integer, db.ForeignKey('prodotto.id'))
    tipo = db.Column(db.String(10))  # carico / scarico
    quantita = db.Column(db.Integer)
    data = db.Column(db.DateTime, default=datetime.utcnow)
    nota = db.Column(db.String(200))


# =====================
# API PRODOTTI
# =====================

@app.route("/prodotti", methods=["GET"])
def lista_prodotti():
    prodotti = Prodotto.query.all()
    return jsonify([
        {
            "id": p.id,
            "codice": p.codice,
            "nome": p.nome,
            "categoria": p.categoria,
            "quantita": p.quantita,
            "prezzo": p.prezzo,
            "soglia_minima": p.soglia_minima
        } for p in prodotti
    ])

@app.route("/prodotti", methods=["POST"])
def aggiungi_prodotto():
    data = request.json
    prodotto = Prodotto(
        codice=data["codice"],
        nome=data["nome"],
        categoria=data.get("categoria"),
        quantita=data.get("quantita", 0),
        prezzo=data.get("prezzo"),
        soglia_minima=data.get("soglia_minima", 0)
    )
    db.session.add(prodotto)
    db.session.commit()
    return jsonify({"messaggio": "Prodotto aggiunto"}), 201


# =====================
# MOVIMENTI MAGAZZINO
# =====================

@app.route("/movimenti", methods=["POST"])
def movimento():
    data = request.json
    prodotto = Prodotto.query.get(data["prodotto_id"])

    if not prodotto:
        return jsonify({"errore": "Prodotto non trovato"}), 404

    if data["tipo"] == "scarico" and prodotto.quantita < data["quantita"]:
        return jsonify({"errore": "Quantità insufficiente"}), 400

    if data["tipo"] == "carico":
        prodotto.quantita += data["quantita"]
    else:
        prodotto.quantita -= data["quantita"]

    mov = Movimento(
        prodotto_id=prodotto.id,
        tipo=data["tipo"],
        quantita=data["quantita"],
        nota=data.get("nota")
    )

    db.session.add(mov)
    db.session.commit()
    return jsonify({"messaggio": "Movimento registrato"})


# =====================
# AVVIO
# =====================

@app.route("/")
def home():
    return render_template("index.html")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run()
