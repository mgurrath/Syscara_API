import json
import sys

from utils.constant_manager import ConstantManager


class BuildCoreData:
    def __init__(self, data, attributes_class):
        self.data = data
        self.config_file = f"config/{attributes_class}.json"
        self.attributes = self.load_attributes_from_json(self.config_file)
        self.processed_data = self.concat_data()

    @staticmethod
    def load_attributes_from_json(file_path):
        with open(file_path, 'r') as file:
            attributes = json.load(file)

            # Manipulierte Config anwenden
            if 'vehicle' in str(file_path):
                Constant_manager = ConstantManager()

                attributes = Constant_manager.insert_vehicle_attributes_constants()

        return attributes

    def concat_data(self):
        processed_data = []

        # Attribute iterien
        for entry in self.data:
            for key, value in list(entry.items()):
                # Attribute auf Listen abfragen -> concats durchführen
                if isinstance(value, list):
                    # config-attribut finden
                    for config_key, config_value in self.attributes.items():
                        # Normallfall:
                        if config_value.get("label") == key:
                            # concat durchführen sofern nötig
                            if config_value.get("concat", None) is not None:
                                concat_str = config_value.get("concat")
                                # Listenwerte einlesen und generisch einsetzen
                                for item_index in range(len(value)):
                                    # Concat-String mit Werten ersetzen
                                    item_key = f"key{item_index}"
                                    concat_str = concat_str.replace(item_key, str(value[item_index]).strip())

                                entry[key] = concat_str
                else:
                    # Auf sonstige concats überprüfen
                    # Attribute durchiterieren
                    for config_key, config_value in self.attributes.items():
                        # Spaltenwerte überschreiben und alte Werte neu anlegen (zB. Firmenname)
                        if config_value.get("label") == key and "shift_data" in config_value:
                            entry = self.shift_data(entry, config_value)

                        # Attribut manipulieren sofern nötig (trivial)
                        elif config_value.get("label") == key:
                            # wenn concat-attr gefunden wird
                            if "concat" in config_value:
                                concat_str = config_value.get("concat")
                                concat_str = concat_str.replace("key0", str(value).strip())
                                entry[key] = concat_str

            processed_data.append(entry)
        return processed_data

    def shift_data(self, entry, value):
        target_column = entry.get(value.get("label"), '').strip()
        if target_column:
            # Kopie v. alten Wert erstellen
            old_value = str(entry[value.get("subName")]).strip()
            entry[value.get("name")] = old_value # alten Wert neu abspeichern
            entry[value.get("subName")] = entry[value.get("label")] # alte Speicherzelle überschreiben
        else:
            entry[value.get("name")] = ''

        # Unbrauchbare Spalte löschen
        try:
            del entry[value.get("label")]
        except Exception as e:
            print(f"Error in shift_data: {e}")

        return entry

    def __iter__(self):
        return iter(self.processed_data)

    def __str__(self):
        return str(self.processed_data)
