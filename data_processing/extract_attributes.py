import json
import sys
import traceback

from manager.constant_manager import ConstantManager


class ExtractAttributes:
    def __init__(self, file_path):
        self.file_path = file_path

    @staticmethod
    def load_attributes_from_json(file_path):
        # Statische Methode zum Laden der Attributskonfiguration aus einer JSON-Datei
        Constant_manager = ConstantManager()

        attributes = Constant_manager.insert_attributes_constants(file_path)

        return attributes

    def extract_attributes(self, processing_data_list):
        try:
            # Extrahiert Attribute aus den verarbeiteten Daten
            attributes_info = self.load_attributes_from_json(self.file_path)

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

        except Exception as e:
            print(f"Error: an error has appeared at extracting attributes, please check the config: {self.file_path}")
            print(f"Error: {e}")
            traceback.print_exc()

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
                            if isFirst:
                                for key, value in target_property.items():
                                    temp_data = data.get(key, "null")
                                    target_property = value
                                isFirst = False
                            else:
                                if not temp_data == "null":
                                    for key, value in target_property.items():
                                        temp_data = temp_data.get(key, "null")
                                        target_property = value

                        if not temp_data is None and temp_data != "null":
                            # Wert aus den Daten einlesen
                            attr_value.append(str(temp_data.get(target_property, "null")).strip())
                    else:
                        # sofern wert simple ist, einfach einlesen
                        attr_value.append(str(data.get(target_property, "null")).strip())


            else:

                # config-werte einlesen
                target_property = attr_info["name"]
                # Plain-werte erkennen und durchgeben
                if target_property == 'none':
                    attr_value = attr_info['plain_input']
                else:
                    temp_data = None
                    isFirst = True

                    # sofern dict also eingebetter wert, rekursiv iterieren bis negiert ist
                    if isinstance(target_property, dict):
                        while isinstance(target_property, dict):
                            if isFirst:
                                for key, value in target_property.items():
                                    temp_data = data.get(key, "null")
                                    target_property = value
                                isFirst = False
                            else:
                                for key, value in target_property.items():
                                    temp_data = temp_data.get(key, "null")
                                    target_property = value

                        if not temp_data is None and temp_data != "null":
                            # Wert aus den Daten einlesen
                            attr_value = str(temp_data.get(target_property, "null")).strip()

                    else:
                        # sofern wert simple ist, einfach einlesen
                        attr_value = str(data.get(target_property, "null")).strip()


            # Füge das Attribut zum extrahierten Daten-Wörterbuch hinzu
            extracted_attributes[attr_info["label"]] = attr_value


        # Wenn alle Attribute erfolgreich extrahiert wurden, füge das extrahierte Daten-Wörterbuch hinzu
        extracted_data.append(extracted_attributes)