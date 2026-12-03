# Meteometrics Projection

## Dashboard público

[**Abrir el dashboard interactivo en Streamlit**](https://meteometricsprojection-ejk5appfrby6nraseqgv9w.streamlit.app/)

Proyecto de análisis de temperaturas máximas mensuales por ciudad. Obtiene datos históricos de la API de Meteometrics, los limpia y normaliza, calcula proyecciones lineales y permite explorar los resultados en un dashboard interactivo.

## Funcionalidades

- Consulta los datos históricos de `https://meteometrics.rlopez.org/all`.
- Limpia registros duplicados y convierte valores no válidos en datos ausentes.
- Convierte las temperaturas expresadas en Fahrenheit a grados Celsius.
- Calcula el promedio histórico para cada ciudad y mes, y la anomalía de cada temperatura máxima respecto a ese promedio.
- Estima temperaturas para los diez años posteriores al último año disponible, ajustando una tendencia lineal por ciudad y mes.
- Genera gráficos interactivos, una tabla con búsqueda y descargas en CSV y Excel.

> Las estimaciones son una extrapolación lineal de los datos disponibles; no representan una predicción meteorológica oficial.

## Requisitos

- Python 3
- Acceso a Internet para consultar la API

Las dependencias del proyecto están listadas en [`requirements.txt`](requirements.txt).

## Instalación y uso

Desde la carpeta del proyecto, crea y activa un entorno virtual e instala las dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

En macOS o Linux, activa el entorno con:

```bash
source .venv/bin/activate
```

Primero descarga y procesa los datos:

```bash
python app.py
```

Este comando genera `meteometrics_data.csv` para el dashboard y `informe_limpieza.txt` con el recuento de registros iniciales, eliminados y finales.

Después inicia la aplicación:

```bash
streamlit run dashboard.py
```

Streamlit mostrará la dirección local donde abrir el dashboard en el navegador. Si todavía no existe `meteometrics_data.csv`, ejecuta antes `python app.py`.

## Uso del dashboard

1. Selecciona una ciudad para ver la evolución mensual de las temperaturas máximas y su tendencia lineal.
2. Consulta las anomalías respecto al promedio histórico mensual.
3. Busca texto en la tabla de datos.
4. Descarga los resultados visibles como CSV o Excel.

## Datos generados

El archivo `meteometrics_data.csv` incluye datos reales y estimados. Sus columnas son:

| Columna | Descripción |
| --- | --- |
| `city_name` | Nombre de la ciudad. |
| `year`, `month` | Año y mes del registro. |
| `max` | Temperatura máxima en grados Celsius. |
| `unit` | Unidad de temperatura (`C`). |
| `promedio_mensual` | Promedio histórico de temperatura máxima para esa ciudad y mes. |
| `diferencia_temperatura_maxima` | Diferencia entre `max` y `promedio_mensual`. |
| `data_type` | Tipo de registro: `real` o `estimado`. |

Los valores `-999` se consideran ausentes. Las proyecciones usan una tendencia independiente para cada combinación de ciudad y mes.

## Estructura principal

- `app.py`: descarga, depura y transforma los datos; calcula promedios y estimaciones.
- `dashboard.py`: carga el CSV y presenta los gráficos y herramientas de consulta.
- `requirements.txt`: dependencias de Python.
- `meteometrics_data.csv`: datos procesados generados por `app.py`.
- `informe_limpieza.txt`: resumen del proceso de limpieza generado por `app.py`.
