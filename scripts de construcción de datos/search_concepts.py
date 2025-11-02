#####
#####
##### Este script sirve para buscar los trabajos que poseen conceptos del campo de la física y almacenar los IDS en un archivo tsv.
##### En el texto a este script se le llama "Script que busca IDs de trabajos con conceptos de física"
#####
##### A la función guardar_ancestros_phys_, que sirve para buscar conceptos de física, en el texto se le refiere como script y se le denomina como "Script que busca conceptos".
#####
#####

import os
import gzip
import json
import pandas as pd
from itertools import islice
import time
from datetime import datetime



def guardar_ancestros_phys_(ruta_base):
    """
    Determina los conceptos que tienen como ancestro a Física.
    Aunque esta es una función, originalmente fue un script, que en el texto se le conoce como "Script que busca conceptos".
    
    Parámetros:
    -----------
    ruta_base : str
        Ruta a la carpeta principal que contiene subcarpetas con archivos .gz y que almacenan los JSON de los conceptos
    """
    id_physics = "https://openalex.org/C121332964"

    conceptos_encontrados = []

    for subcarpeta in os.listdir(ruta_base):
        ruta_sub = os.path.join(ruta_base, subcarpeta)
        
        if not os.path.isdir(ruta_sub):
            continue  # Nos aseguramos de que sea subcarpeta

        for archivo in os.listdir(ruta_sub):
            if archivo.endswith(".gz") and not os.path.basename(archivo).startswith("._"):
                ruta_archivo = os.path.join(ruta_sub, archivo)
                try:
                    with gzip.open(ruta_archivo, 'rt', encoding='utf-8', errors='ignore') as f:
                        for linea in f:
                            try:
                                # Aquí puede ir cualquier procesamiento o consulta sobre cada línea de datos de cada
                                # archivo
                                concepto = json.loads(linea)
                                ancestros = concepto.get("ancestors", [])

                                ids_ancestros = [a['id'] for a in ancestros if 'id' in a]
                                if id_physics in ids_ancestros:
                                    conceptos_encontrados.append(concepto['id'])


                            except json.JSONDecodeError as err_json:
                                print(f"  ⚠️ JSON inválido en {ruta_archivo}: {err_json}")
                except Exception as e:
                    pass

    return conceptos_encontrados


def generar_works_phys(ruta_base, physics_concepts, ultimo_archivo_path, ultima_linea):
    """
    Generador que recorre todas las subcarpetas dentro de una ruta base,
    abre cada archivo .gz y produce un yield por cada work que tenga al menos
    un concepto en la lista de conceptos de física.

    Parámetros:
    -----------
    ruta_base : str
        Ruta a la carpeta principal que contiene subcarpetas con archivos .gz

    physics_concepts : set[str]
        Conjunto de IDs de conceptos descendientes del concepto raíz de física

    Yields:
    -------
    tuple
        Una tupla con:
            - id del work (str)
            - fecha de publicación (str)
            - ruta relativa al archivo (str)
    """

    physics_concept_id = "https://openalex.org/C121332964"
    
    # Recorremos todas las subcarpetas dentro de la ruta base
    subcarpetas = os.listdir(ruta_base)
    # Comenzamos desde la última subcarpeta escaneada, que es proporcionada como argumento
    ultimo_folder = ultimo_archivo_path[:23]
    ultimo_archivo_gz = ultimo_archivo_path[24:]

    subcarpetas = subcarpetas[subcarpetas.index(ultimo_folder):]

    
    for subcarpeta in subcarpetas:

        es_primera_subcarpeta = True if subcarpeta == subcarpetas[0] else False

        ruta_sub = os.path.join(ruta_base, subcarpeta)

        # Ignoramos cualquier cosa que no sea una carpeta
        if not os.path.isdir(ruta_sub):
            continue
        

        # Definimos lista de archivos que están dentro de las carpetas updated_date
        archivos = os.listdir(ruta_sub)

        if es_primera_subcarpeta:
            archivos = archivos[archivos.index(ultimo_archivo_gz):]

        # Recorremos los archivos dentro de cada subcarpeta
        for archivo in archivos:
            # Solo procesamos archivos válidos .gz que no sean artefactos ocultos (._)
            if archivo.endswith(".gz") and not archivo.startswith("._"):
                ruta_archivo = os.path.join(ruta_sub, archivo)

                try:
                    # Abrimos el archivo comprimido en modo texto
                    with gzip.open(ruta_archivo, 'rt', encoding='utf-8', errors='ignore') as f:

                        lineas = islice(f, ultima_linea + 1, None) if es_primera_subcarpeta else f
                        # Leemos línea por línea (cada línea debería ser un JSON)
                        for n_linea, linea in enumerate(lineas, start=(ultima_linea + 1 if es_primera_subcarpeta else 0)):
                    
                            try:
                                # Convertimos la línea a un diccionario
                                work = json.loads(linea)

                                # Obtenemos la lista de conceptos asociados al work
                                work_concepts = work.get("concepts", [])

                                # Verificamos si alguno de esos conceptos pertenece a física
                                conceptos_coincidentes = [concept['id'] for concept in work_concepts if concept['id'] in physics_concepts]

                                if len(conceptos_coincidentes) > 0:
                                # Cambiamos a buscar específicamente el concepto de Física, de nivel 0
                                # if any(physics_concept_id == concept['id'] for concept in work_concepts):
                                    # Si sí, devolvemos una tupla con la información del work
                                    yield (
                                        n_linea,
                                        work.get("id"),
                                        work.get("publication_date"),
                                        f"{subcarpeta}/{archivo}",
                                        conceptos_coincidentes
                                    )

                            except json.JSONDecodeError as err_json:
                                # Si una línea tiene un JSON inválido, lo reportamos pero seguimos
                                print(f"  ⚠️ JSON inválido en {ruta_archivo}: {err_json}")

                except Exception as e:
                    # Si hay error al abrir el archivo, lo reportamos
                    print(f"✗ Error al abrir {ruta_archivo}: {e}")

# Tabla de archivo de resultados finales
# df_resultados = pd.read_csv('resultados/resultados_finales.tsv', sep='\t')

# # Lista de los nombres de las carpetas que ya han sido escaneadas
# paths_done = (df_resultados
#               .reset_index()["file_path"]
#               # Aplicamos slice para extraer SOLO el nombre de la carpeta que fue escaneada y no toda la ruta al archivo .gz
#               .apply(lambda x: x[:23]).copy())

# # Lista de ids de los works que ya se tienen registrados en los resultados
# ids_done = (df_resultados['id'].unique())

# # Lista de carpetas que hay que saltarse porque ya fueron escaneadas
# folder_skips = paths_done.unique().tolist()

# Último folder en haber sido escaneado. Esto le sirve al generador que escanea los works, para saber desde qué folder empezar
# ultimo_folder = pd.read_csv('/Volumes/TOSHIBA EXT/datosTFM/resultados/resultados_finales.tsv', sep='\t').iloc[-1].tolist()[2]
ultimo_folder = 'updated_date=2025-03-31/part_001.gz'

# Lista de todos los directorios dentro de la carpeta de works.
lista_folders = os.listdir("openalex-snapshot/data/works")


# Control de escaneo
escanear = True
if escanear:
    # Mostrar hora de inicio
    print(f"Iniciando escaneo\t{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}.")
    lista_ancestros = guardar_ancestros_phys_("openalex-snapshot/data/concepts")

    # Agregar Physics como ancestro general
    lista_ancestros.append("https://openalex.org/C121332964")
    ultima_linea = 198435

    a = 0
    b = 2_000_000
    tops = b-a
    print(f"desde {a} hasta {b}")
    print(f"Buscando {tops} registros")
    counter = 0
    

    for tupla in islice(generar_works_phys("openalex-snapshot/data/works", lista_ancestros, ultimo_folder, ultima_linea), a, b):
        
        # Contador para mostrar el avance del ciclo
        usar_counter = True
        if usar_counter:
            counter += 1
            if (counter % (tops // 10) == 0) | (counter % (tops // 20) == 0):
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"{round(counter/tops * 100, 0)}%\t{timestamp}")

        with open("resultados/resultados_finales.tsv", "a") as file:
            n_linea = tupla[0]
            # El último valor de la tupla es una lista por lo que lo excluimos de los escalares
            escalares = tupla[1:-1]
            # El último valor de la tupla es la lista de conceptos
            lista_conceptos = tupla[-1]
            # Escribimos la fila de datos, convirtiendo la lista de conceptos a string
            linea = "\t".join(escalares) + "\t" + str(lista_conceptos)
            # Mostramos la última línea y folder
            if counter == b:
                print("última línea:", n_linea, sep="\t")
                print("último folder:", escalares[2])

            file.write(f"{linea}\n")

    print("DONE")