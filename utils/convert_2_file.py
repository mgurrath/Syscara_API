import base64
import json
import os
import shutil
import sys

import pandas as pd

from utils.paths import BASE_DIR, EXEC_DIR


def conv_data_to_csv(data, dest_dir,filename):
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(BASE_DIR, dest_dir, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI

def conv_data_to_csv_log(data, dest_dir,filename):
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(EXEC_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(EXEC_DIR, dest_dir, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI


def conv_data_to_csv_0_header(data, dest_dir, filename):
    df = pd.DataFrame(data)

    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(dest_dir_path, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=False, encoding='latin1')

def conv_csv_to_xlsx(src_dir ,input_filename,output_filename):
    input_file_path = os.path.join(BASE_DIR, src_dir, input_filename + '.csv')
    if not os.path.isfile(input_file_path):
        print(f"Warning: Converting CSV into XLSX: File {input_file_path} cant be found or doesnt exist")
        return

    # I/O Paths setzen, init.
    dest_dir_path = os.path.join(EXEC_DIR, 'imports')
    os.makedirs(dest_dir_path, exist_ok=True)
    output_file = os.path.join(EXEC_DIR, 'imports', output_filename + '.xlsx')

    # einlesen, konvertieren
    df = pd.read_csv(input_file_path, encoding='latin1', sep=';')
    df.to_excel(output_file, index=False)

def conv_b64_to_image_file(b64_data, filename, file_end, dest_dir):
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(BASE_DIR, dest_dir, filename + file_end)
    b64_data = base64.b64decode(b64_data)

    with open(output_file, 'wb') as file:
        file.write(b64_data)



def conv_data_to_lock_file(data, dest_dir, filename):
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    if not os.path.isdir(os.path.join(BASE_DIR, dest_dir)):
        os.mkdir(os.path.join(BASE_DIR, dest_dir))

    output_file = os.path.join(BASE_DIR, dest_dir, filename + '.lock')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' für ANSI

def copy_file(input_file, output_file):
    shutil.copy2(input_file, output_file)