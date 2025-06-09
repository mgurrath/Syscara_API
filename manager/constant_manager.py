import json
import os.path
import sys

from utils.config_checker import is_config_file_present

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    exec_dir = os.path.dirname(sys.executable)
else:
    exec_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class ConstantManager:
    def __init__(self):
            self.constants = self.setup_constant_vars()

    def setup_constant_vars(self):
        # Auf Existenz ueberpruefen
        is_config_file_present(os.path.join(exec_dir, 'config', 'config.json'))

        # Config-Vars einlesen
        config_file_path = os.path.join(exec_dir, 'config', 'config.json')

        with open(config_file_path, 'r') as config_file:
            config = json.load(config_file)

        # Constant-Config einlesen zum bearbeiten
        constants_config_file_path = os.path.join(exec_dir, 'config', 'constants_config.json')

        with open(constants_config_file_path, 'r') as constant_manager_file:
            constants = json.load(constant_manager_file)

        # Ueber Config-Mandant-Attr. iterieren und in Constant-config einfuegen
        if not 'mandant' in config:
            print('Mandant-Attribute is missing in config.json')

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
                                # Über Listen-Items iterieren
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


    def insert_attributes_constants(self,file_path):

        with open(file_path, 'r') as file:
            attributes = json.load(file)

        #Dynamisch Path extrahieren um Konstanten auszuwählen
        _,_,target_attribute = file_path.rpartition('\\')
        target_attribute = target_attribute.split('.')[0]

        isFound = False

        #Konstanten einlesen und anwenden
        for const_key, const_value in self.constants.items():

            # Dyn. Konstanten für Config auswählen
            if const_key == target_attribute:

                # Über diese Konstanten-Config iterieren
                for const_attr_key, const_attr_value in const_value.items():

                    # mit Attributes_config abgleichen und attribute manipulieren
                    for config_attr_key, config_attr_value in attributes.items():

                        if const_attr_key == config_attr_key:
                            isFound = True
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


        if not isFound:
            print(f"No constants were found for this config file, "
                  f"maybe {file_path} is wrong or no constants exist for this config file")

        return attributes

    def insert_extended_data_constants(self, file_path):

        with open(file_path, 'r') as file:
            ext_conf_data = json.load(file)

        # Dynamisch Path extrahieren um Konstanten auszuwählen
        _, _, target_attribute = file_path.rpartition('\\')
        target_attribute = target_attribute.split('.')[0]

        isFound = False

        # Konstanten einlesen und anwenden
        for const_key, const_value in self.constants.items():
            # extended-vehicle-config einlesen
            if const_key == target_attribute:
                isFound = True

                # constant-attribute iterieren
                for const_attr_key, const_attr_value in const_value.items():

                    # Dicts in config-attributen einlesen um Tiefensuche in extended_vehicles machen zu können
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

                                            # ansonsten einfach übertragen
                                            ext_conf_value[conf_attr_key] = const_attr_dict_value

        if not isFound:
            print(f"No constants were found for this config file, "
                  f"maybe {file_path} is wrong or no constants exist for this config file")

        return ext_conf_data
