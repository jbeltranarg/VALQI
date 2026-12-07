# Archivo: consultas.py
# Autor: Javier Beltrán Argente
# Fecha: 07/12/2026
# Qué hace: la "lógica" de VALQI que antes estaba dentro de main.py: descargar
#   (scrapers + API + filtrado), cargar los datos guardados, los resúmenes y la búsqueda.
#   Cada función DEVUELVE un texto en lugar de imprimirlo, para que el servidor
#   (servidor.py) lo pueda enviar por el socket al cliente. main.py (versión local)
#   también lo usa, imprimiendo ese mismo texto.
# Uso de IA: Claude Opus 5.5 (Anthropic) separó estas funciones de main.py y las adaptó
#   para devolver texto. Revisado y ejecutado por Javi.
import os

import pandas as pd

import filtrado
from scrapers import ayuntamiento, enalquiler, habitaclia, pisos

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CSV_ANUNCIOS = os.path.join(CARPETA_DATOS, "valqi_anuncios.csv")
CSV_BARRIOS = os.path.join(CARPETA_DATOS, "valqi_barrios.csv")

# Portales disponibles: número -> (nombre, módulo)
PORTALES = {
    "1": ("enalquiler", enalquiler),
    "2": ("pisos.com", pisos),
    "3": ("habitaclia", habitaclia),
}
MAX_PAGINAS = 10  # límite para no hacer demasiadas peticiones seguidas


def descargar(elegidos, paginas):
    # Scraping de los portales elegidos ("1", "2", "3") + API + filtrado.
    # Devuelve (tabla, barrios, texto con el informe). Si falla, tabla = None.
    lineas = []
    barrios = ayuntamiento.obtener_barrios()
    if len(barrios) == 0:
        return None, None, "No se han podido descargar los barrios del Ayuntamiento."
    lineas.append(f"[1/3] Barrios oficiales (API del Ayuntamiento): {len(barrios)}")

    anuncios = []
    lineas.append("[2/3] Anuncios (web scraping):")
    for numero in elegidos:
        nombre, modulo = PORTALES[numero]
        try:
            nuevos = modulo.obtener_anuncios(paginas)
            lineas.append(f"  {nombre}: {len(nuevos)} anuncios ({paginas} páginas)")
            anuncios = anuncios + nuevos
        except Exception as error:
            # Si un portal falla (cambia su web, no responde...), seguimos con los demás
            lineas.append(f"  {nombre}: error ({error}). Sigo con el resto.")
    if len(anuncios) == 0:
        return None, None, "\n".join(lineas) + "\nNo se ha descargado ningún anuncio."

    tabla, informe = filtrado.homogeneizar(anuncios, barrios)
    lineas.append("[3/3] Filtrado y unión de los datos:")
    for paso, cantidad in informe:
        lineas.append(f"  {paso}: {cantidad}")

    os.makedirs(CARPETA_DATOS, exist_ok=True)
    tabla.to_csv(CSV_ANUNCIOS, sep=";", index=False, encoding="utf-8-sig")
    pd.DataFrame(barrios).to_csv(CSV_BARRIOS, sep=";", index=False, encoding="utf-8-sig")
    lineas.append("Guardado en data/valqi_anuncios.csv")
    return tabla, pd.DataFrame(barrios), "\n".join(lineas)


def cargar():
    # Lee los datos de la última descarga. Devuelve (tabla, barrios, texto)
    if not os.path.exists(CSV_ANUNCIOS):
        return None, None, "Todavía no hay datos guardados: descarga primero (opción 1)."
    tabla = pd.read_csv(CSV_ANUNCIOS, sep=";", encoding="utf-8-sig")
    barrios = pd.read_csv(CSV_BARRIOS, sep=";", encoding="utf-8-sig")
    return tabla, barrios, f"Cargados {len(tabla)} anuncios de data/valqi_anuncios.csv"


def resumen_distritos(tabla):
    # Precio medio y €/m² por distrito, de más caro a más barato
    resumen = tabla.groupby("distrito_oficial").agg(
        anuncios=("precio", "count"),
        precio_medio=("precio", "mean"),
        precio_m2_medio=("precio_m2", "mean"),
    ).round(0).sort_values("precio_m2_medio", ascending=False)
    return ("Precio del alquiler por distrito (de más caro a más barato por m²):\n"
            + resumen.to_string())


def resumen_barrios(tabla, barrios):
    # Por barrio, con la población del Ayuntamiento
    resumen = tabla.groupby(["distrito_oficial", "barrio_oficial"]).agg(
        anuncios=("precio", "count"),
        precio_medio=("precio", "mean"),
        precio_m2_medio=("precio_m2", "mean"),
        poblacion=("poblacion", "first"),
    ).round(0)
    resumen["poblacion"] = resumen["poblacion"].astype("Int64")  # 3013.0 -> 3013
    # Anuncios por cada 1.000 habitantes: cuánta oferta hay para el tamaño del barrio
    resumen["anuncios_por_1000_hab"] = (resumen["anuncios"] / resumen["poblacion"] * 1000).round(2)
    resumen = resumen.sort_values("precio_m2_medio", ascending=False)
    return f"Barrios con anuncios: {len(resumen)} de {len(barrios)}\n" + resumen.to_string()


def buscar(tabla, barrios, texto, precio_max, habitaciones):
    # Filtra por barrio o distrito (texto, "" = cualquiera), precio máximo y habitaciones
    lineas = []
    resultado = tabla
    if texto != "":
        # Reconocemos el nombre igual que en el filtrado: nombre oficial, sinónimos en
        # castellano ("Ruzafa") o el más parecido con difflib (erratas)
        claves_barrios = list(barrios["barrio"].apply(filtrado.clave))
        k = filtrado.buscar_nombre(texto, claves_barrios, filtrado.sinonimos_en_clave())
        columna = "barrio_oficial"
        tipo_zona = "barrio"
        if k == "":
            # Si no es un barrio, probamos con los distritos
            claves_distritos = list(barrios["distrito"].dropna().apply(filtrado.clave).unique())
            k = filtrado.buscar_nombre(texto, claves_distritos, {})
            columna = "distrito_oficial"
            tipo_zona = "distrito"
        if k == "":
            return f"No hay ningún barrio ni distrito de Valencia llamado '{texto}'."

        en_la_zona = tabla[tabla[columna].fillna("").apply(filtrado.clave) == k]
        if columna == "barrio_oficial":
            nombre = barrios[barrios["barrio"].apply(filtrado.clave) == k]["barrio"].iloc[0]
        else:
            nombre = barrios[barrios["distrito"].fillna("").apply(filtrado.clave) == k]["distrito"].iloc[0]
        lineas.append(f"Buscando en el {tipo_zona} {nombre}")
        if len(en_la_zona) == 0:
            lineas.append(f"El {tipo_zona} existe, pero en esta descarga no hay anuncios en él.")
            return "\n".join(lineas)
        resultado = en_la_zona

    resultado = resultado[resultado["precio"] <= precio_max]
    if habitaciones > 0:
        resultado = resultado[resultado["habitaciones"] >= habitaciones]

    lineas.append(f"{len(resultado)} anuncios encontrados. Los 10 más baratos:")
    columnas = ["portal", "tipo", "precio", "m2", "habitaciones", "barrio_oficial", "url"]
    mostrar = resultado.sort_values("precio")[columnas].head(10).copy()
    # Al haber datos vacíos, pandas guarda estos números con decimales (3.0): los pasamos
    # a enteros solo para mostrarlos (Int64 admite vacíos)
    for columna in ["precio", "m2", "habitaciones"]:
        mostrar[columna] = mostrar[columna].round(0).astype("Int64")
    lineas.append(mostrar.to_string(index=False))
    return "\n".join(lineas)


def comparar_portales(tabla):
    # Qué aporta cada portal y cómo de completos son sus datos
    resumen = tabla.groupby("portal").agg(
        anuncios=("precio", "count"),
        precio_medio=("precio", "mean"),
        precio_m2_medio=("precio_m2", "mean"),
        con_barrio=("barrio_oficial", "count"),
        con_m2=("m2", "count"),
    ).round(0)
    return "Comparación de portales:\n" + resumen.to_string()
