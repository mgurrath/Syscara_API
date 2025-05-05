import base64
import os
import sys

import pandas as pd

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys._MEIPASS
else:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def conv_data_to_csv(data, foldername,filename):
    df = pd.DataFrame(data)
    output_file = os.path.join(base_dir, foldername, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI
    print(f'Data saved as {output_file}')


def conv_data_to_csv_0_header(data, foldername, filename):
    df = pd.DataFrame(data)
    output_file = os.path.join(base_dir, foldername, filename + '.csv')
    print(f"Path: {output_file}")
    df.to_csv(output_file, index=False, sep=';', header=False, encoding='latin1')  # encoding='latin1' für ANSI
    print(f'Data saved as {output_file}')


def conv_csv_to_xlsx(input_filename, output_filename):
    input_file_path = os.path.join(base_dir, 'import', input_filename + '.csv')
    if not os.path.isfile(input_file_path):
        print(f"Error at converting csv into xlsx: File {input_file_path} cant be found or doesnt exist")
        return

    df = pd.read_csv(input_file_path, encoding='latin1', sep=';')
    output_file = os.path.join(base_dir, 'import', output_filename + '.xlsx')
    df.to_excel(output_file, index=False)
    print(f'Data saved as {output_file}')


def conv_list_to_xlsx_0_header(list_of_data, attr_name_spec, pre_filename,
                               post_filename):  # Namen der Dateien entspringt aus Column-variable
    # Datensätze iterieren und konvertieren
    for item in list_of_data:
        filename = pre_filename + str(item[attr_name_spec]) + post_filename
        conv_data_to_csv_0_header([item], 'import',filename)


def conv_b64_to_image_file(b64_data, filename, file_end):
    output_file = os.path.join(base_dir, 'files', filename + file_end)
    b64_data = base64.b64decode(b64_data)

    with open(output_file, 'wb') as file:
        file.write(b64_data)

    print(f"Data saved as {output_file}")

