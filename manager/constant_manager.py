"""
Constant Manager module for handling configuration constants.

This module loads and manages constants from configuration files,
substituting tenant-specific values and providing them to other
modules that need to access configuration values.
"""
import json
import os.path
import sys

import json5

from utils.config import verify_path_exists
from utils.paths import CONFIG_PATH, CONST_PATH

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    exec_dir = os.path.dirname(sys.executable)
else:
    exec_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ConstantManager:
    """
    Manages configuration constants with tenant-specific substitution.

    This class loads constants from JSON5 configuration files and
    substitutes tenant-specific values from the main config file.
    """

    def __init__(self):
        """Initialize the Constant Manager and load all constants."""
        self.constants = self.setup_constant_vars()

    def setup_constant_vars(self):
        """
        Load and setup constants by substituting tenant-specific values.

        Reads both the main config file and constants file, then substitutes
        tenant-specific values (like BP_Mandant, store IDs, etc.) into the
        constants configuration.

        Returns:
            dict: Constants dictionary with tenant values substituted

        Exits:
            If mandant attribute is missing from config
        """
        with open(CONFIG_PATH, 'r') as config_file:
            config = json5.load(config_file)

        with open(CONST_PATH, 'r') as constant_manager_file:
            constants = json5.load(constant_manager_file)

        # Ueber Config-Mandant-Attr. iterieren und in Constant-config einfuegen
        if not 'mandant' in config:
            print('Mandant-Attribute is missing in config.json5')

        mand_config = config['mandant']

        # Mandant-Config iterieren
        for mand_conf_key, mand_conf_value in mand_config.items():
            # Konstanten iterieren
            for const_key, const_value in constants.items():
                # Konstant-Attribute iterieren um Mandant-Infos zu uebertragen
                for const_attr_key, const_attr_value in const_value.items():
                    # Konstant-Information einsetzen sofern Key gesetzt wurde
                    # wenn Liste
                    if isinstance(const_attr_value, list):
                        for index, item in enumerate(const_attr_value):
                            if mand_conf_key in item:
                                const_value[const_attr_key][index] = (str(const_value[const_attr_key][index])
                                                                      .replace(mand_conf_key, mand_conf_value))
                    # wenn Dict
                    elif isinstance(const_attr_value, dict):
                        for const_attr_dict_key, const_attr_dict_value in const_attr_value.items():
                            # Sofern Konst_Config_Attr eine Liste, dann Tiefensuche machen
                            if isinstance(const_attr_dict_value, list):
                                # �ber Listen-Items iterieren
                                for index, item in enumerate(const_attr_dict_value):
                                    # Sofern Listen-Item Mandant-key enthaelt, diesen ersetzen
                                    if mand_conf_key in item:
                                        const_value[const_attr_key][const_attr_dict_key][index] = (
                                            str(const_value[const_attr_key][const_attr_dict_key][index])
                                            .replace(mand_conf_key, mand_conf_value))

                            # sofern keine Liste, sondern String, trivial ersetzen
                            elif mand_conf_key in const_attr_dict_value:
                                const_value[const_attr_key][const_attr_dict_key] = (
                                    str(const_value[const_attr_key][const_attr_dict_key])
                                    .replace(mand_conf_key, mand_conf_value))
                    else:
                        if mand_conf_key in const_value[const_attr_key]:
                            const_value[const_attr_key] = (str(const_value[const_attr_key])
                                                       .replace(mand_conf_key, mand_conf_value))

        return constants

    def insert_attributes_constants(self, file_path):
        """
        Substitute constants into an attributes configuration file.

        This method loads an attributes configuration file and substitutes
        any constant placeholders (like "const0", "const1", etc.) with actual
        values from the constants configuration.

        Args:
            file_path: Path to the attributes JSON5 configuration file

        Returns:
            dict: Attributes configuration with constants substituted
        """
        with open(file_path, 'r') as file:
            attributes = json5.load(file)

        # Dynamisch Path extrahieren um Konstanten auszuw�hlen
        _,_,target_attribute = file_path.rpartition('\\')
        target_attribute = target_attribute.split('.')[0]

        # Konstanten einlesen und anwenden
        for const_key, const_value in self.constants.items():

            # Dyn. Konstanten f�r Config ausw�hlen
            if const_key == target_attribute:

                # �ber diese Konstanten-Config iterieren
                for const_attr_key, const_attr_value in const_value.items():

                    # mit Attributes_config abgleichen und attribute manipulieren
                    for config_attr_key, config_attr_value in attributes.items():

                        if const_attr_key == config_attr_key:
                            # Sofern Liste von Constants:
                            if isinstance(const_attr_value, list):

                                for item_index in range(len(const_attr_value)):
                                    item_key = f"const{item_index}"
                                    config_attr_value['concat'] = (config_attr_value['concat'].
                                                                   replace(item_key, str(const_attr_value[item_index])))
                            else:

                                # Single-Konstanten ersetzen
                                # Spaltenname durch Konstante ersetzen - sofern vermerkt:
                                if "column_name:" in const_value.get(const_attr_key):
                                    constant_val = (str(const_value.get(const_attr_key))
                                                    .replace("column_name:",""))
                                    config_attr_value['label'] = constant_val
                                else:
                                    # Trivial: Konstante in Zellenfeld einsetzen
                                    config_attr_value['concat'] = (config_attr_value['concat']
                                                                   .replace('const0', const_attr_value))

        return attributes

    def insert_extended_data_constants(self, file_path):
        """
        Substitute constants into an extended data configuration file.

        Similar to insert_attributes_constants, this method loads an extended
        data configuration file and substitutes constant placeholders with
        actual values from the constants configuration.

        Args:
            file_path: Path to the extended data JSON5 configuration file

        Returns:
            dict: Extended data configuration with constants substituted
        """

        with open(file_path, 'r') as file:
            ext_conf_data = json5.load(file)

        # Dynamisch Path extrahieren um Konstanten auszuw�hlen
        _, _, target_attribute = file_path.rpartition('\\')
        target_attribute = target_attribute.split('.')[0]

        # Konstanten einlesen und anwenden
        for const_key, const_value in self.constants.items():
            # extended-vehicle-config einlesen
            if const_key == target_attribute:
                # constant-attribute iterieren
                for const_attr_key, const_attr_value in const_value.items():

                    # Dicts in config-attributen einlesen um Tiefensuche in extended_vehicles machen zu k�nnen
                    for const_attr_dict_key, const_attr_dict_value in const_attr_value.items():

                        # mit extended_config abgleichen und config manipulieren
                        for ext_conf_key, ext_conf_value in ext_conf_data.items():

                            # Top-Level Key in extended_config finden
                            if ext_conf_key == const_attr_key:

                                # Key-Objekt iterieren und manipulieren
                                for conf_attr_key, conf_attr_value in ext_conf_value.items():

                                    if conf_attr_key == const_attr_dict_key:
                                        # sofern config-attr. eine liste ist: diese in der tiefe iterieren
                                        if isinstance(conf_attr_value, list):
                                            # sofern mehrere konstanten im Listen-attr vorhanden,
                                            # dann als in liste bearbeiten
                                            if isinstance(const_attr_dict_value, list):
                                                for item in const_attr_dict_value:
                                                    # Struktur in Const-Config entspricht index:Konstante
                                                    idx_str, new_val = item.split(":")
                                                    ext_conf_value[conf_attr_key][int(idx_str)] = new_val
                                            else:

                                                # Struktur in Konst-Config entspricht index in der Liste:Neuer wert
                                                idx_str, new_val = const_attr_dict_value.split(":")
                                                ext_conf_value[conf_attr_key][int(idx_str)] = new_val
                                        else:

                                            # ansonsten einfach �bertragen
                                            ext_conf_value[conf_attr_key] = const_attr_dict_value


        return ext_conf_data
