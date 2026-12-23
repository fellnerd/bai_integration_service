from datetime import datetime

# Einzelwerte auf oberster Ebene (Attribute des XML-Wurzelelements)
ROOT_COLLECTION = "ROOT_ATTRIBUTES"


def transform_json(data):
    """Zerlegt die Nutzdaten in {Collection: (Eintraege, Schema)}.

    Jeder Schluessel der obersten Ebene wird uebernommen. Was sich nicht
    speichern laesst, loest eine Exception aus, damit der BAI-Client die
    Lieferung nicht quittiert.
    """
    if not isinstance(data, dict) or not data:
        raise ValueError("Nutzdaten sind leer oder kein JSON-Objekt")

    now = datetime.now()
    result = {}
    root_values = {}
    for key, value in data.items():
        if isinstance(value, dict):
            value = [value]
        if isinstance(value, list) and value and all(isinstance(i, dict) for i in value):
            result[key] = value
        else:
            root_values[key] = value

    if not result:
        raise ValueError("Keine speicherbaren Datensaetze enthalten")
    if root_values:
        root_values["__categories"] = list(result)
        result[ROOT_COLLECTION] = [root_values]

    batches = {}
    for category, items in result.items():
        schema = {}
        for item in items:
            item["__ingest_timestamp"] = now
            for key in item:
                if isinstance(item[key], dict):
                    item[key] = [item[key]]
                schema[key] = type(item[key]).__name__
        batches[category] = (items, schema)
    return batches
