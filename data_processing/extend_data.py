"""
Data extension and transformation module.

This module provides extensive data manipulation capabilities including:
- Adding/removing columns
- String operations (replace, concat, cut, copy)
- Date conversion and timestamp filtering
- Database lookups via ERP-Admin
- Duplicate removal
- Conditional data modifications
- Calculations and comparisons
"""
import datetime
import os.path
import subprocess
import sys
import traceback
from datetime import datetime, date, timezone, timedelta
import operator as op
from zoneinfo import ZoneInfo

import pandas as pd

from manager.constant_manager import ConstantManager
from utils.convert_2_file import conv_data_to_csv, conv_data_to_csv_0_header, conv_data_to_csv_log
from utils.paths import BASE_DIR, EXEC_DIR


class ExtendData:
    """
    Transforms and extends data based on configuration rules.

    This class applies a series of data manipulation operations defined in
    configuration files to transform API data before importing to the ERP system.

    Supported operations include:
    - Column operations (add, delete, rename)
    - String manipulation (replace, concat, substring)
    - Date formatting and timestamp filtering
    - Database lookups via ERP-Admin
    - Conditional value assignment
    - Duplicate detection and removal
    - Mathematical calculations

    Attributes:
        processed_data: The data being transformed
        file_path: Path to the extend configuration file
        MANDANT: ERP tenant number
        prev_timestamp: Last sync timestamp for filtering
        SYNC_OFFSET: Time offset in minutes for sync timestamp
        buero_plus_data: Cached data from ERP-Admin lookups
    """

    def __init__(self, data, file_path, mandant, prev_timestamp=None, sync_offset=None):
        """
        Initialize the ExtendData processor.

        Args:
            data: List of data dictionaries to transform
            file_path: Path to the extend configuration JSON5 file
            mandant: ERP tenant number for database operations
            prev_timestamp: Last sync timestamp (for timestamp filtering)
            sync_offset: Optional offset in minutes for sync timestamp
        """
        self.processed_data = data
        self.file_path = file_path
        self.MANDANT = mandant
        self.prev_timestamp = prev_timestamp
        self.SYNC_OFFSET = sync_offset
        self.buero_plus_data = {}
        self.partial_processed_data = {}
        self.attributes = self.load_attributes_from_json(self.file_path)
        self.extend_data()


    @staticmethod
    def load_attributes_from_json(file_path):
        """
        Load and parse the extend data configuration file.

        Args:
            file_path: Path to the extend configuration JSON5 file

        Returns:
            dict: Parsed configuration with constants substituted
        """
        Constant_manager = ConstantManager()

        attributes =  Constant_manager.insert_extended_data_constants(file_path)

        return attributes


    def extend_data(self):
        try:
            # Configs skippen sofern Konstanten TRUE/FALSE gesetzt werden
            skip_configs = 0

            # Iterieren ueber die Config
            for key, value in self.attributes.items():
                # Config skippen sofern variable gesetzt
                if skip_configs > 0:
                    skip_configs = skip_configs - 1
                    continue

                op_is_present = False # Bool zum ueberpruefen ob valide Manipulierung angegeben wurde
                inner_loop_active = False
                seen = [] # Liste zum Speichern von Unikaten -> anderes rausloeschen

                # Iterieren ueber den aktuellen Datensatz reversed
                for entry_index in reversed(range(len(self.processed_data))):
                    inner_loop_active = True
                    del_row = False # Bool zum m�glichen L�schen von Reihen
                    processed_entry = self.processed_data[entry_index] # Reference auf originale Datenreihe zum bearbeiten

                    if value['label'] == 'all':
                        if 'replace_from' in value and 'replace_to' in value:
                            op_is_present = True
                            # In allen Spalten, Zeichen austauschen
                            self.processed_data[entry_index] = self.replace_all_proc(processed_entry, value)
                    else:
                        # Alle anderen Operationen (Single-Spalte)
                        if 'add_column' in value:
                            op_is_present = True
                            self.processed_data[entry_index] = self.addColumn_proc(processed_entry, value)

                        elif 'replace_from' in value and 'replace_to' in value:
                            op_is_present = True
                            # Zeichen in Zellenfeld austauschen
                            self.processed_data[entry_index] = self.replace_proc(processed_entry, value)
                        elif 'rename_to' in value:
                            # Spaltenname �ndern
                            op_is_present = True
                            self.processed_data[entry_index] = self.rename_proc(processed_entry, value)
                        elif 'delete' in value:
                            # Spalte l�schen
                            op_is_present = True
                            self.processed_data[entry_index] = self.del_proc(processed_entry, value)
                        elif 'setValue' in value:
                            op_is_present = True
                            self.processed_data[entry_index] = self.setValue_proc(processed_entry, value, entry_index)
                        elif 'cutRight' in value:
                            op_is_present = True
                            # Werte nach rechts abschneiden , nach Position oder Char.
                            self.processed_data[entry_index] = self.cutRight_proc(processed_entry, value)
                        elif 'cutLeft' in value:
                            op_is_present = True
                            # Werte nach Links abschneiden , nach Position oder Char.
                            self.processed_data[entry_index] = self.cutLeft_proc(processed_entry, value)
                        elif 'dbLookup' in value:
                            op_is_present = True
                            # DB-Lookup Operation mittels ERP-Admin ausfuehren
                            self.processed_data[entry_index] = self.dbLookup_proc(processed_entry, value)

                        elif 'file' in value:
                            op_is_present = True
                            # Zwischendatensatz abspeichern
                            value = self.file_proc(self.processed_data, value)

                        elif 'calc' in value:
                            op_is_present = True
                            # Mapping der Rechen-Operator von String auf act. Function
                            self.processed_data[entry_index] = self.calc_proc(processed_entry, value)
                        elif 'copy' in value:
                            # Werte aus einer Spalte in andere kopieren , evtl. mit vergleichswert verknuepft
                            op_is_present = True
                            self.processed_data[entry_index] = self.copy_proc(processed_entry, value)

                        elif 'concat' in value:
                            op_is_present = True
                            # Alten wert aus Ziel-Spalte l�schen
                            self.processed_data[entry_index] = self.concat_proc(processed_entry, value)
                        elif 'addString' in value:
                            # Substring in Spaltenwert an optionaler Position einfuegen
                            op_is_present = True
                            self.processed_data[entry_index] = self.addString_proc(processed_entry, value)
                        elif 'copyMid' in value:
                            # Substring aus einer Spalte in eine andere kopieren
                            op_is_present = True
                            self.processed_data[entry_index] = self.copyMid_proc(processed_entry, value)
                        elif 'duplicate' in value:
                            # Duplikate rausloeschen
                            op_is_present = True
                            seen, del_row = self.del_dupl_proc(processed_entry, seen, del_row)
                        elif 'duplicate_column' in value:
                            # Duplikate rausloeschen auf Basis von Spalte
                            op_is_present = True
                            seen, del_row = self.del_dupl_column_proc(processed_entry, value, seen, del_row)
                        elif 'skip_config' in value:
                            op_is_present = True
                            skip_configs = self.skip_config_proc(skip_configs, value)
                        elif 'date' in value:
                            op_is_present = True
                            self.processed_data[entry_index] = self.conv_date_proc(processed_entry, value)
                        elif 'convToInt' in value:
                            op_is_present = True
                            self.processed_data[entry_index] = self.convToInt_proc(processed_entry, value)
                        elif 'compare_from' in value:
                            op_is_present = True
                            # Spaltenabgleich
                            self.processed_data[entry_index], del_row = self.compare_from_proc(processed_entry, value, del_row)
                        elif 'timestamp_filter' in value:
                            # Rows rausfiltern sofern Daten-Timestamp vor Sync liegt
                            op_is_present = True
                            # sofern ts vorhanden
                            if self.prev_timestamp:
                                self.processed_data[entry_index], del_row = self.timestamp_filter_proc(processed_entry, value,
                                                                                                       del_row)

                    # Datenreihe l�schen sofern Bool gesetzt
                    if del_row:
                        del self.processed_data[entry_index]

                if not op_is_present and inner_loop_active:
                    raise KeyError("Main-Processor")

        except KeyError as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: the following key: {e} is missing or has an invalid value in config: {key}")
            traceback.print_exc()
        except ValueError as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: the following Column: {e} is missing in the data, please check the config to ensure "
                  f"that the column is present")
            traceback.print_exc()
        except Exception as e:
            print(f"An error has occured at manipulating the data, please check the config: {self.file_path}")
            print(f"Error: {e}")
            traceback.print_exc()


    def timestamp_filter_proc(self, processed_entry, value, del_row):
        """
        Filter rows based on timestamp comparison.

        Removes rows where the data timestamp is older than the sync timestamp
        (adjusted by the optional offset).

        Args:
            processed_entry: The data row to check
            value: Configuration dict containing 'label' for timestamp column
            del_row: Current deletion flag

        Returns:
            tuple: (processed_entry, del_row) - Modified entry and deletion flag
        """
        # Timestamps einlesen, comparable machen
        BERLIN = ZoneInfo("Europe/Berlin")

        def parse_iso_assume_tz(s: str, assume_tz=BERLIN) -> datetime:
            try:
                dt = datetime.fromisoformat(s)
            except ValueError:
                print(f'Warning: An invalid timestamp was submitted, will be replaced with Today.')
                now = datetime.now()
                dt = datetime.fromisoformat(now.strftime('%Y-%m-%d'))

            if dt.tzinfo is None:  # handle old, tz-less strings
                dt = dt.replace(tzinfo=assume_tz)
            return dt

        raw_data_ts = processed_entry[value["label"]]
        raw_sync_ts = self.prev_timestamp

        data_ts = parse_iso_assume_tz(raw_data_ts)  # stays aware (+02), or becomes Berlin-aware
        sync_ts = parse_iso_assume_tz(raw_sync_ts)

        # Sync-Zeit nach hinten schieben, sofern gewollt
        if self.SYNC_OFFSET:
            try:
                SYNC_OFFSET = timedelta(minutes=int(self.SYNC_OFFSET))
            except Exception as e:
                print(f'Error: Input for SYNC_OFFSET is invalid, please insert only valid numbers in the config')
                sys.exit(1)

            sync_ts = sync_ts - SYNC_OFFSET

        if sync_ts > data_ts:
            del_row = True

        return processed_entry, del_row


    def convToInt_proc(self, processed_entry, value):
        # double zu int convertieren
        try:
            processed_entry[value['label']] = int(float(processed_entry[value['label']]))
        except (ValueError, TypeError):
            processed_entry[value['label']] = str(processed_entry[value['label']])

        return processed_entry


    def conv_date_proc(self, processed_entry, value):

        old_date = processed_entry[value['label']]

        if old_date:
            old_date_list = old_date.split('-')

            day = old_date_list[2]
            month = old_date_list[1]
            year = old_date_list[0]

            new_date = date(int(year),int(month),int(day))
            formatted_date = new_date.strftime('%d.%m.%Y')

            processed_entry[value['label']] = formatted_date

        return processed_entry


    def skip_config_proc(self, skip_configs, value):
        # Config-Anzahl zum Skippen einlesen sofern Konstante TRUE/FALSE ist
        if value['expect'] == 'WAHR':
            if value['constant'] == 'WAHR':
                skip_configs = value['skip_config']

        if value['expect'] == 'FALSCH':
            if value['constant'] == 'FALSCH':
                skip_configs = value['skip_config']

        return skip_configs


    def del_dupl_proc(self,processed_entry, filtered_data, del_row):
        # Dict in Set umformen, um auf Existenz zu ueberpruefen
        key = tuple(sorted(processed_entry.items()))

        if key not in filtered_data:
            filtered_data.append(key)
        else:
            del_row = True

        return filtered_data, del_row


    def del_dupl_column_proc(self, processed_entry, value, filtered_data, del_row):
        # Spalte einlesen
        key = processed_entry[value['label']]

        if key not in filtered_data:
            filtered_data.append(key)
        else:
            del_row = True

        return filtered_data, del_row


    def replace_all_proc(self, processed_entry, value):
        processed_entry_copy = processed_entry.copy()
        for entry_attr_key, entry_attr_value in processed_entry_copy.items():
            if 'replace_from' in value and 'replace_to' in value:
                processed_entry[entry_attr_key] = (str(processed_entry[entry_attr_key]).
                                                   replace(value['replace_from'], value['replace_to']))

        return processed_entry


    def addColumn_proc(self, processed_entry, value):
        """
        Add a new column to the data entry.

        Args:
            processed_entry: The data row to modify
            value: Configuration dict with 'label', 'value', and optional 'column_index'

        Returns:
            dict: Modified data entry with new column added
        """
        # Bei genauer Postition (Spalte) hinzufuegen?
        if 'column_index' in value:
            processed_entry_list = list(processed_entry.items())
            processed_entry_list.insert((value['column_index'] - 1),
                                        (value['label'], value['value']))
            processed_entry = dict(processed_entry_list)
        else:
            processed_entry[value['label']] = value['value']

        return processed_entry


    def replace_proc(self, processed_entry, value):
        """
        Replace substring in a specific column.

        Args:
            processed_entry: The data row to modify
            value: Configuration dict with 'label', 'replace_from', 'replace_to'

        Returns:
            dict: Modified data entry with replacement applied
        """
        if value['label'] in processed_entry:
            if value['replace_from'] in str(processed_entry[value['label']]):
                processed_entry[value['label']] = str(processed_entry[value['label']]).replace(value['replace_from'],
                    value['replace_to'])

        return processed_entry


    def rename_proc(self, processed_entry, value):
        """
        Rename a column key in the data entry.

        Args:
            processed_entry: The data row to modify
            value: Configuration dict with 'label' (old name) and 'rename_to' (new name)

        Returns:
            dict: Modified data entry with column renamed

        Raises:
            KeyError: If the column to rename doesn't exist
        """
        if value['label'] == value['rename_to']:
            return processed_entry

        if value['label'] not in processed_entry:
            raise KeyError(f'{value['label']}')

        # Sub-methode fuer rekonstruieren von dict
        def reconstruct_dict(entry, old_key, new_key):
            keys = list(entry.keys())
            index = keys.index(old_key)
            values = list(entry.values())

            keys[index] = new_key

            return dict(zip(keys, values))

        # Uebertragen in originales entry
        processed_entry = reconstruct_dict(processed_entry, value['label'], value['rename_to'])

        return processed_entry


    def del_proc(self, processed_entry, value):
        if value['label'] in processed_entry:
            del processed_entry[value['label']]
        return processed_entry


    def setValue_proc(self, processed_entry, value, entry_index):
        # Werte in Reihe von Spalte eintragen sofern in Config beruecksichtigt
        if value["rows"] == 'all':
            processed_entry[value['label']] = value['setValue']
        else:
            # nur bestimmete Rows
            row_list = value["rows"]
            for row in row_list:
                if row == entry_index:
                    processed_entry[value['label']] = value['setValue']
                    break

        return processed_entry


    def cutRight_proc(self, processed_entry, value):
        if value['label'] in processed_entry:
            # Werte nach rechts abschneiden , nach Position oder Char.
            if 'position' in value and 'column' in value:
                processed_entry[value['column']] = processed_entry[value['label']][:value['position']]
            elif 'character' in value and 'column' in value:
                char_index = processed_entry[value['label']].find(value['character'])
                if not char_index == -1:
                    processed_entry[value['column']] = processed_entry[value['label']][:char_index]
            elif "position" in value:
                processed_entry[value['label']] = processed_entry[value['label']][:value['position']]
            elif 'character' in value:
                char_index = processed_entry[value['label']].find(value['character'])
                if not char_index == -1:
                    processed_entry[value['label']] = processed_entry[value['label']][:char_index]
        else:
            raise KeyError(f'{value['label']}')
        return processed_entry


    def cutLeft_proc(self, processed_entry, value):
        if value['label'] in processed_entry:
            # Reversiere den Wert um cutRight anzuwenden
            processed_entry[value['label']] = processed_entry[value['label']][::-1]

            processed_entry = self.cutRight_proc(processed_entry, value)
            # Zur�ck transformieren um richtigen Wert zu bekommen
            processed_entry[value['label']] = processed_entry[value['label']][::-1]
        else:
            raise KeyError(f'{value['label']}')
        return processed_entry


    def dbLookup_proc(self, processed_entry, value):
        """
        Perform database lookup via ERP-Admin to enrich data.

        This method executes a database lookup using ERP-Admin's dbLookup.bat
        to fetch additional data from the BueroPlus database and merge it with
        the current data entry.

        Args:
            processed_entry: The data row to enrich
            value: Configuration dict with 'label', 'identifier', 'table_name', etc.

        Returns:
            dict: Modified data entry with looked-up values

        Raises:
            ValueError: If required columns are missing during lookup
        """
        # Nachschauen ob DB-Lookup fuer diese Spalte bereits getan wurde, wenn nein ausfuehren
        if not self.buero_plus_data.get(value['label']):
            try:
                # Daten abgleichen und Ergebnisse als tupel mit id in buero_plus_data-Liste abspeichern
                self.load_buero_plus_table_data(value)
            except ValueError as e:
                raise ValueError(f"The following column couldnt be found in the data, "
                                 f"while doing the Lookup-Operation: {e} , please check the config to ensure "
                                 f"the existence of the column")

        # Daten aus buero+ anhand von identifier in originales Entry uebergeben
        for data_entry in reversed(self.buero_plus_data.get(value['label'])):
            if str(data_entry[value['identifier']]) == processed_entry[value['identifier']]:
                processed_entry[value['label']] = str(data_entry[value['label']])
                break

        return processed_entry


    def file_proc(self, data, value):
        if value['isFirst']:
            # Zwischendatensatz abspeichern
            if 'header' in value:
                if not value['header']:
                    conv_data_to_csv_0_header(data, value['dirname'], value['filename'])
                elif value['header']:
                    if value.get('test'):
                        conv_data_to_csv_log(data, value['dirname'], value['filename'])
                    else:
                        conv_data_to_csv(data, value['dirname'], value['filename'])
            else:
                conv_data_to_csv(data, value['dirname'], value['filename'])
            value['isFirst'] = False

        return value


    def calc_proc(self, processed_entry, value):
        ops = {
            "+": op.add,
            "-": op.sub,
            "*": op.mul,
            "/": op.truediv
        }

        # Operation durchfuehren, mit konstante oder Spalte
        if 'constant' in value:
            if value['constant'] == 'left':
                processed_entry[value['label']] = str(
                    ops[value['operator']](float(value["col1"].replace(",", ".")),
                                           float(processed_entry[value["col2"]].replace(",",
                                                                                        ".")))).replace(
                    ".", ",")
            elif value['constant'] == 'right':
                processed_entry[value['label']] = str(
                    ops[value['operator']](float(processed_entry[value["col1"]].replace(",", ".")),
                                           float(value["col2"].replace(",", ".")))).replace(".", ",")
            elif value['constant'] == 'both':
                processed_entry[value['label']] = str(
                    ops[value['operator']](float(value["col1"].replace(",", ".")),
                                           float(value["col2"].replace(",", ".")))).replace(".", ",")
        else:
            processed_entry[value['label']] = str(
                ops[value['operator']](float(processed_entry[value["col1"]].replace(",", ".")),
                                       float(processed_entry[
                                                 value["col2"]].replace(",", ".")))).replace(".", ",")

        return processed_entry


    def copy_proc(self, processed_entry, value):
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

        return processed_entry


    def concat_proc(self, processed_entry, value):

        isFirst = True
        tmp_value = ''
        # ueber mitgegeben Spalten iterieren und als concat in Ziel Spalte abspeichern
        for column in value['columns']:
            # sofern trennzeichen mitgegeben dieses mit einfuegen
            if 'delimiter' in value:
                if isFirst:
                    tmp_value = processed_entry[column]
                    isFirst = False
                else:
                    tmp_value = (tmp_value + value['delimiter'] + processed_entry[column])
            else:
                # ansonsten direkt miteinander verketten
                if isFirst:
                    tmp_value = processed_entry[column]
                    isFirst = False
                else:
                    tmp_value = (tmp_value + processed_entry[column])

        processed_entry[value['label']] = tmp_value

        return processed_entry


    def addString_proc(self, processed_entry, value):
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
                                processed_entry[value['label']][:int(value['position']) - 1]
                                + value['value'] +
                                processed_entry[value['label']][int(value['position']) - 1:])
                    else:
                        processed_entry[value['label']] = processed_entry[value['label']] + value[
                            'value']
        else:
            # sofern keine Condition, wird immer durchgesetzt
            if 'position' in value:
                processed_entry[value['label']] = (
                        processed_entry[value['label']][:int(value['position']) - 1]
                        + value['value'] +
                        processed_entry[value['label']][int(value['position']) - 1:])
            else:
                processed_entry[value['label']] = processed_entry[value['label']] + value['value']

        return processed_entry


    def copyMid_proc(self, processed_entry, value):
        if not isinstance(value['position'], int):
            raise KeyError('position')
        if not isinstance(value['amount'], int):
            raise KeyError('amount')

        if value['extraction'] == "except": # CutMid
            processed_entry[value['label']] = (processed_entry[value['input_col']][:value['position'] - 1] +
                                               processed_entry[value['input_col']][
                                               value['position'] + value['amount'] - 1:])
        elif value['extraction'] == "extract": # CutLeft and CutRight
            processed_entry[value['label']] = (processed_entry[value['input_col']]
                                                [value['position'] - 1:value['position'] + value['amount'] - 1])

        return processed_entry


    def compare_from_proc(self, processed_entry, value, del_row):
        # Spaltenabgleich
        cmp_col = processed_entry.get(value['compare_from'], None)

        if not 'numberGreaterThan' in value and not 'numberSmallerThan' in value:
            # Strings oder Equal-Ableichungen
            # Werte abgleichen (nur vorkommen oder exakt?)
            if 'accurate' in value:
                # Teilwert hinzufuegen oder ganze Zelle ersetzen:
                if 'addValue' in value:
                    if str(cmp_col) == str(value['expect']):
                        processed_entry, del_row = self.modify_value_with_addValue(
                            processed_entry,
                            value['label'],
                            value['found'], del_row)
                    else:
                        processed_entry, del_row = self.modify_value_with_addValue(
                            processed_entry,
                            value['label'],
                            value['notFound'], del_row)
                else:
                    if str(cmp_col) == str(value['expect']):
                        processed_entry, del_row = self.modify_value(processed_entry,
                                                                        value['label'],
                                                                        value['found'], del_row)
                    else:
                        processed_entry, del_row = self.modify_value(processed_entry,
                                                                        value['label'],
                                                                        value['notFound'],
                                                                        del_row)
            else:
                # Teilwert hinzufuegen oder ganze Zelle ersetzen:
                if 'addValue' in value:
                    if str(value['expect']) in cmp_col:
                        processed_entry, del_row = self.modify_value_with_addValue(processed_entry,
                                                                                      value['label'],
                                                                                      value['found'],
                                                                                      del_row)
                    else:
                        processed_entry, del_row = self.modify_value_with_addValue(
                            processed_entry,
                            value['label'],
                            value['notFound'], del_row)
                else:
                    if str(value['expect']) in cmp_col:
                        processed_entry, del_row = self.modify_value(processed_entry,
                                                                        value['label'],
                                                                        value['found'], del_row)
                    else:
                        processed_entry, del_row = self.modify_value(processed_entry,
                                                                        value['label'],
                                                                        value['notFound'],
                                                                        del_row)
        else:
            # Zahlen abfragen
            if 'numberGreaterThan' in value and 'numberSmallerThan' in value:
                if float(value['numberSmallerThan']) < float(cmp_col) < float(value[
                    'numberGreaterThan']):
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['found'], del_row)
                else:
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['notFound'], del_row)
            elif 'numberGreaterThan' in value:
                if float(value['numberGreaterThan']) < float(cmp_col):
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['found'], del_row)
                else:
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['notFound'], del_row)
            elif 'numberSmallerThan' in value:
                if float(value['numberSmallerThan']) > float(cmp_col):
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['found'], del_row)
                else:
                    processed_entry, del_row = self.modify_value(processed_entry, value['label'],
                                                                    value['notFound'], del_row)
            
        return processed_entry, del_row


    def load_buero_plus_table_data(self, value):
        # Ergebnis-Spalte generieren sofern nicht vorhanden - mittels Kopie
        modified_data = []
        isPresent = False
        for entry in self.processed_data:
            entry_copy = entry.copy()
            if entry.get(value['label'], None) is None:
                entry_copy[value['label']] = ""
                modified_data.append(entry_copy)
            else:
                isPresent = True
                break

        if not isPresent:
            self.processed_data = modified_data

        # CSV erstellen um ERP-Admin DBLookup in bat durchzufuehren
        conv_data_to_csv(self.processed_data, '_work', value['filename'])

        # Auf Existenz ueberpruefen
        if not os.path.isfile(os.path.join(BASE_DIR, '_work', value['filename'] + '.csv')):
            raise FileNotFoundError(f"Error: {os.path.join(BASE_DIR, '_work', value['filename'] + '.csv')}"
                                    f" couldnt be found or doesnt exist")

        # Index fuer Spalten bekommen fuer dblookup operation
        result_column_index = list(self.processed_data[0]).index(value['label']) + 1
        input_column_index = list(self.processed_data[0]).index(value['input_column']) + 1

        file_path = value['dirname'] + '\\' + value['filename']

        # Bat - DBLookup durchfuehren
        process = subprocess.Popen(
            [os.path.join(EXEC_DIR, 'erpadmin', 'dbLookup.bat'),
             EXEC_DIR ,
             BASE_DIR,
             self.MANDANT,
             str(result_column_index),
             value['table_name'],
             value['search_index'],
             str(input_column_index),
             value['buero_table_column'],
             file_path],
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

        # Von Buero+ manipulierte Liste einlesen
        df = pd.read_csv(os.path.join(BASE_DIR,'_work', value['filename'] + '.csv'), sep=";", encoding="latin1")
        csv_data = df.to_dict(orient="records")

        data_list = []

        # Tupel erstellen und in temp. Speicher laden (fuer uebergabe in aktuellen Datensatz)
        for entry in csv_data:
            tmp_dict = {}
            tmp_dict.update({value['label']: entry[value['label']]})
            tmp_dict.update({value['identifier']: entry[value['identifier']]})
            data_list.append(tmp_dict)

        self.buero_plus_data[value['label']] = data_list


    def modify_value(self, processed_entry, label, value, del_row):
        # Wert �ndern sofern nicht alter wert beibehalten wird
        if value != 'None' and value != 'DELETE':
            processed_entry[label] = value

        # Reihe l�schen sofern "DELETE" als Wert uebergeben wurde
        if value == 'DELETE':
            del_row = True
        return processed_entry, del_row


    def modify_value_with_addValue(self, processed_entry, label, value, del_row):
        # Wert �ndern sofern nicht alter wert beibehalten wird
        if value != 'None' and value != 'DELETE':
            processed_entry[label] = processed_entry[label] + " " + value

        # Reihe l�schen sofern "DELETE" als Wert uebergeben wurde
        if value == 'DELETE':
            del_row = True
        return processed_entry, del_row


    def __str__(self):
        return str(self.processed_data)
