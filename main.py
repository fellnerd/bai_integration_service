import os
from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from flask_pymongo import PyMongo
from schema_handler import apply_schema_defaults, update_schema
from transform_json import transform_json
from dotenv import load_dotenv
from datetime import datetime
from bson import ObjectId

# Load environment variables from .env file
load_dotenv()

def create_app(config=None):
    app = Flask(__name__)

    # Flask Configuration
    app.config.from_mapping(
        DEBUG=os.environ.get('DEBUG', 'False').lower() in ['true', '1', 't'],
        MONGO_URI=os.environ['MONGO_URI'],
        DATABASE_NAME=os.environ['DATABASE_NAME']
    )
    if config:
        app.config.update(config)

    # Setup CORS
    CORS(app)

    # Setup MongoDB
    mongo = PyMongo(app)

    # Route Definitions
    @app.route("/")
    def hello_world():
        return "Service is up and running. Version: latest-test"

    @app.route("/api/ingest", methods=["POST"])
    def ingest_data():
        try:
            data = request.get_json()
            batches = transform_json(data)
            db = mongo.cx[app.config['DATABASE_NAME']]

            # Alles oder nichts: Erst wenn jede Kategorie gespeichert ist, wird
            # bestaetigt. Bei einem Fehler wird das bereits Gespeicherte entfernt,
            # damit die erneute Lieferung keine Duplikate erzeugt.
            stored = []
            try:
                for category, (items, schema) in batches.items():
                    current_schema = update_schema(db["SCHEMAS"], f"{category}__SCHEMA", schema)
                    items = [apply_schema_defaults(item, current_schema) for item in items]
                    for item in items:
                        item["_id"] = ObjectId()
                    ids = [item["_id"] for item in items]
                    stored.append((category, ids))
                    result = db[category].insert_many(items)
                    if not result.acknowledged or len(result.inserted_ids) != len(items):
                        raise RuntimeError(f"Speichern nicht bestaetigt: {category}")
            except Exception:
                for category, ids in stored:
                    try:
                        db[category].delete_many({"_id": {"$in": ids}})
                    except Exception as e:
                        app.logger.error(f"Aufraeumen fehlgeschlagen ({category}): {e}")
                raise
        except Exception as e:
            app.logger.exception(f"Nicht gespeichert, wird nicht quittiert: {e}")
            return jsonify({"error": "An internal error occurred"}), 500

        # Ab hier sind die Daten gespeichert. Fehler in der Statistik duerfen
        # keine erneute Lieferung ausloesen.
        for category, ids in stored:
            try:
                db["bai_metric"].insert_one({"timestamp": datetime.now(), "collection": category, "total_items": len(ids)})
                schema_doc = db["SCHEMAS"].find_one({"schema_name": f"{category}__SCHEMA"})
                first_document = db[category].find_one()
                missing = {k: "" for k in schema_doc["schema"] if k not in first_document}
                if missing:
                    db[category].update_one({"_id": first_document["_id"]}, {"$set": missing})
            except Exception as e:
                app.logger.error(f"Statistik/Schema nicht aktualisiert ({category}): {e}")

        return jsonify({"message": "Data stored", "id": str([str(i) for _, ids in stored for i in ids])})

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5001')))
