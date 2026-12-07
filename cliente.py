# Archivo: cliente.py
# Autor: Javier Beltrán Argente
# Fecha: 07/12/2026
# Qué hace: cliente TCP de VALQI (Proyecto IV). Muestra el menú al usuario, convierte
#   cada opción en una petición de texto (COMANDO;parametro;...), la envía al servidor
#   (servidor.py) por un socket y muestra la respuesta. El cliente no descarga ni
#   procesa datos: todo eso lo hace el servidor.
# Uso: python cliente.py  (pide la IP o el nombre del equipo del servidor)
# Uso de IA: Claude Opus 5.5 (Anthropic) escribió este módulo a partir del cliente de la
#   PL7/PL8 y del menú de main.py. Revisado y ejecutado por Javi.
from socket import *

PUERTO = 10000  # el mismo que el servidor
MAX_PAGINAS = 10


def peticion(servidor, texto):
    # Abre una conexión, envía la petición y lee la respuesta hasta que el servidor
    # cierra la conexión (las respuestas largas llegan en varios trozos de 4096 bytes)
    socket_cliente = socket(AF_INET, SOCK_STREAM)
    socket_cliente.settimeout(300)  # descargar datos nuevos puede tardar
    socket_cliente.connect((servidor, PUERTO))
    socket_cliente.send(texto.encode())
    trozos = []
    while True:
        trozo = socket_cliente.recv(4096)
        if len(trozo) == 0:  # el servidor ha cerrado: ya tenemos toda la respuesta
            break
        trozos.append(trozo)
    socket_cliente.close()
    return b"".join(trozos).decode().rstrip("\r\n")


def pedir_numero(pregunta, minimo, maximo, por_defecto):
    # Pide un número al usuario hasta que escriba uno válido (Enter = valor por defecto)
    while True:
        texto = input(f"{pregunta} [{minimo}-{maximo}, Enter = {por_defecto}]: ").strip()
        if texto == "":
            return por_defecto
        if texto.isdigit() and minimo <= int(texto) <= maximo:
            return int(texto)
        print("  Valor no válido, prueba otra vez.")


def menu(servidor):
    while True:
        print("\n========== VALQI (cliente): alquileres en Valencia ==========")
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
            print("Portales: 1 = enalquiler, 2 = pisos.com, 3 = habitaclia")
            portales = input("¿Cuáles quieres? (p. ej. 1,3 ; Enter = todos): ").strip()
            if portales == "":
                portales = "1,2,3"
            paginas = pedir_numero("¿Cuántas páginas por portal?", 1, MAX_PAGINAS, 2)
            print("Descargando en el servidor, puede tardar un poco...")
            texto = f"DESCARGAR;{portales};{paginas}"
        elif opcion == "2":
            texto = "CARGAR"
        elif opcion == "3":
            texto = "DISTRITOS"
        elif opcion == "4":
            texto = "BARRIOS"
        elif opcion == "5":
            # Quitamos los ";" para que no rompan el formato de la petición
            lugar = input("Barrio o distrito (Enter = cualquiera): ").strip().replace(";", "")
            precio_max = pedir_numero("Precio máximo (€/mes)", 200, 15000, 15000)
            habitaciones = pedir_numero("Habitaciones mínimas", 0, 10, 0)
            texto = f"BUSCAR;{lugar};{precio_max};{habitaciones}"
        elif opcion == "6":
            texto = "PORTALES"
        else:
            print("  Opción no válida.")
            continue

        try:
            print("\n" + peticion(servidor, texto))
        except OSError as error:
            # No hay servidor en esa dirección, no responde, la red falla...
            print(f"  No se ha podido hablar con el servidor {servidor}: {error}")


if __name__ == "__main__":
    servidor = input("Servidor (IP o nombre del equipo, Enter = localhost): ").strip()
    if servidor == "":
        servidor = "localhost"
    menu(servidor)
