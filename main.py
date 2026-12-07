# Archivo: main.py
# Autor: Javier Beltrán Argente
# Fecha: 21/11/2026
# Qué hace: programa principal de VALQI. Muestra un menú, pregunta al usuario qué
#   portales y cuántas páginas quiere descargar, llama a los módulos de scraping
#   (scrapers/), a la API del Ayuntamiento y al filtrado (filtrado.py), guarda el
#   resultado en data/ y permite consultarlo (resumen, búsqueda, comparación).
# Uso: desde la carpeta del repositorio, python main.py
# Proyecto IV: la lógica se ha movido a consultas.py (la comparte con servidor.py);
#   main.py queda como versión local, sin red, del mismo programa.
# Uso de IA: Claude Opus 5.5 (Anthropic) escribió este módulo a partir de las decisiones
#   del grupo. Revisado y ejecutado por Javi.
import consultas


def pedir_numero(pregunta, minimo, maximo, por_defecto):
    # Pide un número al usuario hasta que escriba uno válido (Enter = valor por defecto)
    while True:
        texto = input(f"{pregunta} [{minimo}-{maximo}, Enter = {por_defecto}]: ").strip()
        if texto == "":
            return por_defecto
        if texto.isdigit() and minimo <= int(texto) <= maximo:
            return int(texto)
        print("  Valor no válido, prueba otra vez.")


def descargar():
    # Opción 1 del menú: pregunta portales y páginas, y llama a consultas.descargar
    print("\nPortales: 1 = enalquiler, 2 = pisos.com, 3 = habitaclia")
    eleccion = input("¿Cuáles quieres? (p. ej. 1,3 ; Enter = todos): ").strip()
    if eleccion == "":
        elegidos = list(consultas.PORTALES.keys())
    else:
        elegidos = []
        for parte in eleccion.split(","):
            if parte.strip() in consultas.PORTALES:
                elegidos.append(parte.strip())
    if len(elegidos) == 0:
        print("  No has elegido ningún portal válido.")
        return None, None
    paginas = pedir_numero("¿Cuántas páginas por portal?", 1, consultas.MAX_PAGINAS, 2)
    tabla, barrios, texto = consultas.descargar(elegidos, paginas)
    print(texto)
    return tabla, barrios


def menu():
    tabla = None
    barrios = None
    while True:
        print("\n========== VALQI: alquileres en Valencia ==========")
        print("1. Descargar datos nuevos (portales + Ayuntamiento)")
        print("2. Cargar los datos de la última descarga")
        print("3. Resumen por distrito")
        print("4. Resumen por barrio (con población)")
        print("5. Buscar pisos (barrio, precio, habitaciones)")
        print("6. Comparar portales")
        print("0. Salir")
        opcion = input("Elige una opción: ").strip()

        if opcion == "0":
            print("¡Hasta luego!")
            break
        elif opcion == "1":
            tabla, barrios = descargar()
        elif opcion == "2":
            tabla, barrios, texto = consultas.cargar()
            print("  " + texto)
        elif opcion in ["3", "4", "5", "6"]:
            if tabla is None:
                print("  Primero descarga (1) o carga (2) los datos.")
            elif opcion == "3":
                print("\n" + consultas.resumen_distritos(tabla))
            elif opcion == "4":
                print("\n" + consultas.resumen_barrios(tabla, barrios))
            elif opcion == "5":
                lugar = input("Barrio o distrito (Enter = cualquiera): ").strip()
                precio_max = pedir_numero("Precio máximo (€/mes)", 200, 15000, 15000)
                habitaciones = pedir_numero("Habitaciones mínimas", 0, 10, 0)
                print("\n" + consultas.buscar(tabla, barrios, lugar, precio_max, habitaciones))
            else:
                print("\n" + consultas.comparar_portales(tabla))
        else:
            print("  Opción no válida.")


if __name__ == "__main__":
    menu()
