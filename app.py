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

    df = data.copy()
    group_columns = ["city_name", "month"]

    # Calcula medias históricas con datos reales antes de añadir estimaciones.
    df["promedio_mensual"] = df.groupby(group_columns)["max"].transform("mean")
    df["diferencia_temperatura_maxima"] = df["max"] - df["promedio_mensual"]
    df["data_type"] = "real"

    # Excluye registros incompletos y duplicados al calcular las tendencias.
    trend_history = (
        df.dropna(subset=["city_name", "year", "month", "max", "unit"])
        .drop_duplicates(subset=["city_name", "year", "month"])
        .copy()
    )
    trend_history["_year_centered"] = trend_history["year"] - trend_history.groupby(
        group_columns
    )["year"].transform("mean")
    trend_history["_max_centered"] = trend_history["max"] - trend_history.groupby(
        group_columns
    )["max"].transform("mean")
    trend_history["_covariance"] = (
        trend_history["_year_centered"] * trend_history["_max_centered"]
    )
    trend_history["_year_variance"] = trend_history["_year_centered"] ** 2

    # Calcula una pendiente lineal por ciudad y mes; un solo dato implica pendiente cero.
    trends = trend_history.groupby(group_columns, as_index=False).agg(
        mean_year=("year", "mean"),
        promedio_mensual=("max", "mean"),
        covariance_sum=("_covariance", "sum"),
        variance_sum=("_year_variance", "sum"),
        unit=("unit", "last"),
    )
    trends["trend_per_year"] = (
        trends["covariance_sum"]
        .div(trends["variance_sum"].where(trends["variance_sum"].ne(0)))
        .fillna(0)
    )

    # Evita fechas repetidas empezando después del último año registrado.
    last_year = int(
        data.dropna(subset=["city_name", "year", "month"])["year"].max()
    )
    future_years = pd.DataFrame({"year": range(last_year + 1, last_year + 11)})
    estimates = trends.merge(future_years, how="cross")
    estimates["max"] = estimates["promedio_mensual"] + estimates[
        "trend_per_year"
    ] * (estimates["year"] - estimates["mean_year"])
    estimates["diferencia_temperatura_maxima"] = (
        estimates["max"] - estimates["promedio_mensual"]
    )
    estimates["data_type"] = "estimado"
    estimates = estimates[
        [
            "city_name",
            "year",
            "month",
            "max",
            "unit",
            "promedio_mensual",
            "diferencia_temperatura_maxima",
            "data_type",
        ]
    ]

    df = pd.concat([df, estimates], ignore_index=True)
    df = df.sort_values(["city_name", "year", "month"]).reset_index(drop=True)
    data_path = Path(__file__).with_name("meteometrics_data.csv")
    df.to_csv(data_path, index=False, na_rep="")
    print(df)
except requests.exceptions.RequestException as e:
    print(f'Error en la petición: {e}')