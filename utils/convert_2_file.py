"""
File conversion utilities module.

This module provides functions for converting data between different formats,
primarily for creating CSV and XLSX files from Python data structures,
and for handling base64-encoded file data.
"""
import base64
import json
import os
import shutil
import sys

import pandas as pd

from utils.paths import BASE_DIR, EXEC_DIR


def conv_data_to_csv(data, dest_dir, filename):
    """
    Convert list of dictionaries to CSV file with headers.

    Args:
        data: List of dictionaries to convert
        dest_dir: Destination directory name (relative to BASE_DIR)
        filename: Output filename without extension
    """
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(BASE_DIR, dest_dir, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' f�r ANSI

def conv_data_to_csv_log(data, dest_dir, filename):
    """
    Convert list of dictionaries to CSV file with headers (log directory).

    Similar to conv_data_to_csv but uses EXEC_DIR as base directory.

    Args:
        data: List of dictionaries to convert
        dest_dir: Destination directory name (relative to EXEC_DIR)
        filename: Output filename without extension
    """
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(EXEC_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(EXEC_DIR, dest_dir, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' f�r ANSI


def conv_data_to_csv_0_header(data, dest_dir, filename):
    """
    Convert list of dictionaries to CSV file without headers.

    Args:
        data: List of dictionaries to convert
        dest_dir: Destination directory name (relative to BASE_DIR)
        filename: Output filename without extension
    """
    df = pd.DataFrame(data)

    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(dest_dir_path, filename + '.csv')
    df.to_csv(output_file, index=False, sep=';', header=False, encoding='latin1')

def conv_csv_to_xlsx(src_dir, input_filename, output_filename):
    """
    Convert a CSV file to XLSX format.

    Args:
        src_dir: Source directory name (relative to BASE_DIR)
        input_filename: Input CSV filename without extension
        output_filename: Output XLSX filename without extension
    """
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
    """
    Convert base64-encoded data to an image file.

    Args:
        b64_data: Base64-encoded file content
        filename: Output filename without extension
        file_end: File extension (e.g., '.jpg', '.png')
        dest_dir: Destination directory name (relative to BASE_DIR)
    """
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    dest_dir_path = os.path.join(BASE_DIR, dest_dir)
    os.makedirs(dest_dir_path, exist_ok=True)

    output_file = os.path.join(BASE_DIR, dest_dir, filename + file_end)
    b64_data = base64.b64decode(b64_data)

    with open(output_file, 'wb') as file:
        file.write(b64_data)



def conv_data_to_lock_file(data, dest_dir, filename):
    """
    Convert list of dictionaries to a .lock file (CSV format).

    Used for creating temporary lock files during data processing.

    Args:
        data: List of dictionaries to convert
        dest_dir: Destination directory name (relative to BASE_DIR)
        filename: Output filename without extension
    """
    df = pd.DataFrame(data)
    # Ordner auf Existenz ueberpruefen, wenn nicht erstellen
    if not os.path.isdir(os.path.join(BASE_DIR, dest_dir)):
        os.mkdir(os.path.join(BASE_DIR, dest_dir))

    output_file = os.path.join(BASE_DIR, dest_dir, filename + '.lock')
    df.to_csv(output_file, index=False, sep=';', header=True, encoding='latin1')  # encoding='latin1' f�r ANSI

def copy_file(input_file, output_file):
    """
    Copy a file from source to destination.

    Args:
        input_file: Source file path
        output_file: Destination file path
    """
    shutil.copy2(input_file, output_file)