# Asteroides cerca de la Tierra

Evaluación de Herramientas de Visualización · IDIA224 · Unidad III

El tablero consulta NASA Asteroids NeoWs para el periodo del 19 de octubre al 29 de noviembre de 2026. Descarga seis ventanas semanales, elimina filas incompletas y conserva una aproximación por asteroide y fecha. Incluye filtros por fechas, clasificación y semana, cuatro indicadores y cuatro gráficas. La consulta se almacena en caché durante una hora y los filtros se aplican sobre esa respuesta.

## Abrir en tu computadora

1. Instala Python 3.12 y abre una terminal dentro de la carpeta de este proyecto.
2. Instala las dependencias con `python -m pip install -r requirements.txt`. En Ubuntu, puedes crear y activar primero un entorno virtual con `python3 -m venv .venv` y `source .venv/bin/activate`.
3. Solicita una llave en [NASA Open APIs](https://api.nasa.gov/). Crea la carpeta `.streamlit` y, dentro, el archivo `secrets.toml`. Copia la línea del archivo `secrets.toml.ejemplo` y sustituye el texto de ejemplo por tu llave.
4. Arranca el tablero con `python -m streamlit run dashboard.py` y abre la dirección que indique la terminal.

## Publicar y entregar

1. Crea un repositorio **público** en GitHub. Sube `dashboard.py`, `requirements.txt`, `.gitignore`, `secrets.toml.ejemplo` y, si lo deseas, este README. Asegúrate de que `.gitignore` esté visible en el repositorio y conserva `.streamlit/secrets.toml` en tu equipo.
2. Desde [Streamlit Community Cloud](https://share.streamlit.io/), elige **Create app** y selecciona tu repositorio, la rama `main` y el archivo `dashboard.py`. En **Advanced settings → Secrets**, pega `mi_token = "TU_LLAVE_REAL"` con tu llave. Guarda y pulsa **Deploy**.
3. Abre la URL `.streamlit.app` desde tu celular con Wi-Fi apagado y datos móviles encendidos. Comprueba que se vean las tarjetas y las cuatro gráficas. Cambia el rango de fechas, la clasificación y la semana para verificar que el tablero responde.
4. Entrega en Classroom la liga de la app, la liga del repositorio público y `reporte.pdf` (máximo tres páginas).

## Fuente

[NASA Open APIs · Asteroids NeoWs](https://api.nasa.gov/)
