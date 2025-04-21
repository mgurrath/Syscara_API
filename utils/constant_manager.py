import json
import os.path
import sys


class ConstantManager:
    def __init__(self):
        pass

    def insert_attributes_constants(self, file_path):
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base_dir = os.path.join(sys._MEIPASS)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        with open(file_path, 'r') as file:
            attributes = json.load(file)

        # Konstanten einlesen
        constants_config_file_path = os.path.join(base_dir, '..', 'config', 'constants_config.json')

        with open(constants_config_file_path, 'r') as file:
            constants = json.load(file)

        #Konstanten einlesen und anwenden
        for const_key, const_value in constants.items():
            # Attributes-config einlesen
            if const_key == 'vehicles':
                for const_attr_key, const_attr_value in const_value.items():
                    # mit Attributes_config abgleichen und attribute manipulieren
                    for config_attr_key, config_attr_value in attributes.items():
                        if const_attr_key == config_attr_key:
                            # Sofern Liste von Constants:
                            if isinstance(const_attr_value, list):
                                for item_index in range(len(const_attr_value)):
                                    item_key = f"const{item_index}"
                                    config_attr_value['concat'] = config_attr_value['concat'].replace(item_key, str(const_attr_value[item_index]))
                            else:
                                config_attr_value['concat'] = config_attr_value['concat'].replace('const0', const_attr_value)

        return attributes

    def insert_extended_vehicle_constants(self):
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base_dir = os.path.join(sys._MEIPASS)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        # vehicle-attributes einlesen
        vehicle_extended_data_file_path = os.path.join(base_dir, '..', 'config', 'extend_vehicle_data.json')

        with open(vehicle_extended_data_file_path, 'r') as file:
            vehicle_extended_data = json.load(file)

        # Konstanten einlesen
        constants_config_file_path = os.path.join(base_dir, '..', 'config', 'constants_config.json')

        with open(constants_config_file_path, 'r') as file:
            constants_config = json.load(file)

         # Konstanten einlesen und anwenden
        for key, value in constants_config.items():
            # extended-vehicle-config einlesen
            if key == 'extended_vehicles':
                # constant-attribute iterieren
                for const_attr_key, const_attr_value in value.items():
                    # Dicts in config-attributen einlesen um Tiefensuche in extended_vehicles machen zu können
                    for const_attr_dict_key, const_attr_dict_value in const_attr_value.items():
                        # mit extended_vehicle_config abgleichen und config manipulieren
                        for data_key, data_value in vehicle_extended_data.items():
                            # Top-Level Key in extended_config finden
                            if data_key == const_attr_key:
                                # Key-Objekt iterieren und manipulieren
                                for data_attr_key, data_attr_value in data_value.items():
                                    if data_attr_key == const_attr_dict_key:
                                        data_value[data_attr_key] = const_attr_dict_value

        return vehicle_extended_data
