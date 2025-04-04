import os
import pandas as pd

class Convert2File:
    def __init__(self, data):
        self.data = data

    def Convert2CSV(self, filename):
        df = pd.DataFrame(self.data)
        output_file = os.path.join('import', filename + '.csv')
        df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI
        print(f'Data saved as {output_file}')

    def Convert2XLSX(self, filename):
        df = pd.DataFrame(self.data)
        output_file = os.path.join('import', filename + '.xlsx')
        df.to_excel(output_file, index=False)
        print(f'Data saved as {output_file}')
