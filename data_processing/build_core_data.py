class BuildCustomerData:
    def __init__(self, data):
        self.data = data
        self.processed_data = self.merge_straße_hausnummer()
        self.processed_data = self.merge_suchbegriff()
        self.processed_data = self.merge_Na2()
        self.processed_data = self.add_Na3()

    def merge_straße_hausnummer(self):
        processed_data = []
        for entry in self.data:
            street = entry.get('Straße', '').strip()
            house_number = str(entry.get('Hausnummer', '')).strip()
            merged = (street + ' ' + house_number).strip()
            entry['«Adr.Re.Str»'] = merged
            # Entferne die Spalten "Straße" und "Hausnummer"
            del entry['Straße']
            del entry['Hausnummer']
            processed_data.append(entry)
        return processed_data

    def merge_suchbegriff(self):
        processed_data = []
        for entry in self.data:
            VNa = entry.get('«Adr.Re.Asp.VNa»', '').strip()
            NNa = str(entry.get('«Adr.Re.Asp.NNa»', '')).strip()
            merged = (NNa + ', ' + VNa).strip()
            entry['«Adr.SuchBeg»'] = merged
            processed_data.append(entry)
        return processed_data

    def merge_Na2(self):
        processed_data = []
        for entry in self.data:
            VNa = entry.get('«Adr.Re.Asp.VNa»', '').strip()
            NNa = str(entry.get('«Adr.Re.Asp.NNa»', '')).strip()
            merged = (VNa + ' ' + NNa).strip()
            entry['«Adr.Re.Na2»'] = merged
            processed_data.append(entry)
        return processed_data

    def add_Na3(self):
        processed_data = []
        for entry in self.data:
            firmenname = entry.get('Firmenname', '').strip()
            if firmenname:
                Na2 = entry.get('«Adr.Re.Na2»', '').strip()
                entry['«Adr.Re.Na3»'] = Na2
                entry['«Adr.Re.Na2»'] = entry['Firmenname']
            else:
                entry['«Adr.Re.Na3»'] = ''
            del entry['Firmenname']
            processed_data.append(entry)
        return processed_data


    def __iter__(self):
        return iter(self.processed_data)

    def __str__(self):
        return str(self.processed_data)
