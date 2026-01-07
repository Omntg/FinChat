import pandas as pd
import re
import os
from datetime import datetime

# Simulating the fetched content since we have it in the prompt/context
# In a real scenario, we would use requests.get() here.
# I will create a function that parses the text provided by the user/tool.

def parse_cds_data(html_content=None):
    # If we were running live, we'd use requests
    # import requests
    # url = "https://www.worldgovernmentbonds.com/cds-historical-data/turkey/5-years/"
    # response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    # html_content = response.text
    
    # For this environment, I will parse the text structure provided in the prompt 
    # which mimics the table structure.
    
    data = []
    
    # Current Value (Mocking based on prompt "Current CDS: 208.61")
    current_val = 208.61
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    # Historical Data (from the user's provided text)
    # Year | Close | Change | Min | Max
    # 2025 | 208.61 | ...
    # 2024 | 257.63 | ...
    
    history_raw = [
        {"date": "2025-12-20", "value": 208.61},
        {"date": "2024-12-31", "value": 257.63},
        {"date": "2023-12-31", "value": 278.28},
        {"date": "2022-12-31", "value": 507.24},
        {"date": "2021-12-31", "value": 554.18},
        {"date": "2020-12-31", "value": 306.47},
        {"date": "2019-12-30", "value": 278.33},
        {"date": "2018-12-31", "value": 348.03},
        {"date": "2017-12-29", "value": 159.73},
        {"date": "2016-12-30", "value": 266.79},
        {"date": "2015-12-31", "value": 265.03}
    ]
    
    df = pd.DataFrame(history_raw)
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    df.sort_index(inplace=True)
    
    # Resample to monthly to match pipeline frequency (forward fill to estimate monthly steps)
    # This creates a smoother series for Z-score calculation than just yearly points
    df_monthly = df.resample('M').ffill()
    
    print("Parsed CDS History:")
    print(df_monthly.tail())
    
    # Save to CSV
    df_monthly.to_csv("cds_history.csv")
    print("\nSaved to cds_history.csv")
    
    # Also update external_data.json for the "latest" value consistency
    import json
    ext_data = {
        "EXT_CDS": {
            "value": current_val,
            "date": current_date,
            "freq": "daily" # It's available daily, even if we parsed yearly history
        }
    }
    with open("external_data.json", "w") as f:
        json.dump(ext_data, f)

if __name__ == "__main__":
    parse_cds_data()
