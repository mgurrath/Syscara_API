import json

class ExtendData:
    def __init__(self, data, attributes_class):
        self.data = data
        self.config_file = f"config/{attributes_class}.json"
        self.attributes = self.load_attributes_from_json(self.config_file)
        self.processed_data = self.extend_data()

    @staticmethod
    def load_attributes_from_json(file_path):
        with open(file_path, 'r') as file:
            attributes = json.load(file)
        return attributes

    def extend_data_c(self):
        processed_data = []
        for entry in self.data:
            processed_entry = entry.copy()  # Kopiere das vorhandene Element

            for key, value in self.attributes.items():
                if 'value' in value:
                    processed_entry[value['label']] = value['value']
                elif 'replace_from' in value and 'replace_to' in value:
                    if value['label'] in processed_entry:
                        processed_entry[value['label']] = processed_entry[value['label']].replace(value['replace_from'], value['replace_to'])
                elif 'copy_from' in value:
                    source_key = value['copy_from']
                    if source_key in processed_entry:
                        processed_entry[value['label']] = processed_entry[source_key]  # Hier den Wert des zweiten copy_from verwenden
                        if 'replace_from' in value and 'replace_to' in value:
                            processed_entry[value['label']] = processed_entry[value['label']].replace(value['replace_from'], value['replace_to'])
                elif 'rename_to' in value:
                    new_key = value['rename_to']
                    if value['label'] in processed_entry:
                        processed_entry[new_key] = processed_entry.pop(value['label'])

            processed_data.append(processed_entry)
        return processed_data


    def extend_data(self):
        processed_data = []
        for entry in self.data:
            processed_entry = entry.copy()  # Kopiere das vorhandene Element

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
                    if 'value' in value:
                        # Bei genauer Postition (Spalte) hinzufügen?
                        if 'column' in value:
                            processed_entry_list = list(processed_entry.items())
                            processed_entry_list.insert(value['column'], (value['label'], value['value']))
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
                    elif 'compare_from' in value:
                        # Spaltenabgleich
                        compared_column = processed_entry.get(value['compare_from'], None)
                        print(f"Davor: {processed_entry.get(value['label'])}")
                        # Wenn Liste:
                        if isinstance(compared_column, list):
                            isFound = False
                            for item in compared_column:
                                # Wert muss vorkommen oder exact?
                                if value['accurate']:
                                    if item == value['expect']:
                                        # Wert ändern sofern nicht alter wert beibehalten wird
                                        if value['found'] != 'None':
                                            processed_entry[value['label']] = value['found']

                                        isFound = True
                                        break
                                else:
                                    if str(value['expect']) in item:
                                        if value['found'] != 'None':
                                            processed_entry[value['label']] = value['found']

                                        isFound = True
                                        break

                            if not isFound:
                                processed_entry[value['label']] = value['notFound']

                        else:
                            # Wert abgleichen (nur vorkommen oder exakt?)
                            if value['accurate']:
                                if compared_column == value['expect']:
                                    # Wert ändern sofern nicht alter wert beibehalten wird
                                    if value['found'] != 'None':
                                        processed_entry[value['label']] = value['found']
                                else:
                                    processed_entry[value['label']] = value['notFound']

                            else:
                                if str(value['expect']) in compared_column:
                                    if value['found'] != 'None':
                                        processed_entry[value['label']] = value['found']
                                else:
                                    processed_entry[value['label']] = value['notFound']

                        print(f"Danach: {processed_entry.get(value['label'])}")


            processed_data.append(processed_entry)
        return processed_data

    def __str__(self):
        return str(self.processed_data)
