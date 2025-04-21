import json
import sys

from utils.constant_manager import ConstantManager


class ExtractAttributes:
    def __init__(self, attributes_class):
        # Konstruktor, der den Pfad zur Attributskonfigurationsdatei basierend auf dem Klassennamen festlegt
        self.attributes_file_path = f"config\\{attributes_class}.json"

    @staticmethod
    def load_attributes_from_json(file_path):
        # Statische Methode zum Laden der Attributskonfiguration aus einer JSON-Datei
        with open(file_path, 'r') as file:
            attributes = json.load(file)  # Laden der JSON-Daten

        # Attribute manipulieren sofern notwendig
        if "vehicle" in str(file_path):
            Constant_manager = ConstantManager()

            attributes = Constant_manager.insert_vehicle_attributes_constants()

        return attributes

    def extract_attributes(self, processing_data_list):
        # Extrahiert Attribute aus den verarbeiteten Daten
        attributes_info = self.load_attributes_from_json(self.attributes_file_path)

        extracted_data = []  # Liste zur Speicherung der extrahierten Daten
        key_values = set()  # Menge zur Verfolgung bereits gesehener Primärschlüsselwerte

        #primary_key_attr = None
        # Bestimme den Primärschlüsselattributnamen
        #for attr_name, attr_info in attributes_info.items():
        #    if attr_info.get("key", False):
        #        primary_key_attr = attr_info["name"]

        # Iteriere über die verarbeiteten Daten
        for processing_data in processing_data_list:

            # Einbettungen entfernen
            first_child = next(iter(processing_data.values()))

            # Auf eine weitere Einbettung überprüfen
            if isinstance(first_child, dict):
                for data_key, data in processing_data.items():
                    self.extract_attributes_operator(data,extracted_data,key_values, attributes_info)
            else:
                # Sofern keine weitere Einbettung vorhanden ist
                self.extract_attributes_operator(processing_data,extracted_data, key_values, attributes_info)

        return extracted_data

    @staticmethod
    def extract_attributes_operator(data, extracted_data, key_values, attributes_info):
        # Extrahiere Attribute aus den Daten gemäß der Konfiguration
        extracted_attributes = {}
        for attr_name, attr_info in attributes_info.items():

            attr_value = None

            # Attribute auf Listen überprüfen und ggf. als diese behandeln
            if isinstance(attr_info["name"], list):
                attr_value = []

                # Liste mit Attributen durchgehen
                for item in attr_info["name"]:
                    # config-werte einlesen
                    target_property = item
                    temp_data = None
                    isFirst = True

                    # sofern dict (also eingebetter wert), rekursiv iterieren bis negiert ist
                    if isinstance(target_property, dict):
                        while isinstance(target_property, dict):
                            if isFirst == True:
                                for key, value in target_property.items():
                                    temp_data = data.get(key, None)
                                    target_property = value
                                isFirst = False
                            else:
                                for key, value in target_property.items():
                                    temp_data = temp_data.get(key, None)
                                    target_property = value

                        if not temp_data is None:
                            # Wert aus den Daten einlesen
                            attr_value.append(str(temp_data.get(target_property, "null")).strip())
                    else:
                        # sofern wert simple ist, einfach einlesen
                        attr_value.append(str(data.get(target_property, None)).strip())


            else:

                # config-werte einlesen
                target_property = attr_info["name"]
                temp_data = None
                isFirst = True

                # sofern dict also eingebetter wert, rekursiv iterieren bis negiert ist
                if isinstance(target_property, dict):
                    while isinstance(target_property, dict):
                        if isFirst:
                            for key, value in target_property.items():
                                temp_data = data.get(key, None)
                                target_property = value
                            isFirst = False
                        else:
                            for key, value in target_property.items():
                                temp_data = temp_data.get(key, None)
                                target_property = value

                    if not temp_data is None:
                        # Wert aus den Daten einlesen
                        attr_value = str(temp_data.get(target_property, None)).strip()

                else:
                    # sofern wert simple ist, einfach einlesen
                    attr_value = str(data.get(target_property, None)).strip()


            # Füge das Attribut zum extrahierten Daten-Wörterbuch hinzu
            extracted_attributes[attr_info["label"]] = attr_value


        # Wenn alle Attribute erfolgreich extrahiert wurden, füge das extrahierte Daten-Wörterbuch hinzu
        extracted_data.append(extracted_attributes)