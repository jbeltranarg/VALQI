# Archivo: servidor.py
# Autor: Javier Beltrán Argente
# Fecha: 07/12/2026
# Qué hace: servidor TCP de VALQI (Proyecto IV, modelo cliente/servidor). Guarda los
#   datos (anuncios filtrados y barrios) y atiende las peticiones de los clientes
#   (cliente.py): descargar datos nuevos, cargar los guardados, resúmenes y búsqueda.
#   Sigue la estructura del servidor TCP de la práctica PL8: una conexión por petición,
#   peticiones de texto con el formato COMANDO;parametro;parametro.
# Uso: desde la carpeta del repositorio, python servidor.py
# Uso de IA: Claude Opus 5.5 (Anthropic) escribió este módulo a partir del servidor de la
#   PL8 y de las decisiones del grupo. Revisado y ejecutado por Javi.
from socket import *

import consultas

PUERTO = 10000  # el mismo puerto que en la PL8

# Datos que el servidor mantiene en memoria entre una petición y otra
datos = {"tabla": None, "barrios": None}


def atender(peticion):
    # Recibe el texto de la petición y devuelve el texto de la respuesta
    partes = peticion.split(";")
    comando = partes[0].upper()

    if comando == "DESCARGAR":
        # DESCARGAR;1,2,3;paginas
        elegidos = []
        for numero in partes[1].split(","):
            if numero.strip() in consultas.PORTALES:
                elegidos.append(numero.strip())
        paginas = int(partes[2])
        if len(elegidos) == 0 or paginas < 1 or paginas > consultas.MAX_PAGINAS:
            return "ERROR: portales o número de páginas no válidos."
        tabla, barrios, texto = consultas.descargar(elegidos, paginas)
        if tabla is not None:
            datos["tabla"] = tabla
            datos["barrios"] = barrios
        return texto

    if comando == "CARGAR":
        tabla, barrios, texto = consultas.cargar()
        if tabla is not None:
            datos["tabla"] = tabla
            datos["barrios"] = barrios
        return texto

    # El resto de peticiones necesitan datos
    if datos["tabla"] is None:
        return "ERROR: el servidor no tiene datos. Descarga (1) o carga (2) primero."

    if comando == "DISTRITOS":
        return consultas.resumen_distritos(datos["tabla"])
    if comando == "BARRIOS":
        return consultas.resumen_barrios(datos["tabla"], datos["barrios"])
    if comando == "PORTALES":
        return consultas.comparar_portales(datos["tabla"])
    if comando == "BUSCAR":
        # BUSCAR;texto;precio_maximo;habitaciones_minimas
        return consultas.buscar(datos["tabla"], datos["barrios"],
                                partes[1].strip(), int(partes[2]), int(partes[3]))
    return "ERROR: petición desconocida (" + comando + ")."


# Al arrancar, si hay datos de una descarga anterior, los cargamos
datos["tabla"], datos["barrios"], texto_inicio = consultas.cargar()
print(texto_inicio)

socket_servidor = socket(AF_INET, SOCK_STREAM)
socket_servidor.bind(("", PUERTO))  # "" = escuchar en todas las interfaces
socket_servidor.listen()
print("Servidor VALQI escuchando en el puerto", PUERTO)
print("Nombre de este equipo:", gethostname(), "| IP:", gethostbyname(gethostname()))

while True:
    (socket_conexion, direccion) = socket_servidor.accept()
    recibido = socket_conexion.recv(4096)
    recibido = recibido.decode().rstrip("\r\n")  # rstrip: necesario si se prueba con Telnet
    print("Petición de", direccion[0], "->", recibido)

    try:
        respuesta = atender(recibido)
    except (IndexError, ValueError):
        # Faltan parámetros o no son números: el servidor no se cae, avisa al cliente
        respuesta = "ERROR: formato de petición no válido (" + recibido + ")."

    # sendall envía la respuesta entera aunque ocupe más de un paquete (las tablas
    # pueden ser largas); después cerramos y el cliente sabe que ya está todo
    socket_conexion.sendall((respuesta + "\r\n").encode())
    socket_conexion.close()
