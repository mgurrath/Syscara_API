import csv
import json
import os.path
import sys
import subprocess
import time
import traceback
from os.path import isfile
from datetime import datetime
import operator as op

import pandas as pd

from manager.constant_manager import ConstantManager
from utils.convert_2_file import conv_data_to_csv

# Runtime in Editor oder EXE
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys._MEIPASS
    exec_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    exec_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

constants_config_file_path = os.path.join(exec_dir,'config','constants_config.json')

with open(constants_config_file_path, 'r') as constant_file:
    config_data = json.load(constant_file)
    global_config = config_data.get("global")


class ExtendData:
    def __init__(self, data, file_path):
        self.data = data
        self.file_path = file_path
        self.buero_plus_data = {}
        self.partial_processed_data = {}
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

                # Iterieren der Manipulationen pro Reihe
                for key, value in self.attributes.items():
                    isFound = False  # Bool zum Überprüfen dass Operation in Config nicht vergessen wurde
                    # Replacements für alle Spalten
                    if value['label'] == "all":
                        isFound = True
                        for entry_key, entry_value in processed_entry.items():
                            if 'replace_from' in value and 'replace_to' in value:
                                if value['replace_from'] in str(processed_entry[entry_key]):
                                    processed_entry[entry_key] = str(processed_entry[entry_key]).replace(value['replace_from'],
                                                                                                    value['replace_to'])
                    else:
                        # Alle anderen Operationen (Single-Spalte)
                        if 'add_column' in value:
                            isFound = True
                            # Bei genauer Postition (Spalte) hinzufügen?
                            if 'column_index' in value:
                                processed_entry_list = list(processed_entry.items())
                                processed_entry_list.insert((value['column_index'] - 1), (value['label'], value['value']))
                                processed_entry = dict(processed_entry_list)
                            else:
                                processed_entry[value['label']] = value['value']

                        elif 'replace_from' in value and 'replace_to' in value:
                            isFound = True
                            if value['label'] in processed_entry:
                                if value['replace_from'] in str(processed_entry[value['label']]):
                                    processed_entry[value['label']] = str(processed_entry[value['label']]).replace(value['replace_from'],
                                                                                        value['replace_to'])

                        elif 'rename_to' in value:
                            # Spaltenname ändern
                            isFound = True
                            new_key = value['rename_to']
                            if value['label'] in processed_entry:
                                processed_entry[new_key] = processed_entry.pop(value['label'])
                            print(processed_entry)
                        elif 'delete' in value:
                            # Spalte löschen
                            isFound = True
                            del processed_entry[value['label']]
                        elif 'setValue' in value:
                            isFound = True
                            row_list = value["rows"]
                            # Werte in Reihe von Spalte eintragen sofern in Config berücksichtigt
                            if value["rows"] == 'all':
                                processed_entry[value['label']] = value['setValue']
                            else:
                                # nur bestimmete Rows
                                for row in row_list:
                                    if row == entry_index:
                                        processed_entry[value['label']] = value['setValue']
                                        break

                        elif 'cutRight' in value:
                            isFound = True
                            if value['label'] in processed_entry:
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
                            isFound = True
                            # Naschauen ob DB-Lookup für diese Spalte bereits getan wurde, wenn nein ausführen
                            if not self.buero_plus_data.get(value['label']):
                                try:
                                    # Daten abgleichen und Ergebnisse als tupel mit id in buero_plus_data-Liste abspeichern
                                    self.load_buero_plus_table_data(value)
                                except ValueError as e:
                                    print(f"Error at loading buero_plus_data: {e} ")
                                    traceback.print_exc()
                                    sys.exit()

                            # Daten aus büro+ anhand von identifier in Entry überladen
                            for data_entry in self.buero_plus_data.get(value['label']):
                                if data_entry[value['identifier']] == processed_entry[value['identifier']]:
                                    processed_entry[value['label']] = data_entry[value['label']]
                                    break

                        elif 'file' in value:
                            isFound = True
                            if value['isFirst']:
                                # Neue Liste für Partielle Daten initialisieren sofern nicht vorhanden
                                # Filename-Attr. wird als Key gesetzt
                                self.partial_processed_data[value['filename']] = []
                                value['isFirst'] = False
                                print(f"Entry: {processed_entry}")
                            # Partielle Daten einlesen sofern Delete-bool false
                            if not delete_row:
                                self.partial_processed_data[value['filename']].append(processed_entry.copy())
                        elif 'calc' in value:
                            isFound = True
                            # Mapping der Operator von String auf act. Function
                            ops = {
                                "+": op.add,
                                "-": op.sub,
                                "*": op.mul,
                                "/": op.truediv
                            }

                            # Operation durchfuehren, mit konstante oder Spalte
                            if 'constant' in value:
                                if value['constant'] == 'left':
                                    processed_entry[value['label']] = str(ops[value['operator']](float(value["col1"].replace(",", ".")),
                                                                                             float(processed_entry[value["col2"]].replace(",",".")))).replace(".", ",")
                                elif value['constant'] == 'right':
                                    processed_entry[value['label']] = str(ops[value['operator']](float(processed_entry[value["col1"]].replace(",",".")),
                                                                                                 float(value["col2"].replace(",", ".")))).replace(".",",")
                                elif value['constant'] == 'both':
                                    processed_entry[value['label']] = str(ops[value['operator']](float(value["col1"].replace(",",".")),
                                            float(value["col2"].replace(",",".")))).replace(".",",")
                            else:
                                processed_entry[value['label']] = str(ops[value['operator']](float(processed_entry[value["col1"]].replace(",",".")),
                                                                                         float(processed_entry[
                                                                                             value["col2"]].replace(",",".")))).replace(".",",")
                        elif 'copy' in value:
                            # Werte aus einer Spalte in andere kopieren , evtl. mit vergleichswert verknuepft
                            isFound = True
                            # Genaue Abfrage?
                            if 'accurate' in value:
                                # Vergleichsspalte und Vergleichswert angeknuepft?
                                if 'comp_col' and 'comp_val' in value:
                                    # Auf Negierung abfragen
                                    if 'negative' in value:
                                        if processed_entry[value['comp_col']] != value['comp_val']:
                                            processed_entry[value['label']] = processed_entry[value['input_col']]
                                    # Ansonsten triv. Abfrage
                                    elif processed_entry[value['comp_col']] == value['comp_val']:
                                        processed_entry[value['label']] = processed_entry[value['input_col']]
                                else:
                                    # wenn kein Vergleichswert angegeben ist, immer kopieren
                                    processed_entry[value['label']] = processed_entry[value['input_col']]
                            else:
                                if 'comp_col' and 'comp_val' in value:
                                    # Auf negierung abfragen
                                    if 'negative' in value:
                                        if processed_entry[value['comp_col']] not in value['comp_val']:
                                            processed_entry[value['label']] = processed_entry[value['input_col']]
                                    # ansonsten triv. abfrage
                                    elif processed_entry[value['comp_col']] in value['comp_val']:
                                        processed_entry[value['label']] = processed_entry[value['input_col']]
                                else:
                                    # wenn kein Vergleichswert angegeben ist, immer kopieren
                                    processed_entry[value['label']] = processed_entry[value['input_col']]

                        elif 'concat' in value:
                            isFound = True
                            # Alten wert aus Ziel-Spalte löschen
                            processed_entry[value['label']] = ''

                            # Über mitgegeben Spalten iterieren und als concat in Ziel Spalte abspeichern
                            for column in value['columns']:
                                # sofern trennzeichen mitgegeben dieses mit einfügen
                                if 'delimiter' in value:
                                    if processed_entry[value['label']] == '':
                                        processed_entry[value['label']] = processed_entry[column]
                                    else:
                                        processed_entry[value['label']] = (processed_entry[value['label']] +
                                                                           value['delimiter'] + processed_entry[column])
                                else:
                                    # ansonsten direkt miteinander verketten
                                    if processed_entry[value['label']] == '':
                                        processed_entry[value['label']] = processed_entry[column]
                                    else:
                                        processed_entry[value['label']] = (processed_entry[value['label']]
                                                                           + processed_entry[column])
                        elif 'addString' in value:
                            # Substring in Spaltenwert an optionaler Position einfügen
                            isFound = True
                            # Auf Bedingung abfragen
                            if 'condition' in value:
                                # Equal-Condition
                                if value['condition'] == 'equal':
                                    if value['comp_val'] == processed_entry[value['comp_col']]:
                                        if 'position' in value:
                                            processed_entry[value['label']] = (
                                                        processed_entry[value['label']][:int(value['position']) - 1]
                                                        + value['value'] +
                                                        processed_entry[value['label']][int(value['position']) - 1:])
                                        else:
                                            processed_entry[value['label']] = processed_entry[value['label']] + value[
                                                'value']
                                else:
                                    # Ansonsten wird Condition als NotEqual angenommen
                                    if value['comp_val'] != processed_entry[value['comp_col']]:
                                        if 'position' in value:
                                            processed_entry[value['label']] = (
                                                        processed_entry[value['label']][:int(value['position'])]
                                                        + value['value'] +
                                                        processed_entry[value['label']][int(value['position']):])
                                        else:
                                            processed_entry[value['label']] = processed_entry[value['label']] + value[
                                                'value']
                            else:
                                # sofern keine Condition, wird immer durchgesetzt
                                if 'position' in value:
                                    processed_entry[value['label']] = (processed_entry[value['label']][:int(value['position'])]
                                                                       + value['value'] +
                                                                       processed_entry[value['label']][int(value['position']):])
                                else:
                                    processed_entry[value['label']] = processed_entry[value['label']] + value['value']

                        elif 'compare_from' in value:
                            isFound = True
                            # Spaltenabgleich
                            compared_column = processed_entry.get(value['compare_from'], None)

                            if not 'numberGreaterThan' in value and not 'numberSmallerThan' in value:
                                # Strings oder Equal-Ableichungen
                                # Werte abgleichen (nur vorkommen oder exakt?)
                                if 'accurate' in value:
                                    # Teilwert hinzufügen oder ganze Zelle ersetzen:
                                    if 'addValue' in value:
                                        if str(compared_column) == str(value['expect']):
                                            processed_entry, delete_row = self.modify_value_with_addValue(
                                                processed_entry,
                                                value['label'],
                                                value['found'], delete_row)
                                        else:
                                            processed_entry, delete_row = self.modify_value_with_addValue(
                                                processed_entry,
                                                value['label'],
                                                value['notFound'], delete_row)
                                    else:
                                        if str(compared_column) == str(value['expect']):
                                            processed_entry, delete_row = self.modify_value(processed_entry,
                                                                                            value['label'],
                                                                                            value['found'], delete_row)
                                        else:
                                            processed_entry, delete_row = self.modify_value(processed_entry,
                                                                                            value['label'],
                                                                                            value['notFound'],
                                                                                            delete_row)
                                else:
                                    # Teilwert hinzufügen oder ganze Zelle ersetzen:
                                    if 'addValue' in value:
                                        if str(value['expect']) in compared_column:
                                            processed_entry, delete_row = self.modify_value_with_addValue(processed_entry,
                                                                                            value['label'],
                                                                                            value['found'], delete_row)
                                        else:
                                            processed_entry, delete_row = self.modify_value_with_addValue(
                                                processed_entry,
                                                value['label'],
                                                value['notFound'], delete_row)
                                    else:
                                        if str(value['expect']) in compared_column:
                                            processed_entry, delete_row = self.modify_value(processed_entry,
                                                                                            value['label'],
                                                                                            value['found'], delete_row)
                                        else:
                                            processed_entry, delete_row = self.modify_value(processed_entry,
                                                                                            value['label'],
                                                                                            value['notFound'],
                                                                                            delete_row)
                            else:
                                # Zahlen abfragen
                                if 'numberGreaterThan' in value and 'numberSmallerThan' in value:
                                    if value['numberSmallerThan'] < int(compared_column) < value[
                                        'numberGreaterThan']:
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['found'], delete_row)
                                    else:
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['notFound'], delete_row)
                                elif 'numberGreaterThan' in value:
                                    if value['numberGreaterThan'] < int(compared_column):
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['found'], delete_row)
                                    else:
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['notFound'], delete_row)
                                elif 'numberSmallerThan' in value:
                                    if value['numberSmallerThan'] > int(compared_column):
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['found'], delete_row)
                                    else:
                                        processed_entry, delete_row = self.modify_value(processed_entry, value['label'],
                                                                                        value['notFound'], delete_row)

                # Reihe hinzufügen sofern Delete-bool false
                if not delete_row:
                    processed_data.append(processed_entry)

                if not isFound:
                    raise KeyError("Main-Operator")


            # Partielle Datensätze iterieren und als File abspeichern Key -> Filename
            for part_data_key, part_data_value in self.partial_processed_data.items():
                conv_data_to_csv(part_data_value, '_work', part_data_key)

            return processed_data

        except KeyError as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: the following key: {e} is missing in config: {key}")
            traceback.print_exc()
        except ValueError as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: the following Column: {e} is missing in the data, please check the config to ensure that the column is present")
            traceback.print_exc()
        except Exception as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: {e}")
            traceback.print_exc()

    def load_buero_plus_table_data(self, value):
        # Ergebnis-Spalte generieren sofern nicht vorhanden - mittels Kopie
        modified_data = []
        isPresent = False
        for entry in self.data:
            entry_copy = entry.copy()
            if entry.get(value['label'], None) is None:
                entry_copy[value['label']] = ""
                modified_data.append(entry_copy)
            else:
                isPresent = True
                break

        if not isPresent:
            self.data = modified_data

        # CSV erstellen um ERP-Admin DBLookup in bat durchzuführen
        conv_data_to_csv(self.data, '_work', value['filename'])

        # Auf Existenz überprüfen
        if not os.path.isfile(os.path.join(base_dir, '_work', value['filename'] + '.csv')):
            raise FileNotFoundError(f"Error: {os.path.join(base_dir, '_work', value['filename'] + '.csv')}"
                                    f" couldnt be found or doesnt exist")

        # Index für Spalten bekommen für dblookup operation
        result_column_index = list(self.data[0]).index(value['label']) + 1
        input_column_index = list(self.data[0]).index(value['input_column']) + 1

        # Bat - DBLookup durchführen
        process = subprocess.Popen(
            [os.path.join(base_dir, 'erpadmin', 'dbLookup.bat'), base_dir, global_config['mandant'],
             str(result_column_index), value['table_name'], value['search_index'], str(input_column_index),
             value['buero_table_column'], value['filename'], value['directory']],
            shell=True, stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

        # Von Buero+ manipulierte Liste einlesen
        df = pd.read_csv(os.path.join(base_dir,'_work', value['filename'] + '.csv'), sep=";", encoding="latin1")
        csv_data = df.to_dict(orient="records")

        data_list = []

        # Tupel erstellen und in temp. Speicher laden (fuer uebergabe in aktuellen Datensatz)
        for entry in csv_data:
            tmp_dict = {}
            tmp_dict.update({value['label']: entry[value['label']]})
            tmp_dict.update({value['identifier']: entry[value['identifier']]})
            data_list.append(tmp_dict)

        self.buero_plus_data[value['label']] = data_list


    def modify_value(self, processed_entry, label, value, delete_row):
        # Wert ändern sofern nicht alter wert beibehalten wird
        if value != 'None' and value != 'DELETE':
            processed_entry[label] = value

        # Reihe löschen sofern "DELETE" als Wert übergeben wurde
        if value == 'DELETE':
            delete_row = True
        return processed_entry, delete_row


    def modify_value_with_addValue(self, processed_entry, label, value, delete_row):
        # Wert ändern sofern nicht alter wert beibehalten wird
        if value != 'None' and value != 'DELETE':
            processed_entry[label] = processed_entry[label] + " " + value

        # Reihe löschen sofern "DELETE" als Wert übergeben wurde
        if value == 'DELETE':
            delete_row = True
        return processed_entry, delete_row

    def __str__(self):
        return str(self.processed_data)
