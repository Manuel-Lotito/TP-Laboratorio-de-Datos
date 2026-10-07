# %%
"""
Grupo La spyder army

Integrantes:
- Juan Cruz Mosca Melon Carballo
- Manuel Santiago Lotito
- Ivan Ciocan

El codigo de este archivo es el que realiza la limpieza de datos de las tablas
originales y crea las tablas modelo para su uso posterior.
"""
# %%

import pandas as pd

#%%===========================================================================
# NACIDOS (2022 y 2010)
#=============================================================================


def leer_nacimientos(archivo, año, encoding="utf-8"):
    
    # Se lee el archivo csv en la ruta ingresada
    df = pd.read_csv(archivo, encoding=encoding)
    
    # Se renombran las columnas para que coincidan con el modelo relacional
    df = df.rename(columns={
        "PROVRES": "codigo_prov",
        "TIPPARTO": "tipo_parto",
        "SEXO": "sexo",
        "IMEDAD": "edad_madre",
        "ITIEMGEST": "tiempo_gestacion",
        "IMINSTRUC": "nivel_instruccion",
        "IPESONAC": "peso_al_nacer",
        "CUENTA": "cuenta",
    })
    
    # Unificar las filas que solo difieren en sexo y tipo de parto:
    # recorremos las filas y vamos sumando "cuenta" en un diccionario cuya clave
    # son todas las demás características
    totales = {}
    
    for e in range(len(df)):
        clave = (int(df.iloc[e]["codigo_prov"]), df.iloc[e]["edad_madre"], 
                 df.iloc[e]["tiempo_gestacion"], df.iloc[e]["nivel_instruccion"], 
                 df.iloc[e]["peso_al_nacer"])
        
        if clave in totales:
            totales[clave] += df.iloc[e]["cuenta"]
        else:
            totales[clave] = df.iloc[e]["cuenta"]
    
    registros = []
    for clave, cuenta in totales.items():
        registros.append({"codigo_prov": clave[0],
                          "año": año,
                          "edad_madre": clave[1],
                          "tiempo_gestacion": clave[2],
                          "nivel_instruccion": clave[3],
                          "peso_al_nacer": clave[4],
                          "cuenta": cuenta})
    
    df = pd.DataFrame(data = registros)
    
    return df

df = leer_nacimientos("TablasOriginalales/nacweb22_0.csv", 2022)

print(df.head())
print(df.shape)
print("Total de nacimientos 2022:", df["cuenta"].sum())

df2 = leer_nacimientos("TablasOriginalales/nacweb10.csv", 2010, encoding="latin-1")

print(df2.head())
print(df2.shape)
print("Total de nacimientos 2010:", df2["cuenta"].sum())

df_nac = pd.concat([df, df2])

# Eliminar nacimientos con código de provincia 98 y 99 (otro país / sin especificar)
df_nac = df_nac[df_nac["codigo_prov"] != 98]
df_nac = df_nac[df_nac["codigo_prov"] != 99]

print(df_nac.shape)
print("Total de nacimientos:", df_nac["cuenta"].sum())
print(df_nac["codigo_prov"].unique())

df_nac.to_csv("TablasModelo/Nacidos.csv", index=False, encoding="utf-8-sig", sep=";")


#%%===========================================================================
# CENSOS (2022 y 2010)
#=============================================================================

def a_numero(texto):
    """
    Funcion auxiliar que se encarga de sacar el espacio entre los numeros para
    que se convertir en un entero (8 321 --> 8321)
    """
    texto = texto.replace(" ", "").replace("\xa0", "")
    if texto == "" or texto == "-":
        return 0
    return int(texto)


def leer_censo(archivo, anio, mapeo_cobertura, mapeo_sexo):
    """
    Esta funcion lee el archivo del censo, que esta en un formato no muy agradable,
    y devuelve un dataframe con el formato necesario
    """

    # El archivo no es una tabla común: se lee todo como texto, en 7 columnas
    crudo = pd.read_csv(archivo, header=None, names=[0, 1, 2, 3, 4, 5, 6],
                        dtype=str, keep_default_na=False)

    totales = {}
    codigo_provincia = None
    cobertura = None
    sexos = None

    for fila in crudo.itertuples(index=False):
        col1 = fila[1].strip()
        col2 = fila[2].strip()

        # Nueva provincia: "AREA # 02"
        if col1.startswith("AREA"):
            codigo_provincia = int(col1.split("#")[1])
            cobertura = None

        # El bloque RESUMEN (total país) no se incluye
        elif col1 == "RESUMEN":
            codigo_provincia = None

        # Encabezado de un bloque de cobertura de salud (se omite el bloque "Total")
        elif col1 != "" and col1 != "Cobertura de salud" and fila[3].strip() != "":
            if col1 == "Total":
                cobertura = None
            else:
                cobertura = mapeo_cobertura[col1]
            sexos = [fila[3].strip(), fila[4].strip()]

        # Filas de datos: edad en la columna 2 (se omite la fila "Total")
        elif codigo_provincia is not None and cobertura is not None and col2.isdigit():
            for i in [0, 1]:
                clave = (cobertura, int(col2), mapeo_sexo[sexos[i]], codigo_provincia)
                valor = a_numero(fila[3 + i])
                # Se suma porque en 2010 hay tres categorías que se fusionan en una
                if clave in totales:
                    totales[clave] = totales[clave] + valor
                else:
                    totales[clave] = valor

    registros = []
    for clave, cantidad in totales.items():
        registros.append({"cobertura_salud": clave[0],
                          "edad": clave[1],
                          "sexo": clave[2],
                          "cantidad": cantidad,
                          "codigo_prov": clave[3],
                          "año": anio})

    return pd.DataFrame(data = registros)


# 2022: las categorías ya están como queremos
cobertura_2022 = {
    "Obra social o prepaga (incluye PAMI)": "Obra social o prepaga (incluye PAMI)",
    "Programas o planes estatales de salud": "Programas o planes estatales de salud",
    "No tiene obra social, prepaga ni plan estatal": "No tiene obra social, prepaga ni plan estatal",
}
sexo_2022 = {"Mujer/Femenino": "Mujer/Femenino", "Varón/Masculino": "Varón/Masculino"}

df = leer_censo("TablasOriginalales/censo2022 - Output.csv", 2022, cobertura_2022, sexo_2022)

# 2010: se unifican las categorías y los nombres de sexo con los de 2022
cobertura_2010 = {
    "Obra social (incluye PAMI)": "Obra social o prepaga (incluye PAMI)",
    "Prepaga a través de obra social": "Obra social o prepaga (incluye PAMI)",
    "Prepaga sólo por contratación voluntaria": "Obra social o prepaga (incluye PAMI)",
    "Programas o planes estatales de salud": "Programas o planes estatales de salud",
    "No tiene obra social, prepaga o plan estatal": "No tiene obra social, prepaga ni plan estatal",
}
sexo_2010 = {"Mujer": "Mujer/Femenino", "Varón": "Varón/Masculino"}

df2 = leer_censo("TablasOriginalales/censo2010 - Output.csv", 2010, cobertura_2010, sexo_2010)

print(df.head())
print(df.shape, "Total 2022:", df["cantidad"].sum())
print(df2.shape, "Total 2010:", df2["cantidad"].sum())
print(df2["cobertura_salud"].unique())

df_total = pd.concat([df, df2])

df_total.to_csv("TablasModelo/Censos.csv", index=False, encoding="utf-8-sig", sep=";")


#%%===========================================================================
# ESTABLECIMIENTOS
#=============================================================================

ARCHIVO = "TablasOriginalales/ESTABLECIMIENTOS.csv"

df_est = pd.read_csv(ARCHIVO)

# Domicilios genéricos: no identifican un lugar, así que no se unifican
genericos = ["CALLE PUBLICA", "CALLE PUBLICA S/N", "CALLE PUBLICA S/N°", "CALLE PUBLICA S/Nº",
             "CALLE PÚBLICA S/N", "Calle Pública S/N", "Calle Pública s/n", "PUBLICA S/N°",
             "ZONA RURAL"]

es_generico = df_est["domicilio"].isin(genericos)

# Unificar establecimientos con el mismo domicilio en la misma localidad (menos los genéricos)
no_genericos = df_est[~es_generico].drop_duplicates(subset=["provincia_id", "localidad_id", "domicilio"])

df_est = pd.concat([no_genericos, df_est[es_generico]])

# Indicar si el establecimiento cuenta con terapia intensiva
df_est["tiene_intensivo"] = "no"

df_est.loc[df_est["tipologia_nombre"] == "Alto riesgo con terapia intensiva",
           "tiene_intensivo"] = "si"
df_est.loc[df_est["tipologia_nombre"] == "Alto riesgo con terapia intensiva especializada",
           "tiene_intensivo"] = "si"

# Quedarse con las columnas pedidas y renombrar provincia_id para que coincida con los otros DataFrames
df_est = df_est[["establecimiento_id", "provincia_id", "departamento_id",
                 "origen_financiamiento", "tiene_intensivo"]]
df_est = df_est.rename(columns={"provincia_id": "codigo_prov"})

print(df_est.head())
print(df_est.shape)

df_est.to_csv("TablasModelo/Establecimientos.csv", index=False, encoding="utf-8-sig", sep=";")

#%%===========================================================================
# DEPARTAMENTO
#=============================================================================

ARCHIVO = "TablasOriginalales/ESTABLECIMIENTOS.csv"

df_depto = pd.read_csv(ARCHIVO)

df_depto = df_depto[["provincia_id", "departamento_id", "departamento_nombre"]]
df_depto = df_depto.rename(columns={"provincia_id": "codigo_prov"})

# Quitar espacios sobrantes en los nombres
df_depto["departamento_nombre"] = [nombre.strip() for nombre in df_depto["departamento_nombre"]]

# Una fila por departamento
df_depto = df_depto.drop_duplicates(subset=["codigo_prov", "departamento_id"])
df_depto = df_depto.sort_values(by=["codigo_prov", "departamento_id"])

print(df_depto)
print(df_depto.shape)

df_depto.to_csv("TablasModelo/Departamento.csv", index=False, encoding="utf-8-sig", sep=";")


#%%===========================================================================
# PROVINCIA
#=============================================================================

ARCHIVO = "TablasOriginalales/Listado_de_Provincias.csv"

# El CSV está separado por ";" y tiene BOM, por eso utf-8-sig
df_prov = pd.read_csv(ARCHIVO, sep=";", encoding="utf-8-sig")

df_prov = df_prov[["Código UTA 2020", "Nombre"]]
df_prov = df_prov.rename(columns={"Código UTA 2020": "codigo_prov", "Nombre": "provincia"})

df_prov["codigo_prov"] = [int(codigo) for codigo in df_prov["codigo_prov"]]

df_prov = df_prov.sort_values(by="codigo_prov")

print(df_prov)

df_prov.to_csv("TablasModelo/Provincia.csv", index=False, encoding="utf-8-sig", sep=";")
