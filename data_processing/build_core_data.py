import json
import sys
import traceback

from manager.constant_manager import ConstantManager


class BuildCoreData:
    def __init__(self, data, file_path):
        self.data = data
        self.file_path = file_path
        self.attributes = self.load_attributes_from_json(file_path)
        self.processed_data = self.concat_data()

    @staticmethod
    def load_attributes_from_json(file_path):
        # Setze Konstanten in Config ein
        Constant_manager = ConstantManager()

        attributes = Constant_manager.insert_attributes_constants(file_path)

        return attributes

    def concat_data(self):
        try:
            processed_data = []

            # Attribute iterien
            for entry in self.data:
                for key, value in list(entry.items()):
                    # Attribute auf Listen abfragen -> concats durchführen
                    if isinstance(value, list):
                        # config-attribut finden
                        for config_key, config_value in self.attributes.items():
                            # Parent-Attr. skippen
                            if isinstance(config_value, str):
                                continue

                            # Normallfall:
                            if config_value.get("label") == key:
                                # concat durchführen sofern nötig
                                if config_value.get("concat", None) is not None:
                                    concat_str = config_value.get("concat")
                                    # Listenwerte einlesen und generisch einsetzen
                                    for item_index in range(len(value)):
                                        # Concat-String mit Werten ersetzen
                                        item_key = f"part{item_index}"
                                        concat_str = concat_str.replace(item_key, str(value[item_index]).strip())

                                    entry[key] = concat_str
                    else:
                        # Auf sonstige concats überprüfen
                        # Attribute durchiterieren
                        for config_key, config_value in self.attributes.items():
                            # Parent-Attr. skippen
                            if isinstance(config_value, str):
                                continue

                            # Spaltenwerte überschreiben und alte Werte neu anlegen (zB. Firmenname)
                            if config_value.get("label") == key and "shift_data" in config_value:
                                entry = self.shift_data(entry, config_value)

                            # Attribut manipulieren sofern nötig (trivial)
                            elif config_value.get("label") == key:
                                # wenn concat-attr gefunden wird
                                if "concat" in config_value:
                                    concat_str = config_value.get("concat")
                                    concat_str = concat_str.replace("part0", str(value).strip())
                                    entry[key] = concat_str

                processed_data.append(entry)
            return processed_data
        except Exception as e:
            print(f"An error has appeared at concating the data at the core-data-Builder, please check the config: {self.file_path}")
            print(f"Error: {e}")
            traceback.print_exc()


    def shift_data(self, entry, value):
        # Sofern ein neuer Wert gefunden wird, dann alten Wert auf neue Speicherzelle auslagern
        target_column = entry.get(value.get("label"), '').strip()

        # Auf Existenz eines neuen Werts ueberpruefen
        if target_column:

            # Kopie v. alten Wert erstellen
            old_value = str(entry[value.get("subName")]).strip()

            # In Liste konvertieren fuer ordered structure
            entry_list = list(entry.items())

            # Index lokalisieren
            attr_idx = self.find_attr_index(value.get("subName"), entry_list)

            # Alten wert auf neue Speicherzelle neu auslagern
            entry_list.insert(attr_idx + 1, (value.get("name"),old_value))

            # zurueck konvertieren
            entry = dict(entry_list)

            entry[value.get("subName")] = entry[value.get("label")] # alte Speicherzelle überschreiben

        else:

            # In Liste konvertieren fuer ordered structure
            entry_list = list(entry.items())

            # Index lokalisieren
            attr_idx = self.find_attr_index(value.get("subName"), entry_list)

            # Alten wert auf neue Speicherzelle neu auslagern
            entry_list.insert(attr_idx + 1, (value.get("name"), ''))

            # zurueck konvertieren
            entry = dict(entry_list)


        # Unbrauchbare Spalte löschen
        try:
            del entry[value.get("label")]
        except Exception as e:
            print(f"Error in shift_data: {e}")

        return entry

    def find_attr_index(self, attr, entry_list):
        for index, (key, val) in enumerate(entry_list):
            if key == attr:
                return index

    def __iter__(self):
        return iter(self.processed_data)

    def __str__(self):
        return str(self.processed_data)

