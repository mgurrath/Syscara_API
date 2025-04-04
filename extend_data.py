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

    def extend_data(self):
        processed_data = []
        for entry in self.data:
            processed_entry = entry.copy()  # Kopiere das vorhandene Element

            for key, value in self.attributes.items():
                if 'value' in value:
                    processed_entry[key] = value['value']
                elif 'replace_from' in value and 'replace_to' in value:
                    if key in processed_entry:
                        processed_entry[key] = processed_entry[key].replace(value['replace_from'], value['replace_to'])
                elif 'copy_from' in value:
                    source_key = value['copy_from']
                    if source_key in processed_entry:
                        processed_entry[key] = processed_entry[source_key]  # Hier den Wert des zweiten copy_from verwenden
                        if 'replace_from' in value and 'replace_to' in value:
                            processed_entry[key] = processed_entry[key].replace(value['replace_from'], value['replace_to'])
                elif 'rename_to' in value:
                    new_key = value['rename_to']
                    if key in processed_entry:
                        processed_entry[new_key] = processed_entry.pop(key)

            processed_data.append(processed_entry)
        return processed_data

    def __str__(self):
        return str(self.processed_data)
