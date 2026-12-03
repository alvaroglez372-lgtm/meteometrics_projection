import requests
import pandas as pd

url = "https://meteometrics.rlopez.org/all"
try:
    response = requests.get(url)
    response.raise_for_status()
    raw_data = response.json()

    data = pd.json_normalize(
        raw_data,
        record_path=["location", "historical_data"],
        meta=[["location", "city_name"]],
    )
    data.columns = [column.split(".")[-1] for column in data.columns]
    data = data.loc[:, ~data.columns.duplicated(keep="first")]
    data = data[["city_name", "year", "month", "max", "unit"]]
    print(data)
except requests.exceptions.RequestException as e:
    print(f'Error en la petición: {e}')