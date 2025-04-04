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

    def extract_attributes_customer(self, processing_data_list):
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
            for customer_id, data in processing_data.items():
                # Überspringe Duplikate des Primärschlüssels
                if primary_key_attr and data.get(primary_key_attr) in key_values:
                    continue
                if primary_key_attr:
                    key_values.add(data.get(primary_key_attr))

                # Extrahiere Attribute aus den Daten gemäß der Konfiguration
                extracted_attributes = {}
                for attr_name, attr_info in attributes_info.items():
                    attr_value = data.get(attr_info["name"], None)  # Hole den Wert des Attributs aus den Daten
                    # Überspringe leere Primärschlüsselwerte
                    if attr_value == "" and attr_info.get("key", False):
                        break
                    # Füge das Attribut zum extrahierten Daten-Wörterbuch hinzu
                    extracted_attributes[attr_info["label"]] = attr_value
                else:
                    # Wenn alle Attribute erfolgreich extrahiert wurden, füge das extrahierte Daten-Wörterbuch hinzu
                    extracted_data.append(extracted_attributes)

        return extracted_data
