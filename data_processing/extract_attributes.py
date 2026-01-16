"""
Attribute extraction module for processing raw API data.

This module extracts specific attributes from nested API response structures
based on configuration files, supporting parent-child relationships and
nested data extraction.
"""
import json
import sys
import traceback

from manager.constant_manager import ConstantManager


class ExtractAttributes:
    """
    Extracts attributes from raw API response data.

    This class handles:
    - Loading attribute configurations with constant substitution
    - Extracting attributes from nested data structures
    - Handling parent-child relationships in data
    - Supporting list-based attribute extraction
    """

    def __init__(self, file_path):
        """
        Initialize the ExtractAttributes processor.

        Args:
            file_path: Path to the attributes configuration file
        """
        self.file_path = file_path

    def load_attributes_from_json(self, file_path):
        """
        Load attribute configuration from a JSON file.

        Args:
            file_path: Path to the attributes JSON5 configuration file

        Returns:
            dict: Processed attributes configuration with constants substituted
        """
        # Statische Methode zum Laden der Attributskonfiguration aus einer JSON-Datei
        Constant_manager = ConstantManager()

        attributes = Constant_manager.insert_attributes_constants(file_path)

        return attributes

    def extract_attributes(self, processing_data_list):
        """
        Extract attributes from a list of data structures based on configuration.

        This method processes raw API data and extracts specific attributes
        defined in the configuration file, handling nested structures and
        parent-child relationships.

        Args:
            processing_data_list: List of raw data dictionaries from API

        Returns:
            list: List of extracted attribute dictionaries

        Raises:
            KeyError: If required column is missing in data
            Exception: For other processing errors
        """
        try:
            # Extrahiert Attribute aus den verarbeiteten Daten
            attributes_info = self.load_attributes_from_json(self.file_path)

            extracted_data = []  # Liste zur Speicherung der extrahierten Daten

            # Iteriere �ber die Raw Daten
            for processing_data in processing_data_list:

                # Auf ID->Dict Struktur ueberpruefen
                key_amount = len(processing_data.keys())

                # Einbettungen entfernen
                first_child = next(iter(processing_data.values()))

                # Auf eine weitere Einbettung ueberpruefen
                if isinstance(first_child, dict) and key_amount == 1:
                    for data_key, data in processing_data.items():
                        # Auf Parent-Child Hierachie ueberpruefen
                        if 'parent' in attributes_info:
                            parent_attr = attributes_info['parent']
                            self.extract_attr_parent_proc(data, extracted_data, attributes_info, parent_attr)
                        else:
                            self.extract_attr_proc(data, extracted_data, attributes_info)
                else:
                    # Sofern keine weitere Einbettung vorhanden ist
                    if 'parent' in attributes_info:
                        parent_attr = attributes_info['parent']
                        self.extract_attr_parent_proc(processing_data, extracted_data, attributes_info, parent_attr)
                    else:
                        self.extract_attr_proc(processing_data, extracted_data, attributes_info)

            return extracted_data

        except KeyError as e:
            print(f'An Error has appeared at processing the data, the following column is missing {e}')
        except Exception as e:
            print(f"Error: an error has appeared at extracting attributes, please check the config: {self.file_path}")
            print(f"Error: {e}")
            traceback.print_exc()

    def extract_attr_parent_proc(self, data, extracted_data, attributes_info, parent_attr):
        """
        Process data structures with parent-child relationships.

        When the configuration specifies a parent attribute, this method
        finds all child objects and processes each one separately.

        Args:
            data: Raw data dictionary containing parent-child structure
            extracted_data: List to append extracted attributes to
            attributes_info: Configuration dict for attribute extraction
            parent_attr: Path to the child objects in the data structure
        """
        extracted_attributes = {}

        # Parent-Attribute in Datenstruktur finden und Kind-Objekte Anzahl ausfindig machen
        childs, child_count = self.find_parent_attr_amount(data, parent_attr)

        # Parent-Objekt mit Kind-Objekt in iteration ersetzen und normale Extrahierung fortfahren
        for index in range(child_count):

            processed_data = self.replace_parent_with_child(data, parent_attr, childs[index])

            self.extract_attr_proc(processed_data,extracted_data,attributes_info)

    def replace_parent_with_child(self, data, parent_attr, child):
        """
        Replace a parent object with a specific child object in the data structure.

        This method performs a deep search through nested dictionaries to
        locate and replace the parent attribute with a specific child object.

        Args:
            data: The data structure to modify
            parent_attr: Path to the parent attribute (can be nested dict)
            child: The child object to replace the parent with

        Returns:
            dict: Modified data structure with child replacing parent
        """
        isFirst = True
        target_dict = None
        parent_dict = None
        last_key = None

        # Tiefensuche bei nested attrs.
        if isinstance(parent_attr, dict):
            while isinstance(parent_attr, dict):
                if isFirst:
                    for key, value in parent_attr.items():
                        parent_dict = data
                        target_dict = data.get(key, "null")
                        parent_attr = value
                        last_key = key
                    isFirst = False
                else:
                    if target_dict != "null":
                        for key, value in parent_attr.items():
                            parent_dict = target_dict
                            target_dict = target_dict.get(key, "null")
                            parent_attr = value
                            last_key = key

            if not target_dict is None and target_dict != "null" and parent_dict is not None and last_key is not None:
                # Parent-Dict mit Kind ersetzen
                parent_dict[last_key] = child
        else:
            # sofern Parent, Trivial, einfach mit Kind-Dict ersetzen
            data[parent_attr] = child

        return data

    def find_parent_attr_amount(self, data, parent_attr):
        """
        Find the number of child objects under a parent attribute.

        Args:
            data: The data structure to search
            parent_attr: Path to the parent attribute (can be nested dict)

        Returns:
            tuple: (list of child objects, count of children)
        """
        # sofern dict (also neseted Parent-Attribut), rekursiv iterieren bis negiert ist
        child_count = 0
        isFirst = True
        temp_data = None
        childs = []

        if isinstance(parent_attr, dict):
            while isinstance(parent_attr, dict):
                if isFirst:
                    for key, value in parent_attr.items():
                        temp_data = data.get(key, "null")
                        parent_attr = value
                    isFirst = False
                else:
                    if not temp_data == "null":
                        for key, value in parent_attr.items():
                            temp_data = temp_data.get(key, "null")
                            parent_attr = value

            if not temp_data is None and temp_data != "null":
                # Wert aus den Daten einlesen
                child_count = len(temp_data.get(parent_attr, []))
                childs = temp_data.get(parent_attr, [])
        else:
            # sofern wert simple ist, einfach einlesen
            child_count = len(data.get(parent_attr, []))
            childs = data.get(parent_attr, [])

        return childs, child_count

    def extract_attr_proc(self, data, extracted_data, attributes_info):
        """
        Extract attributes from data based on configuration.

        This is the core extraction method that iterates through the
        configuration and extracts corresponding values from the data.

        Args:
            data: Raw data dictionary to extract from
            extracted_data: List to append extracted attributes to
            attributes_info: Configuration dict defining what to extract
        """
        # Extrahiere Attribute aus den Daten gem�� der Konfiguration
        extracted_attributes = {}

        for attr_name, attr_info in attributes_info.items():

            # sofern parent-attr vorhanden also String, dieses skippen
            if isinstance(attr_info, str):
                continue

            # Attribute auf Listen �berpr�fen und ggf. als diese behandeln
            if isinstance(attr_info["name"], list):
                attr_value = []

                # Liste mit Attributen durchgehen
                for item in attr_info["name"]:
                    # config-Attr. einlesen
                    target_attr = item
                    # Attr. in daten finden und aufladen
                    attr_sub_value = self.get_attr_data_rek(data, target_attr)
                    # Attr.-Daten in Liste abspeichern
                    attr_value.append(attr_sub_value)

            else:
                # config-werte einlesen
                target_attr = attr_info["name"]
                # Plain-werte erkennen und durchgeben
                if target_attr == 'None':
                    attr_value = attr_info['plain_input']
                else:
                    attr_value = self.get_attr_data_rek(data, target_attr)


            # F�ge das Attribut zum extrahierten Daten-W�rterbuch hinzu
            extracted_attributes[attr_info["label"]] = attr_value


        # Wenn alle Attribute erfolgreich extrahiert wurden, f�ge das extrahierte Daten-Woerterbuch hinzu
        extracted_data.append(extracted_attributes)

    def get_attr_data_rek(self, data, target_property):
        """
        Recursively retrieve attribute data from nested dictionaries.

        This method performs a deep search through nested dictionaries
        to locate and return the value at the specified path.

        Args:
            data: The data dictionary to search
            target_property: Path to the target property (can be nested dict)

        Returns:
            str: The found value, stripped of whitespace, or empty string if not found
        """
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
                    if temp_data != "null":
                        for key, value in target_property.items():
                            temp_data = temp_data.get(key, "null")
                            target_property = value

            if not temp_data is None and temp_data != "null":
                # Wert aus den Daten einlesen
                return str(temp_data.get(target_property, "")).strip()

        else:
            # sofern wert simple ist, einfach einlesen
            return str(data.get(target_property, "")).strip()