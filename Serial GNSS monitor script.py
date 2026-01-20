import serial # Para comunicación por puerto serie con dispositivos
import serial.tools.list_ports # Para listar puertos COM disponibles
import time # Para retardos y control de tiempos
import datetime # Para obtener fecha y hora actual del sistema

# VARIABLES DE CONFIGURACIÓN
velocidad_baudios = 115200 # Velocidad de comunicación estándar para módulos AT
intervalo_lectura = 10 # Intervalo en segundos entre lecturas de coordenadas

# TEXTO CLAVE PARA IDENTIFICAR PUERTO GNSS/NMEA
texto_busqueda_nmea = "NMEA" # Texto a buscar en descripción del puerto

# FUNCIONES
# Busca puerto COM que contenga texto específico en su descripción
def buscar_puerto_nmea(lista_puertos, texto_busqueda):
    for puerto_info in lista_puertos:
        if texto_busqueda.lower() in puerto_info.description.lower():
            return puerto_info # Devolver primer puerto que coincida
    
    return None # No se encontró puerto con texto buscado

# Envía comando AT al módulo GNSS y devuelve respuesta formateada
def enviar_comando_at(conexion_serie, comando_at, tiempo_espera_respuesta = 0.5):
    # Escribir comando AT con terminación CR+LF (estándar AT)
    conexion_serie.write((comando_at + "\r\n").encode())
    
    time.sleep(tiempo_espera_respuesta) # Esperar respuesta del módulo
    
    # Leer todas las líneas disponibles en el buffer
    lineas_respuesta = []
    
    while conexion_serie.in_waiting:
        try:
            linea_actual = conexion_serie.readline().decode("ascii", errors = "ignore").strip()
            
            if linea_actual: # Solo agregar líneas no vacías
                lineas_respuesta.append(linea_actual)
        except:
            continue # Ignorar errores de decodificación
    
    return lineas_respuesta # Devolver lista de líneas de respuesta

# Procesa respuesta de comando AT+CGNSSINFO para extraer coordenadas
def procesar_respuesta_gnssinfo(lineas_respuesta):
    # Buscar línea que contiene datos GNSS (comienza con +CGNSSINFO:)
    for linea in lineas_respuesta:
        if linea.startswith("+CGNSSINFO:"):
            # Extraer parte de datos después del encabezado
            datos_gnss = linea.split(":", 1)[1].strip()
            
            # Dividir datos por comas
            campos = datos_gnss.split(",")
            
            # Verificar que haya al menos 9 campos (formato mínimo)
            if len(campos) >= 9 and campos[0] != "" and campos[2] != "" and campos[4] != "":
                # Extraer latitud, longitud y altitud
                latitud_str = campos[0].strip()
                direccion_lat = campos[1].strip()
                longitud_str = campos[2].strip()
                direccion_lon = campos[3].strip()
                altitud_str = campos[4].strip()
                
                # Verificar que los valores no estén vacíos
                if latitud_str and longitud_str and altitud_str:
                    # Convertir formato NMEA (GGMM.MMMMM) a decimal
                    try:
                        # Latitud: GGMM.MMMMM → GG + MM.MMMMM/60
                        grados_lat = float(latitud_str[0:2])
                        minutos_lat = float(latitud_str[2:])
                        latitud_decimal = grados_lat + (minutos_lat / 60.0)
                        
                        if direccion_lat == "S": # Sur es negativo
                            latitud_decimal = -latitud_decimal
                        
                        # Longitud: GGGMM.MMMMM → GGG + MM.MMMMM/60
                        grados_lon = float(longitud_str[0:3])
                        minutos_lon = float(longitud_str[3:])
                        longitud_decimal = grados_lon + (minutos_lon / 60.0)
                        
                        if direccion_lon == "W": # Oeste es negativo
                            longitud_decimal = -longitud_decimal
                        
                        # Altitud (ya en metros)
                        altitud_metros = float(altitud_str)
                        
                        return (latitud_decimal, longitud_decimal, altitud_metros)
                    
                    except ValueError:
                        return None # Error en conversión numérica
    
    return None # No se encontraron coordenadas válidas

# Obtiene fecha y hora actual en formato específico
def obtener_fecha_hora_actual():
    fecha_hora_actual = datetime.datetime.now() # Obtener fecha y hora del sistema
    
    # Formatear fecha: DD.MM.YYYY
    fecha_formateada = fecha_hora_actual.strftime("%d.%m.%Y")
    
    # Formatear hora: HH:MM:SS (24 horas)
    hora_formateada = fecha_hora_actual.strftime("%H:%M:%S")
    
    return f"{fecha_formateada} (date), {hora_formateada} (time)"

# BUCLE PRINCIPAL
try:
    # DETECCIÓN DE PUERTOS COM DISPONIBLES
    puertos_encontrados = list(serial.tools.list_ports.comports())
    
    # Mostrar lista de puertos COM encontrados
    if puertos_encontrados:
        for indice, puerto_info in enumerate(puertos_encontrados, 1):
            print(f"{indice}. {puerto_info.device} - {puerto_info.description}")
    else:
        print("No COM ports found")
    
    print() # Doble salto de línea
    
    # BUSCAR PUERTO ESPECÍFICO CON TEXTO "NMEA"
    puerto_nmea = buscar_puerto_nmea(puertos_encontrados, texto_busqueda_nmea)
    
    if puerto_nmea:
        # Mostrar puerto seleccionado automáticamente
        print(f"Selected: {puerto_nmea.device} - {puerto_nmea.description}\n")
        
        # INICIALIZACIÓN DE COMUNICACIÓN SERIE
        conexion_gnss = serial.Serial(puerto_nmea.device, velocidad_baudios, timeout = 1)
        
        # Esperar inicialización del puerto serie
        time.sleep(2)
        
        # Encender módulo GNSS
        respuesta_encendido = enviar_comando_at(conexion_gnss, "AT+CGNSSPWR=1", 1)
        
        # Esperar inicialización del módulo GNSS
        time.sleep(2)
        
        # BUCLE DE LECTURA PERIÓDICA INFINITO
        while True:
            # Solicitar información GNSS
            respuesta_gnss = enviar_comando_at(conexion_gnss, "AT+CGNSSINFO", 1)
            
            # Procesar respuesta
            coordenadas = procesar_respuesta_gnssinfo(respuesta_gnss)
            
            if coordenadas is None:
                # No se encontraron coordenadas válidas
                print("Coordinates: Connecting...")
            else:
                # Mostrar coordenadas encontradas con formato descriptivo
                latitud, longitud, altitud = coordenadas
                
                # Obtener fecha y hora actual del sistema
                fecha_hora_actual = obtener_fecha_hora_actual()
                
                print(f"Coordinates: {latitud:.6f} (latitude), {longitud:.6f} (longitude), {altitud:.1f} (altitude), {fecha_hora_actual}")
            
            # Esperar intervalo entre lecturas
            time.sleep(intervalo_lectura)
    else:
        # No se encontró puerto con texto "NMEA"
        print(f"No port found with '{texto_busqueda_nmea}' in description")
        
        if puertos_encontrados:
            # Intentar con el primer puerto disponible como fallback
            primer_puerto = puertos_encontrados[0]
            
            print(f"Trying: {primer_puerto.device} - {primer_puerto.description}\n")
            
            # INICIALIZACIÓN DE COMUNICACIÓN SERIE (FALLBACK)
            conexion_gnss = serial.Serial(primer_puerto.device, velocidad_baudios, timeout = 1)
            
            # Esperar inicialización del puerto serie
            time.sleep(2)
            
            # Encender módulo GNSS
            respuesta_encendido = enviar_comando_at(conexion_gnss, "AT+CGNSSPWR=1", 1)
            
            # Esperar inicialización del módulo GNSS
            time.sleep(2)
            
            # BUCLE DE LECTURA PERIÓDICA INFINITO
            while True:
                # Solicitar información GNSS
                respuesta_gnss = enviar_comando_at(conexion_gnss, "AT+CGNSSINFO", 1)
                
                # Procesar respuesta
                coordenadas = procesar_respuesta_gnssinfo(respuesta_gnss)
                
                if coordenadas is None:
                    # No se encontraron coordenadas válidas
                    print("Coordinates: Connecting...")
                else:
                    # Mostrar coordenadas encontradas con formato descriptivo
                    latitud, longitud, altitud = coordenadas
                    
                    # Obtener fecha y hora actual del sistema
                    fecha_hora_actual = obtener_fecha_hora_actual()
                    
                    print(f"Coordinates: {latitud:.6f} (latitude), {longitud:.6f} (longitude), {altitud:.1f} (altitude), {fecha_hora_actual}")
                
                # Esperar intervalo entre lecturas
                time.sleep(intervalo_lectura)

except serial.SerialException as error_serial:
    print(f"Serial error: {error_serial}") # Error en puerto serie

except KeyboardInterrupt:
    print("Stopped") # Programa detenido por usuario

except Exception as error_general:
    print(f"Error: {error_general}") # Error general no esperado

finally:
    # CERRAR CONEXIÓN SERIE SI ESTÁ ABIERTA
    try:
        if 'conexion_gnss' in locals() and conexion_gnss.is_open:
            conexion_gnss.close()
    except:
        pass # Ignorar errores al cerrar