import argparse
import csv
import logging
import os
import re
import time

from pathlib import Path

import chardet
import pandas as pd

from word2number import w2n
from dateutil.parser import parse

from openpyxl import load_workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Border,
    Side,
    Alignment
)

# -------------------------------------------------
# LOGGING
# -------------------------------------------------

logging.basicConfig(
    filename="converter.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -------------------------------------------------
# GLOBAL REPORT
# -------------------------------------------------

REPORT = {
    "rows_read": 0,
    "rows_written": 0,
    "duplicates_removed": 0,
    "blank_rows_removed": 0,
    "blank_columns_removed": 0,
    "missing_values_filled": 0,
    "currency_symbols_removed": 0,
    "word_numbers_converted": 0,
    "invalid_numeric_values": 0,
    "outliers_detected": 0,
    "numeric_columns_cleaned": [],
    "processing_time": 0
}

# -------------------------------------------------
# DETECT ENCODING
# -------------------------------------------------

def detect_encoding(file_path):

    with open(file_path, "rb") as f:
        raw = f.read(50000)

    result = chardet.detect(raw)

    return result["encoding"] or "utf-8"

# -------------------------------------------------
# DETECT DELIMITER
# -------------------------------------------------

def detect_delimiter(file_path, encoding):

    with open(
        file_path,
        encoding=encoding,
        errors="ignore"
    ) as f:

        sample = f.read(5000)

    try:

        dialect = csv.Sniffer().sniff(sample)

        return dialect.delimiter

    except:

        return ","

# -------------------------------------------------
# READ CSV
# -------------------------------------------------

def load_csv(file_path):

    encoding = detect_encoding(file_path)

    delimiter = detect_delimiter(
        file_path,
        encoding
    )

    logging.info(f"Encoding : {encoding}")

    logging.info(f"Delimiter : {delimiter}")

    df = pd.read_csv(

        file_path,

        encoding=encoding,

        delimiter=delimiter,

        low_memory=False

    )

    REPORT["rows_read"] = len(df)

    return df

# -------------------------------------------------
# STANDARDIZE COLUMN NAMES
# -------------------------------------------------

def standardize_columns(df):

    cols = []

    for c in df.columns:

        c = str(c)

        c = c.strip()

        c = c.lower()

        c = c.replace(" ", "_")

        c = c.replace("-", "_")

        c = re.sub("_+", "_", c)

        cols.append(c)

    df.columns = cols

    return df

# -------------------------------------------------
# REMOVE EMPTY ROWS/COLUMNS
# -------------------------------------------------

def remove_empty(df):

    before = len(df)

    df = df.dropna(how="all")

    REPORT["blank_rows_removed"] = before - len(df)

    before_cols = len(df.columns)

    df = df.dropna(axis=1, how="all")

    REPORT["blank_columns_removed"] = before_cols - len(df.columns)

    return df

# -------------------------------------------------
# REMOVE DUPLICATES
# -------------------------------------------------

def remove_duplicates(df):

    before = len(df)

    df = df.drop_duplicates()

    REPORT["duplicates_removed"] = before - len(df)

    return df

# -------------------------------------------------
# BASIC CLEANING
# -------------------------------------------------

def basic_clean(df):

    df.replace(

        [

            "",

            " ",

            "NULL",

            "null",

            "None",

            "none",

            "NaN",

            "nan",

            "N/A",

            "-"

        ],

        pd.NA,

        inplace=True

    )

    df = standardize_columns(df)

    df = remove_empty(df)

    df = remove_duplicates(df)

    return df

# -------------------------------------------------
# CLI
# -------------------------------------------------

def get_arguments():

    parser = argparse.ArgumentParser(

        description="Smart CSV Cleaner"

    )

    parser.add_argument(

        "input",

        help="Input CSV file"

    )

    parser.add_argument(

        "-o",

        "--output",

        help="Output Excel file"

    )

    return parser.parse_args()

# -------------------------------------------------
# SMART NUMERIC COLUMN DETECTION
# -------------------------------------------------

def looks_numeric(series):

    values = series.dropna().astype(str)

    if len(values) == 0:
        return False

    count = 0

    for value in values:

        value = value.lower().strip()

        if re.search(r"\d", value):
            count += 1

        elif any(symbol in value for symbol in ["₹","$","€","£","¥"]):
            count += 1

        elif any(word in value for word in [
            "one","two","three","four","five",
            "six","seven","eight","nine","ten",
            "hundred","thousand","million"
        ]):
            count += 1

    return count >= len(values) * 0.40


# -------------------------------------------------
# CLEAN SINGLE VALUE
# -------------------------------------------------

def clean_numeric_value(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.lower() in [

        "",

        "null",

        "none",

        "nan",

        "n/a",

        "-"

    ]:

        return None

    original = value

    # remove currency

    if re.search(r"[₹$€£¥]", value):

        REPORT["currency_symbols_removed"] += 1

        value = re.sub(r"[₹$€£¥]", "", value)

    # remove commas

    value = value.replace(",", "")

    # convert words to numbers

    try:

        value = str(

            w2n.word_to_num(value)

        )

        REPORT["word_numbers_converted"] += 1

    except:

        pass

    # remove unwanted characters

    value = re.sub(

        r"[^0-9.\-]",

        "",

        value

    )

    if value == "":

        REPORT["invalid_numeric_values"] += 1

        return None

    try:

        return float(value)

    except:

        REPORT["invalid_numeric_values"] += 1

        return None


# -------------------------------------------------
# CLEAN NUMERIC COLUMN
# -------------------------------------------------

def clean_numeric_column(df, column):

    df[column] = df[column].apply(

        clean_numeric_value

    )

    missing = df[column].isna().sum()

    REPORT["missing_values_filled"] += int(missing)

    median = df[column].median()

    if pd.isna(median):

        median = 0

    df[column] = df[column].fillna(median)

    # OUTLIERS

    q1 = df[column].quantile(.25)

    q3 = df[column].quantile(.75)

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr

    upper = q3 + 1.5 * iqr

    outliers = (

        (df[column] < lower)

        |

        (df[column] > upper)

    )

    REPORT["outliers_detected"] += int(outliers.sum())

    df[column] = df[column].clip(

        lower,

        upper

    )

    REPORT["numeric_columns_cleaned"].append(column)

    return df


# -------------------------------------------------
# DETECT ALL NUMERIC COLUMNS
# -------------------------------------------------

def clean_numeric_columns(df):

    for column in df.columns:

        try:

            if looks_numeric(df[column]):

                logging.info(

                    f"Cleaning numeric column : {column}"

                )

                df = clean_numeric_column(

                    df,

                    column

                )

        except Exception as e:

            logging.warning(

                f"{column} skipped : {e}"

            )

    return df

# -------------------------------------------------
# DATE PARSING
# -------------------------------------------------

def parse_date(value):

    if pd.isna(value):
        return value

    try:
        return parse(
            str(value),
            fuzzy=False
        )
    except:
        return value


def detect_dates(df):

    for column in df.columns:

        if column in REPORT["numeric_columns_cleaned"]:
            continue

        converted = df[column].apply(parse_date)

        success = 0

        for a, b in zip(df[column], converted):

            if type(a) != type(b):
                success += 1

        if success >= len(df) * 0.5:

            df[column] = pd.to_datetime(
                converted,
                errors="coerce"
            )

    return df


# -------------------------------------------------
# TEXT CLEANING
# -------------------------------------------------

def clean_text_columns(df):

    for column in df.columns:

        if column in REPORT["numeric_columns_cleaned"]:
            continue

        if pd.api.types.is_string_dtype(df[column]):

            df[column] = (

                df[column]

                .astype(str)

                .str.strip()

                .replace("nan", "")

            )

    return df


# -------------------------------------------------
# EXCEL FORMATTING
# -------------------------------------------------

def format_excel(output_file):

    wb = load_workbook(output_file)

    ws = wb.active

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="4472C4"
    )

    header_font = Font(
        bold=True,
        color="FFFFFF"
    )

    thin = Side(style="thin")

    border = Border(

        left=thin,

        right=thin,

        top=thin,

        bottom=thin

    )

    for cell in ws[1]:

        cell.fill = header_fill

        cell.font = header_font

        cell.border = border

        cell.alignment = Alignment(
            horizontal="center"
        )

    ws.freeze_panes = "A2"

    ws.auto_filter.ref = ws.dimensions

    for column in ws.columns:

        length = 0

        letter = column[0].column_letter

        for cell in column:

            try:

                length = max(
                    length,
                    len(str(cell.value))
                )

            except:
                pass

        ws.column_dimensions[
            letter
        ].width = min(length + 3, 40)

    wb.save(output_file)


# -------------------------------------------------
# REPORT
# -------------------------------------------------

def print_report():

    print()

    print("=" * 55)

    print("SMART CSV CLEANING REPORT")

    print("=" * 55)

    for key, value in REPORT.items():

        print(f"{key:<30}: {value}")

    print("=" * 55)


# -------------------------------------------------
# CONVERTER
# -------------------------------------------------

def convert(input_file, output_file):

    start = time.time()

    logging.info("Loading CSV")

    df = load_csv(input_file)

    logging.info("Basic Cleaning")

    df = basic_clean(df)

    logging.info("Cleaning Numeric Columns")

    df = clean_numeric_columns(df)

    logging.info("Parsing Dates")

    df = detect_dates(df)

    logging.info("Cleaning Text")

    df = clean_text_columns(df)

    REPORT["rows_written"] = len(df)

    logging.info("Saving Excel")

    df.to_excel(

        output_file,

        index=False,

        engine="openpyxl"

    )

    format_excel(output_file)

    REPORT["processing_time"] = round(

        time.time() - start,

        2

    )

    print_report()

    print()

    print("Excel File Saved Successfully")

    print(output_file)


# -------------------------------------------------
# MAIN
# -------------------------------------------------

def main():

    args = get_arguments()

    input_file = args.input

    output_file = args.output

    if output_file is None:

        output_file = str(

            Path(input_file).with_suffix(".xlsx")

        )

    if not os.path.exists(input_file):

        print()

        print("Input file not found.")

        return

    try:

        convert(

            input_file,

            output_file

        )

    except Exception as e:

        logging.exception(e)

        print()

        print("ERROR")

        print(e)


if __name__ == "__main__":

    main()

