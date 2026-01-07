import pandas as pd
import os

excel_file = 'Sektor_Hisseleri_Guncel.xlsx'
csv_file = 'Sektor_Hisseleri_Guncel.csv'

def convert():
    if not os.path.exists(excel_file):
        print(f"Error: {excel_file} not found.")
        return

    try:
        # Read the 'TUM_VERILER' sheet
        df = pd.read_excel(excel_file, sheet_name='TUM_VERILER')
        
        # Save as CSV
        df.to_csv(csv_file, index=False, encoding='utf-8-sig', sep=';')
        print(f"Successfully converted '{excel_file}' to '{csv_file}'")
        
    except Exception as e:
        print(f"Error converting file: {e}")

if __name__ == "__main__":
    convert()
