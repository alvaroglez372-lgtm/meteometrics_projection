from pathlib import Path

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
    # Añadiendo estos parámetros conseguimos des-anidar la tabla de historical sin 
    # perder los metadatos de la ciudad, dejando así todo en una sola 'tabla' (Dataframe).
    )
    data.columns = [column.split(".")[-1] for column in data.columns]
    data = data.loc[:, ~data.columns.duplicated(keep="first")]
    data = data[["city_name", "year", "month", "max", "unit"]]

    initial_records = len(data)

    # Corrige el separador decimal antes de convertir las métricas.
    metric_columns = ["year", "month", "max"]
    data.loc[:, metric_columns] = data.loc[:, metric_columns].replace(
        ",", ".", regex=True
    )

    # Todas las columnas excepto ciudad y unidad deben ser numéricas.
    numeric_columns = data.columns.difference(["city_name", "unit"])
    data[numeric_columns] = data[numeric_columns].apply(
        pd.to_numeric, errors="coerce"
    )

    # Convierte el valor sentinela en un dato nulo.
    data[numeric_columns] = data[numeric_columns].replace(-999.0, pd.NA)

    # Conserva un registro por ciudad, año y mes y ordénalos cronológicamente.
    data = data.drop_duplicates(subset=["city_name", "year", "month"])
    data = data.sort_values(["city_name", "year", "month"])

    # Convierte las temperaturas Fahrenheit a Celsius de forma vectorizada.
    fahrenheit_rows = data["unit"].eq("F")
    data.loc[fahrenheit_rows, "max"] = (
        data.loc[fahrenheit_rows, "max"] - 32
    ) * 5 / 9
    data.loc[fahrenheit_rows, "unit"] = "C"

    deleted_records = initial_records - len(data)
    report_path = Path(__file__).with_name("informe_limpieza.txt")
    with report_path.open("w", encoding="utf-8") as report:
        report.write(f"Registros iniciales: {initial_records}\n")
        report.write(f"Registros borrados: {deleted_records}\n")
        report.write(f"Registros finales: {len(data)}\n")

    print(data)
except requests.exceptions.RequestException as e:
    print(f'Error en la petición: {e}')