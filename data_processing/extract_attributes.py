import json

class ExtractAttributes:
    def __init__(self, attributes_class):
        # Konstruktor, der den Pfad zur Attributskonfigurationsdatei basierend auf dem Klassennamen festlegt
        self.attributes_file_path = f"config\\{attributes_class}.json"

    @staticmethod
    def load_attributes_from_json(file_path):
        # Statische Methode zum Laden der Attributskonfiguration aus einer JSON-Datei
        with open(file_path, 'r') as file:
            attributes = json.load(file)  # Laden der JSON-Daten
        return attributes

    def extract_attributes(self, processing_data_list):
        # Extrahiert Attribute aus den verarbeiteten Daten
        attributes_info = self.load_attributes_from_json(self.attributes_file_path)
        extracted_data = []  # Liste zur Speicherung der extrahierten Daten
        key_values = set()  # Menge zur Verfolgung bereits gesehener Primärschlüsselwerte

        primary_key_attr = None
        # Bestimme den Primärschlüsselattributnamen
        for attr_name, attr_info in attributes_info.items():
            if attr_info.get("key", False):
                primary_key_attr = attr_info["name"]

        # Iteriere über die verarbeiteten Daten
        for processing_data in processing_data_list:

            # Erstes Kind-element fetchen
            first_child = next(iter(processing_data.values()))

            # Auf weitere Einbettung überprüfen
            if isinstance(first_child, dict):
                for data_key, data in processing_data.items():
                    self.extract_attributes_operator(data,extracted_data,primary_key_attr,key_values, attributes_info)
            else:
                # Sofern keine weitere Vertiefung vorhanden ist
                self.extract_attributes_operator(processing_data,extracted_data,primary_key_attr, key_values, attributes_info)

        return extracted_data

    @staticmethod
    def extract_attributes_operator(data, extracted_data, primary_key_attr, key_values, attributes_info):
        # Überspringe Duplikate des Primärschlüssels
        if primary_key_attr and data.get(primary_key_attr) in key_values:
            return
        if primary_key_attr:
            key_values.add(data.get(primary_key_attr))

        # Extrahiere Attribute aus den Daten gemäß der Konfiguration
        extracted_attributes = {}
        for attr_name, attr_info in attributes_info.items():
            # Attribute auf Listen überprüfen und ggf. als diese behandeln
            if isinstance(attr_info["name"], list):
                attr_value = []
                for property in attr_info["name"]:
                    # Auf dicts überprüfen, wenn ja tiefensuche machen
                    if not isinstance(data.get(property), dict):
                        attr_value.append(data.get(property, None))
                    else:
                        for key, value in data.get(property).items():
                            attr_value.append(value.get(property, None))
            else:
                # Auf dicts überprüfen, wenn ja tiefensuche machen
                if not isinstance(data.get(attr_info["name"]), dict):
                    attr_value = data.get(attr_info["name"], None)  # Hole den Wert des Attributs aus den Daten
                else:
                    print(data.get(attr_info["name"]))
                    for key, value in data.get(attr_info["name"]).items():
                        attr_value = value.get(attr_info["name"], None)

            # Überspringe leere Primärschlüsselwerte
            if attr_value == "" and attr_info.get("key", False):
                break
            # Füge das Attribut zum extrahierten Daten-Wörterbuch hinzu
            extracted_attributes[attr_info["label"]] = attr_value
        else:
            # Wenn alle Attribute erfolgreich extrahiert wurden, füge das extrahierte Daten-Wörterbuch hinzu
            extracted_data.append(extracted_attributes)