import json
import os.path
import sys
from os.path import isfile

from manager.constant_manager import ConstantManager
from utils.convert_2_file import conv_data_to_csv


class ExtendData:
    def __init__(self, data, file_path):
        self.data = data
        self.file_path = file_path
        self.buero_plus_data_list = []
        self.attributes = self.load_attributes_from_json(self.file_path)
        self.processed_data = self.extend_data()

    @staticmethod
    def load_attributes_from_json(file_path):

        Constant_manager = ConstantManager()

        attributes =  Constant_manager.insert_extended_data_constants(file_path)

        return attributes


    def extend_data(self):
        try:
            processed_data = []

            for entry_index, entry in enumerate(self.data):
                processed_entry = entry.copy()  # Kopiere das vorhandene Element
                delete_row = False              # Bool zum Löschen von Reihen

                for key, value in self.attributes.items():
                    # Replacement für alle Spalten
                    if value['label'] == "all":
                        for entry_key, entry_value in processed_entry.items():
                            if 'replace_from' in value and 'replace_to' in value:
                                if value['replace_from'] in str(processed_entry[entry_key]):
                                    processed_entry[entry_key] = str(processed_entry[entry_key]).replace(value['replace_from'],
                                                                                                    value['replace_to'])

                    else:
                        # Alle anderen Operationen (Single)
                        if 'add_column' in value:
                            # Bei genauer Postition (Spalte) hinzufügen?
                            if 'column_index' in value:
                                processed_entry_list = list(processed_entry.items())
                                processed_entry_list.insert(value['column_index'], (value['label'], value['value']))
                                processed_entry = dict(processed_entry_list)
                            else:
                                processed_entry[value['label']] = value['value']

                        elif 'replace_from' in value and 'replace_to' in value:
                            if value['label'] in processed_entry:
                                if value['replace_from'] in str(processed_entry[value['label']]):
                                    processed_entry[value['label']] = str(processed_entry[value['label']]).replace(value['replace_from'],
                                                                                        value['replace_to'])

                        elif 'copy_from' in value:
                            source_key = value['copy_from']
                            if source_key in processed_entry:
                                processed_entry[value['label']] = processed_entry[
                                    source_key]  # Hier den Wert des zweiten copy_from verwenden
                                if 'replace_from' in value and 'replace_to' in value:
                                    processed_entry[value['label']] = processed_entry[value['label']].replace(value['replace_from'],
                                                                                        value['replace_to'])
                        elif 'rename_to' in value:
                            new_key = value['rename_to']
                            if value['label'] in processed_entry:
                                processed_entry[new_key] = processed_entry.pop(value['label'])
                        elif 'delete' in value:
                            del processed_entry[value['label']]
                        elif 'setValue' in value:
                            row_list = value["rows"]
                            # Werte in Spalte und Column
                            for row in row_list:
                                if not row == 'all':
                                    if row == entry_index:
                                        processed_entry[value['label']] = value['setValue']
                                else:
                                    processed_entry[value['label']] = value['setValue']
                        elif 'cutRight' in value:
                                # Werte nach rechts abschneiden , nach Position oder Char.
                                if "position" in value:
                                    processed_entry[value['label']] = processed_entry[value['label']][:value['position']]
                                if 'character' in value:
                                    char_index = processed_entry[value['label']].find(value['character'])
                                    if not char_index == -1:
                                        processed_entry[value['label']] = processed_entry[value['label']][:char_index]
                                if 'position' in value and 'column' in value:
                                    processed_entry[value['column']] = processed_entry[value['label']][:value['position']]
                                if 'character' in value and 'column' in value:
                                    char_index = processed_entry[value['label']].find(value['character'])
                                    if not char_index == -1:
                                        processed_entry[value['column']] = processed_entry[value['label']][:char_index]
                        elif 'dbLookup' in value:
                            if not self.buero_plus_data_list[value['buero_table_colum']]:
                               try:
                                   self.load_buero_plus_table_data(value)
                               except ValueError as e:
                                   print(f"Error at loading buero_plus_data: {e} ")

                        elif 'compare_from' in value:
                            # Spaltenabgleich
                            compared_column = processed_entry.get(value['compare_from'], None)

                            if not 'numberGreaterThan' in value and not 'numberSmallerThan' in value:
                                # Strings oder Equal-Ableichungen
                                # Werte abgleichen (nur vorkommen oder exakt?)
                                if value['accurate']:
                                    # Teilwert hinzufügen oder ganze Zelle ersetzen:
                                    if 'addValue' in value:
                                        if str(compared_column) == str(value['expect']):
                                            # Wert ändern sofern nicht alter wert beibehalten wird
                                            if value['found'] != 'None':
                                                processed_entry[value['label']] = processed_entry[value['label']] + " "+ value['found']
                                            # Reihe löschen sofern "DELETE" als Wert übergeben wurde
                                            if value['found'] == 'DELETE':
                                                delete_row = True
                                        else:
                                            if value['notFound'] != 'None':
                                                processed_entry[value['label']] = processed_entry[value['label']] + " "+ value['notFound']
                                            if value['notFound'] == 'DELETE':
                                                delete_row = True
                                    else:
                                        if str(compared_column) == str(value['expect']):
                                            # Wert ändern sofern nicht alter wert beibehalten wird
                                            if value['found'] != 'None':
                                                processed_entry[value['label']] = value['found']
                                            # Reihe löschen sofern "DELETE" als Wert übergeben wurde
                                            if value['found'] == 'DELETE':
                                                delete_row = True
                                        else:
                                            if value['notFound'] != 'None':
                                                processed_entry[value['label']] = value['notFound']
                                            if value['notFound'] == 'DELETE':
                                                delete_row = True
                                else:
                                    # Teilwert hinzufügen oder ganze Zelle ersetzen:
                                    if 'addValue' in value:
                                        if str(value['expect']) in compared_column:
                                            if value['found'] != 'None':
                                                processed_entry[value['label']] = processed_entry[value['label']] + " " + value['found']
                                            if value['found'] == 'DELETE':
                                                delete_row = True
                                        else:
                                            if value['notFound'] != 'None':
                                                processed_entry[value['label']] = processed_entry[value['label']] + " " + value['notFound']
                                            if value['notFound'] == 'DELETE':
                                                delete_row = True
                                    else:
                                        if str(value['expect']) in compared_column:
                                            if value['found'] != 'None':
                                                processed_entry[value['label']] = value['found']
                                            if value['found'] == 'DELETE':
                                                delete_row = True
                                        else:
                                            if value['notFound'] != 'None':
                                                processed_entry[value['label']] = value['notFound']
                                            if value['notFound'] == 'DELETE':
                                                delete_row = True
                            else:
                                # Zahlen abfragen
                                if 'numberGreaterThan' in value and 'numberSmallerThan' in value:
                                    if value['numberSmallerThan'] < int(compared_column) < value[
                                        'numberGreaterThan']:
                                        if value['found'] != 'None':
                                            processed_entry[value['label']] = value['found']
                                        if value['found'] == 'DELETE':
                                            delete_row = True
                                    else:
                                        if value['notFound'] != 'None':
                                            processed_entry[value['label']] = value['notFound']
                                        if value['notFound'] == 'DELETE':
                                            delete_row = True
                                elif 'numberGreaterThan' in value:
                                    if value['numberGreaterThan'] < int(compared_column):
                                        if value['found'] != 'None':
                                            processed_entry[value['label']] = value['found']
                                        if value['found'] == 'DELETE':
                                            delete_row = True
                                    else:
                                        if value['notFound'] != 'None':
                                            processed_entry[value['label']] = value['notFound']
                                        if value['notFound'] == 'DELETE':
                                            delete_row = True
                                elif 'numberSmallerThan' in value:
                                    if value['numberSmallerThan'] > int(compared_column):
                                        if value['found'] != 'None':
                                            processed_entry[value['label']] = value['found']
                                        if value['found'] == 'DELETE':
                                            delete_row = True
                                    else:
                                        if value['notFound'] != 'None':
                                            processed_entry[value['label']] = value['notFound']
                                        if value['notFound'] == 'DELETE':
                                            delete_row = True
                
                if not delete_row:
                    processed_data.append(processed_entry)
            
            return processed_data
        
        except Exception as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: {e}")


    def load_buero_plus_table_data(self, value):
        # Überprüfen ob Suchwert-Spalte vorhanden, wenn nicht Fehler melden
        for entry in self.data:
            if entry.get(value['label'], None) is None:
                raise ValueError(f"SearchValue-Column {value['label']} doesnt exist")
            else:
                break

        copy_data = self.data
        conv_data_to_csv(copy_data, 'files', 'get_orders_data')

        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base_dir = sys._MEIPASS
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        if not os.path.isfile(os.path.join(base_dir, 'files', 'get_orders_data.csv')):
            raise FileNotFoundError(f"Error: {os.path.join(base_dir, 'files', 'get_orders_data.csv')} couldnt be found or doesnt exist")




    def __str__(self):
        return str(self.processed_data)
