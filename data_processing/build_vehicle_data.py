import json

class BuildCoreData:
    def __init__(self, data, attributes_class):
        self.data = data
        self.config_file = f"config/{attributes_class}.json"
        self.attributes = self.load_attributes_from_json(self.config_file)
        self.processed_data = self.concat_data()

    @staticmethod
    def load_attributes_from_json(file_path):
        with open(file_path, 'r') as file:
            attributes = json.load(file)
        return attributes

    def concat_data(self):
        processed_data = []
        # Attribute iterien
        for index, attribut in enumerate(self.data):
            for key, value in attribut.items():
                # Attribute auf Listen abfragen -> concats durchführen
                if isinstance(value, dict):
                    # config-attribut finden
                    for config_key, config_value in self.attributes.items():
                        if config_value.get("label") == key:
                            # concat durchführen


