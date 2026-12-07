# VALQI
VALQI: comparador de precios de alquiler de vivienda en Valencia mediante web scraping de varios portales. Proyecto de Adquisición y Transmisión de Datos (GCD, UPV).

**Integrantes:** Javier Beltrán Argente, Nicolás Roig Meseguer, Javier Higuera Carrillo y Daniel Vidal Penades.

## Qué hace
Descarga anuncios de alquiler de Valencia capital de tres portales (Enalquiler, pisos.com y habitaclia), obtiene los 88 barrios oficiales y su población de la API de datos abiertos del Ayuntamiento, une y homogeneiza los datos (`filtrado.py`) y permite consultarlos: resumen por distrito y por barrio, búsqueda de pisos y comparación de portales.

## Cómo se usa
Requisitos: Python 3 con `requests`, `beautifulsoup4` y `pandas` (`python -m pip install requests beautifulsoup4 pandas`). Todo se ejecuta desde la carpeta del repositorio.

**Cliente/servidor (Proyecto IV):**
1. En el equipo servidor: `python servidor.py` (escucha en el puerto TCP 10000 y muestra su IP).
2. En el equipo cliente: `python cliente.py` y escribir la IP o el nombre del servidor (Enter = `localhost`).

**Versión local, sin red:** `python main.py`.

## Protocolo cliente/servidor
Una conexión TCP por petición. El cliente envía una línea de texto `COMANDO;parametro;...` y el servidor responde con texto y cierra la conexión.

| Petición | Respuesta |
|---|---|
| `DESCARGAR;1,2,3;paginas` | Descarga (scrapers + API), filtra y devuelve el informe |
| `CARGAR` | Carga los datos de la última descarga |
| `DISTRITOS` / `BARRIOS` / `PORTALES` | Resumen por distrito / por barrio / por portal |
| `BUSCAR;lugar;precio_max;habitaciones_min` | Los 10 anuncios más baratos que cumplen los filtros |

## Estructura
- `servidor.py`, `cliente.py`: modelo cliente/servidor con sockets TCP.
- `consultas.py`: descarga, carga, resúmenes y búsqueda (lo usan `servidor.py` y `main.py`).
- `filtrado.py`: unión y homogeneización de los datos (pandas, difflib).
- `scrapers/`: un módulo por fuente (`enalquiler.py`, `pisos.py`, `habitaclia.py`, `ayuntamiento.py`).
- `pruebas/`: scripts del Entregable II (una página por portal).
- `data/`: CSV generados (no se suben al repositorio).
