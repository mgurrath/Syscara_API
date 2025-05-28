import base64
import json
import os
import shutil
import sys

import pandas as pd

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys._MEIPASS
else:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def conv_data_to_csv(data, dest_dir,filename):
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    if not os.path.isdir(os.path.join(base_dir, dest_dir)):
        os.mkdir(os.path.join(base_dir, dest_dir))

    output_file = os.path.join(base_dir, dest_dir, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI
    print(f'Data saved as {output_file}')


def conv_data_to_csv_0_header(data, dest_dir, filename):
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    if not os.path.isdir(os.path.join(base_dir, dest_dir)):
        os.mkdir(os.path.join(base_dir, dest_dir))
    output_file = os.path.join(base_dir, dest_dir, filename + '.csv')
    print(f"Path: {output_file}")
    df.to_csv(output_file, index=False, sep=';', header=False, encoding='latin1')  # encoding='latin1' für ANSI
    print(f'Data saved as {output_file}')


def conv_csv_to_xlsx(src_dir ,input_filename,output_filename):
    input_file_path = os.path.join(base_dir, src_dir, input_filename + '.csv')
    if not os.path.isfile(input_file_path):
        print(f"Error at converting csv into xlsx: File {input_file_path} cant be found or doesnt exist")
        return

    df = pd.read_csv(input_file_path, encoding='latin1', sep=';')
    output_file = os.path.join(base_dir, 'import', output_filename + '.xlsx')
    df.to_excel(output_file, index=False)
    print(f'Data saved as {output_file}')

def conv_csv_to_xlsx_0_header(src_dir ,input_filename,output_filename):
    input_file_path = os.path.join(base_dir, src_dir, input_filename + '.csv')
    if not os.path.isfile(input_file_path):
        print(f"Error at converting csv into xlsx: File {input_file_path} cant be found or doesnt exist")
        return

    df = pd.read_csv(input_file_path, encoding='latin1', sep=';')
    output_file = os.path.join(base_dir, 'import', output_filename + '.xlsx')
    df.to_excel(output_file, index=False, header=False)
    print(f'Data saved as {output_file}')


def conv_b64_to_image_file(b64_data, filename, file_end, dest_dir):
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    if not os.path.isdir(os.path.join(base_dir, dest_dir)):
        os.mkdir(os.path.join(base_dir, dest_dir))
    output_file = os.path.join(base_dir, dest_dir, filename + file_end)
    b64_data = base64.b64decode(b64_data)

    with open(output_file, 'wb') as file:
        file.write(b64_data)

    print(f"Data saved as {output_file}")


def conv_data_to_lock_file(data, dest_dir, filename):
    # In Lockfile schreiben
    with open(os.path.join(base_dir, dest_dir, filename + '.lock'), 'w') as file:
        json.dump(data, file , indent=2)

    print(f"Data saved as {os.path.join(base_dir, dest_dir, filename + '.lock')}")

def copy_file(input_file, output_file):
    shutil.copy2(input_file, output_file)