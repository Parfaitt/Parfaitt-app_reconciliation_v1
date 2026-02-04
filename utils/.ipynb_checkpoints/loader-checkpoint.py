import pandas as pd
import csv

def load_file(file):
    if file.name.endswith(".csv"):
        raw = file.read().decode("utf-8", errors="ignore")
        delimiter = csv.Sniffer().sniff(raw.splitlines()[0]).delimiter
        file.seek(0)
        return pd.read_csv(file, delimiter=delimiter, dtype=str, low_memory=False)
    return pd.read_excel(file, dtype=str)
