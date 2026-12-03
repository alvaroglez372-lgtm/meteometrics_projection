from io import BytesIO
from pathlib import Path
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA_PATH = Path(__file__).with_name("meteometrics_data.csv")
REQUIRED_COLUMNS = {
    "city_name",
    "year",
    "month",
    "max",
    "unit",
    "promedio_mensual",
    "diferencia_temperatura_maxima",
    "data_type",
}
TYPE_COLORS = {
    "real": "#1f77b4",
    "estimado": "#ff7f0e",
    "estimated": "#ff7f0e",
}


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, na_values=["-999", "-999.0"])
    df = df.replace([-999, "-999.0"], np.nan)

    missing_columns = REQUIRED_COLUMNS.difference(df.columns)
    if missing_columns:
        raise ValueError(
            "Faltan columnas necesarias en el CSV: "
            + ", ".join(sorted(missing_columns))
        )

    numeric_columns = [
        "year",
        "month",
        "max",
        "promedio_mensual",
        "diferencia_temperatura_maxima",
    ]
    df[numeric_columns] = df[numeric_columns].apply(
        pd.to_numeric, errors="coerce"
    )
    df["date"] = pd.to_datetime(
        {"year": df["year"], "month": df["month"], "day": 1},
        errors="coerce",
    )
    return df


def build_temperature_chart(city_data):
    chart_data = city_data.dropna(subset=["date", "year", "month", "max"])
    chart_data = chart_data.sort_values("date")

    fig = px.line(
        chart_data,
        x="date",
        y="max",
        color="data_type",
        color_discrete_map=TYPE_COLORS,
        markers=True,
        labels={
            "date": "Mes",
            "max": "Temperatura máxima (°C)",
            "data_type": "Tipo de dato",
        },
        title="Evolución mensual de la temperatura máxima",
    )

    # Ajusta una regresión lineal con NumPy usando reales y estimaciones.
    x_values = (
        chart_data["year"].to_numpy(dtype=float)
        + (chart_data["month"].to_numpy(dtype=float) - 1) / 12
    )
    y_values = chart_data["max"].to_numpy(dtype=float)
    valid_values = np.isfinite(x_values) & np.isfinite(y_values)
    x_values = x_values[valid_values]
    y_values = y_values[valid_values]

    if len(x_values) >= 2:
        x_centered = x_values - np.mean(x_values)
        denominator = np.sum(x_centered**2)
        if denominator > 0:
            slope = np.sum(x_centered * (y_values - np.mean(y_values))) / denominator
            intercept = np.mean(y_values) - slope * np.mean(x_values)
            trendline = intercept + slope * x_values
            fig.add_trace(
                go.Scatter(
                    x=chart_data.loc[valid_values, "date"],
                    y=trendline,
                    mode="lines",
                    name="Tendencia lineal",
                    line={"color": "#2ca02c", "dash": "dash", "width": 3},
                )
            )

    fig.update_layout(legend_title_text="Tipo de dato")
    return fig


def build_anomaly_chart(city_data):
    chart_data = city_data.dropna(
        subset=[
            "date",
            "max",
            "promedio_mensual",
            "diferencia_temperatura_maxima",
        ]
    ).sort_values("date")
    anomalies = chart_data["diferencia_temperatura_maxima"].to_numpy(dtype=float)
    colors = np.where(
        anomalies > 0,
        "#d62728",
        np.where(anomalies < 0, "#1f77b4", "#7f7f7f"),
    )

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=chart_data["date"],
            y=anomalies,
            base=chart_data["promedio_mensual"],
            marker_color=colors,
            customdata=chart_data[["max", "promedio_mensual"]].to_numpy(),
            hovertemplate=(
                "%{x|%Y-%m}<br>Máxima: %{customdata[0]:.1f} °C"
                "<br>Promedio histórico: %{customdata[1]:.1f} °C"
                "<br>Anomalía: %{y:+.1f} °C<extra></extra>"
            ),
            name="Temperatura máxima",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=chart_data["date"],
            y=chart_data["promedio_mensual"],
            mode="lines",
            name="Promedio mensual histórico",
            line={"color": "#444444", "dash": "dash"},
        )
    )
    fig.update_layout(
        title="Anomalía de temperatura máxima",
        xaxis_title="Mes",
        yaxis_title="Temperatura máxima (°C)",
        legend_title_text="",
    )
    return fig


def main():
    st.set_page_config(page_title="Meteometrics", layout="wide")
    st.title("Dashboard de temperaturas máximas")

    if not DATA_PATH.exists():
        st.error(
            "No se encontró meteometrics_data.csv. Ejecuta primero "
            "`python app.py` para obtener y guardar los datos."
        )
        return

    try:
        df = load_data()
    except (OSError, pd.errors.ParserError, ValueError) as error:
        st.error(f"No se pudieron cargar los datos: {error}")
        return

    cities = sorted(df["city_name"].dropna().unique())
    if not cities:
        st.warning("No hay ciudades disponibles para mostrar.")
        return

    selected_city = st.selectbox("Selecciona una ciudad", cities)
    city_data = df.loc[df["city_name"].eq(selected_city)]

    st.plotly_chart(build_temperature_chart(city_data), width="stretch")
    st.plotly_chart(build_anomaly_chart(city_data), width="stretch")

    st.subheader("Datos meteorológicos")
    search_text = st.text_input("Buscar texto en la tabla")
    table_data = df
    if search_text:
        row_matches = (
            df.astype("string")
            .fillna("")
            .apply(
                lambda column: column.str.contains(
                    re.escape(search_text), case=False, na=False
                )
            )
            .any(axis=1)
        )
        table_data = df.loc[row_matches]

    st.dataframe(table_data, hide_index=True, width="stretch")

    csv_data = table_data.to_csv(index=False).encode("utf-8-sig")
    excel_buffer = BytesIO()
    table_data.to_excel(excel_buffer, index=False, engine="openpyxl")
    csv_column, excel_column = st.columns(2)
    csv_column.download_button(
        "Descargar CSV",
        data=csv_data,
        file_name="meteometrics_data.csv",
        mime="text/csv",
    )
    excel_column.download_button(
        "Descargar Excel",
        data=excel_buffer.getvalue(),
        file_name="meteometrics_data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    main()
