#####
#####
##### Este script sirve para extraer los ids de física y buscarlos en el corpus para armar las tablas principales de datos
##### En sintesís, es el script que crea las tablas que luego se analizan.
#####

import pandas as pd
import numpy as np
import gzip
import json
import os
from itertools import islice
from datetime import datetime
from collections import defaultdict

# ==== Configuración general ====
path_tsv = '/Volumes/TOSHIBA EXT/datosTFM/resultados/resultados_finales.tsv'
path_gz_base = '../openalex-snapshot/data/works/'
output_dir = 'data/'
chunksize = int(1e6)
buffer_size = 25000  # Escribir cada vez que haya 25,000 filas en un buffer

# ==== Campos a extraer ====
campos_escalares = [
    'id', 'doi', 'doi_registration_agency', 'display_name', 'title',
    'publication_year', 'publication_date', 'language', 'language_id',
    'type', 'type_id', 'cited_by_count'
]

campos_vectoriales = [
    'open_access', 'authorships', 'concepts', 'topics',
    'keywords', 'abstract_inverted_index'
]

# ==== Buffers por década ====
buffers = defaultdict(list)

# ==== Función auxiliar: guarda y limpia buffer ====
def vaciar_buffer(decada):
    if not buffers[decada]:
        return
    df = pd.DataFrame(buffers[decada])
    output_path = os.path.join(output_dir, f'{decada}.csv')
    write_header = not os.path.exists(output_path)
    df.to_csv(output_path, sep='\t', index=False, mode='a', header=write_header)
    buffers[decada] = []  # limpiar buffer

# ==== Función para determinar década ====
def obtener_decada(year):
    try:
        year = int(year)
        if year < 1800: # Décadas previas a 1955 se van
            return 'before_1800'
        inicio = year - (year % 5)
        return f"[{inicio}, {inicio+5})"
    except:
        return 'invalid'

# ==== Función para extraer campos de JSON ====
def extraer_campos(dic):

    if dic["type"] != 'article':
        return None
    
    d = {}

    for campo in campos_escalares:
        d[campo] = dic.get(campo, None)

    if "open_access" in dic:
        d['is_open_access'] = dic["open_access"].get("is_oa", None)

    try:
        d["authors_id"] = [x["author"]["id"] for x in dic["authorships"]]
        d["affiliations"] = [[y["raw_affiliation_string"] for y in x["affiliations"]] for x in dic["authorships"]]
    except KeyError:
        d["authors_id"] = None
        d["affiliations"] = None
    
    # nuevos campos
    # referenciados
    try:
        d["referenced_works"] = [x for x in dic["referenced_works"]]
    except KeyError:
        pass
    # relacionados
    try:
        d["related_works"] = [x for x in dic["related_works"]]
    except KeyError:
        pass
    # url de citados
    try:
        d["cited_by_api_url"] = dic["cited_by_api_url"]
    except KeyError:
        pass
    # citados
    try:
        d["cited_by_count"] = dic["cited_by_count"]
    except KeyError:
        pass


    try:
        d["concepts_id"] = [x["id"] for x in dic["concepts"]]
        d["concept_name"] = [x["display_name"] for x in dic["concepts"]]
        d["concepts_scores"] = [x["score"] for x in dic["concepts"]]
    except KeyError:
        pass

    try:
        d["topics_id"] = [x["id"] for x in dic["topics"]]
        d["topics_scores"] = [x["score"] for x in dic["topics"]]
    except KeyError:
        pass

    try:
        d["keywords_id"] = [x["id"] for x in dic["keywords"]]
        d["keywords_name"] = [x["display_name"] for x in dic["keywords"]]
    except KeyError:
        pass

    d["abstract_inv_idx"] = str(dic.get("abstract_inverted_index")) if dic.get("abstract_inverted_index") else None
    return d

# ==== Función para leer JSONs por ID desde un .gz ====
def buscar_jsons_en_gz(path_gz, ids_objetivo):
    with gzip.open(path_gz, 'rt', encoding='utf-8') as archivo:
        for linea in archivo:
            try:
                obj = json.loads(linea)
                if obj.get("id") in ids_objetivo:
                    yield obj
            except json.JSONDecodeError:
                continue

# ==== Procesamiento principal ====
iterador = pd.read_csv(path_tsv, sep='\t', chunksize=chunksize)
start_chunk = 0
end_chunk = None

print(f"Start: {start_chunk}")
print(f"End: {end_chunk}")
print(f"Chunksize: {chunksize}")

for i, chunk in enumerate(islice(iterador, start_chunk, end_chunk)):
    print(f"Procesando chunk {start_chunk + i} - {datetime.now().strftime('%H:%M:%S')}")

    # Agrupar por file_path en este chunk
    for file_path, df_file in chunk.groupby("file_path"):
        ids_en_chunk = set(df_file["id"])
        path_gz = os.path.join(path_gz_base, file_path)

        if not os.path.exists(path_gz):
            print(f"Archivo no encontrado: {path_gz}")
            continue

        # Buscar los JSONs correspondientes
        for dic_json in buscar_jsons_en_gz(path_gz, ids_en_chunk):
            try:
                año = dic_json.get("publication_year")
                decada = obtener_decada(año)
                if decada == "invalid":
                    continue

                fila = extraer_campos(dic_json)

                if fila is None:
                    continue

                fila["decada"] = decada
                buffers[decada].append(fila)

                # Escribir si se llenó el buffer
                if len(buffers[decada]) >= buffer_size:
                    vaciar_buffer(decada)
            except Exception as e:
                print(f"Error procesando ID {dic_json.get('id')}: {e}")

# ==== Vaciar buffers restantes ====
for decada in buffers:
    vaciar_buffer(decada)

print("Procesamiento completo.")
