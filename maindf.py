import pandas as pd

ARCHIVO = "datos_df/nacweb22_0.csv"
ANO = 2022

df = pd.read_csv(ARCHIVO)

# Busca las columnas de sexo y tipo de parto aunque tengan otro nombre exacto
col_sexo = [c for c in df.columns if "sexo" in c.lower()]
col_parto = [c for c in df.columns if "parto" in c.lower()]


def unificar(df, columnas_a_quitar):
    """Quita columnas y suma 'cuenta' de las filas que quedan con
    todas las demás características iguales."""
    if not columnas_a_quitar:
        return df
    claves = [c for c in df.columns if c not in columnas_a_quitar + ["cuenta"]]
    return df.groupby(claves, as_index=False, dropna=False)["cuenta"].sum()


# 1) Unificar filas que solo difieren en el sexo del bebé
df = unificar(df, col_sexo)

# 2) Unificar filas que solo difieren en el tipo de parto
df = unificar(df, col_parto)

# 3) Columna de año (la crea si no existe, o la completa con 2022)
df["año"] = ANO

columnas = ["codigo_prov", "año", "edad_madre", "tiempo_gestacion",
            "nivel_instruccion", "peso_al_nacer", "cuenta"]
df = df[[c for c in columnas if c in df.columns]]

print(df.head())
print(df.shape)
print("Total de nacimientos:", df["cuenta"].sum())

# df.to_csv("nacimientos2022_limpio.csv", index=False)



ARCHIVO = "datos_df/nacweb10.csv"
ANO = 2010

# El archivo de 2010 viene en codificación latin-1 (no UTF-8)
df2 = pd.read_csv(ARCHIVO, encoding="latin-1")

# Renombrar columnas para que queden igual que en 2022
df2 = df2.rename(columns={
    "PROVRES": "codigo_prov",
    "TIPPARTO": "tipo_parto",
    "SEXO": "sexo",
    "IMEDAD": "edad_madre",
    "ITIEMGEST": "tiempo_gestacion",
    "IMINSTRUC": "nivel_instruccion",
    "IPESONAC": "peso_al_nacer",
    "CUENTA": "cuenta",
})


def unificar(df2, columna_a_quitar):
    """Quita una columna y suma 'cuenta' de las filas que quedan con
    todas las demás características iguales."""
    claves = [c for c in df2.columns if c not in (columna_a_quitar, "cuenta")]
    return df2.groupby(claves, as_index=False, dropna=False)["cuenta"].sum()


# 1) Unificar filas que solo difieren en el sexo del bebé
df2 = unificar(df2, "sexo")

# 2) Unificar filas que solo difieren en el tipo de parto
df2 = unificar(df2, "tipo_parto")

# 3) Columna de año
df2["año"] = ANO

# Mismo orden de columnas que el DataFrame de 2022
df2 = df2[["codigo_prov", "año", "edad_madre", "tiempo_gestacion",
         "nivel_instruccion", "peso_al_nacer", "cuenta"]]
df2 = df2.sort_values(["codigo_prov", "edad_madre", "tiempo_gestacion",
                     "nivel_instruccion", "peso_al_nacer"], ignore_index=True)

print(df2.head())
print(df2.shape)
print("Total de nacimientos:", df2["cuenta"].sum())

# df.to_csv("nacimientos2010_limpio.csv", index=False)

df_nac = pd.concat([df, df2], ignore_index=True)


# Eliminar nacimientos con código de provincia 98 y 99 (otro país / sin especificar)
df_nac = df_nac[~df_nac["codigo_prov"].isin([98, 99])].reset_index(drop=True)

print(df_nac.shape)
print("Total de nacimientos:", df_nac["cuenta"].sum())
print(sorted(df_nac["codigo_prov"].unique()))

df_nac.to_csv(r"dfs/Nacidos.csv", index=False, encoding="utf-8-sig", sep=";")

# %% 
import csv
import re
import pandas as pd

ARCHIVO = "datos_df/censo2022 - Output.csv"


def a_numero(texto):
    """Convierte '   8 381' -> 8381 y '-' -> 0."""
    texto = texto.replace(" ", "").replace("\xa0", "").strip()
    return 0 if texto in ("", "-") else int(texto)


registros = []
codigo_provincia = None
cobertura = None
sexos = None

with open(ARCHIVO, encoding="utf-8") as f:
    for fila in csv.reader(f):
        fila += [""] * (6 - len(fila))
        col1, col2 = fila[1].strip(), fila[2].strip()

        # Nueva provincia: ",AREA # 02,Caba,,,"
        m = re.match(r"AREA\s*#\s*(\d+)", col1)
        if m:
            codigo_provincia = int(m.group(1))
            cobertura = None
            continue

        # El bloque RESUMEN (total país) no se incluye
        if col1 == "RESUMEN":
            codigo_provincia = None
            continue

        # Encabezado de un bloque de cobertura de salud
        if col1 and col1 != "Cobertura de salud" and fila[3].strip():
            cobertura = None if col1 == "Total" else col1  # se omite el bloque "Total"
            sexos = [s.strip() for s in fila[3:5]]  # Mujer/Femenino, Varón/Masculino
            continue

        # Filas de datos: edad en la columna 2 (se omite la fila " Total")
        if codigo_provincia and cobertura and col2.isdigit():
            for sexo, valor in zip(sexos, fila[3:5]):
                registros.append({
                    "cobertura_salud": cobertura,
                    "edad": int(col2),
                    "sexo": sexo,
                    "cantidad": a_numero(valor),
                    "codigo_prov": codigo_provincia,
                    "año": 2022,
                })

df = pd.DataFrame(registros)

print(df.head())
print(df.shape)
print(df.groupby("codigo_prov")["cantidad"].sum())

# df.to_csv("censo2022_limpio.csv", index=False)


ARCHIVO = "datos_df/censo2010 - Output.csv"

# Unificar las categorías de 2010 con las de 2022
MAPEO_COBERTURA = {
    "Obra social (incluye PAMI)": "Obra social o prepaga (incluye PAMI)",
    "Prepaga a través de obra social": "Obra social o prepaga (incluye PAMI)",
    "Prepaga sólo por contratación voluntaria": "Obra social o prepaga (incluye PAMI)",
    "Programas o planes estatales de salud": "Programas o planes estatales de salud",
    "No tiene obra social, prepaga o plan estatal": "No tiene obra social, prepaga ni plan estatal",
}

# Unificar también los nombres de sexo con los de 2022
MAPEO_SEXO = {
    "Mujer": "Mujer/Femenino",
    "Varón": "Varón/Masculino",
}


def a_numero(texto):
    """Convierte '   8 381' -> 8381 y '-' -> 0."""
    texto = texto.replace(" ", "").replace("\xa0", "").strip()
    return 0 if texto in ("", "-") else int(texto)


registros = []
codigo_provincia = None
cobertura = None
sexos = None

with open(ARCHIVO, encoding="utf-8") as f:
    for fila in csv.reader(f):
        fila += [""] * (6 - len(fila))
        col1, col2 = fila[1].strip(), fila[2].strip()

        # Nueva provincia: ",AREA # 02,Ciudad Autónoma de Buenos Aires,,,"
        m = re.match(r"AREA\s*#\s*(\d+)", col1)
        if m:
            codigo_provincia = int(m.group(1))
            cobertura = None
            continue

        # El bloque RESUMEN (total país) no se incluye
        if col1 == "RESUMEN":
            codigo_provincia = None
            continue

        # Encabezado de un bloque de cobertura de salud
        if col1 and col1 != "Cobertura de salud" and fila[3].strip():
            cobertura = None if col1 == "Total" else col1  # se omite el bloque "Total"
            sexos = [s.strip() for s in fila[3:5]]  # en 2010: Varón, Mujer
            continue

        # Filas de datos: edad en la columna 2 (se omite la fila " Total")
        if codigo_provincia and cobertura and col2.isdigit():
            for sexo, valor in zip(sexos, fila[3:5]):
                registros.append({
                    "cobertura_salud": MAPEO_COBERTURA[cobertura],
                    "edad": int(col2),
                    "sexo": MAPEO_SEXO[sexo],
                    "cantidad": a_numero(valor),
                    "codigo_prov": codigo_provincia,
                    "año": 2010,
                })

# Sumar las tres categorías fusionadas en una sola fila
df2 = (
    pd.DataFrame(registros)
    .groupby(["cobertura_salud", "edad", "sexo", "codigo_prov", "año"],
             as_index=False, sort=False)["cantidad"]
    .sum()
)
df2 = df2[["cobertura_salud", "edad", "sexo", "cantidad", "codigo_prov", "año"]]

print(df.head())
print(df.shape)
print(df["cobertura_salud"].unique())
df_total = pd.concat([df, df2], ignore_index=True)
# df.to_csv("censo2010_limpio.csv", index=False)


df_total.to_csv("dfs/Censos.csv", index=False, encoding="utf-8-sig", sep=";")
# %%
import pandas as pd

ARCHIVO = "datos_df/ESTABLECIMIENTOS - Exportar Hoja de Trabajo.csv"

df_est = pd.read_csv(ARCHIVO)

# Unificar establecimientos con el mismo domicilio en la misma localidad
df_est = df_est.drop_duplicates(["provincia_id", "localidad_id", "domicilio"])


# Quedarse con las columnas pedidas y renombrar provincia_id para que coincida con los otros DataFrames
df_est = df_est[["establecimiento_id", "provincia_id", "departamento_id",
                 "origen_financiamiento", "tipologia_id"]]
df_est = df_est.rename(columns={"provincia_id": "codigo_prov"})

print(df_est.head())
print(df_est.shape)

df_est.to_csv("dfs\Establecimientos.csv", index=False, encoding="utf-8-sig", sep=";")

# %%
import pandas as pd

df_tip = pd.read_csv("datos_df/tipologia_tabla.csv")

df_tip = df_tip[["tipologia_id", "tipologia_sigla", "tiene_intensivo"]]

print(df_tip)

df_tip.to_csv("dfs/Tipologia.csv", index=False, encoding="utf-8-sig", sep=";")

# %%

import pandas as pd

ARCHIVO = "datos_df/ESTABLECIMIENTOS - Exportar Hoja de Trabajo.csv"

df_depto = pd.read_csv(ARCHIVO)

df_depto = df_depto[["provincia_id", "departamento_id", "departamento_nombre"]].rename(
    columns={"provincia_id": "codigo_prov"}
)

# Quitar espacios sobrantes en los nombres (ej. "CERRILLOS ")
df_depto["departamento_nombre"] = df_depto["departamento_nombre"].str.strip()

# Una fila por departamento
df_depto = (df_depto.drop_duplicates(["codigo_prov", "departamento_id"])
            .sort_values(["codigo_prov", "departamento_id"], ignore_index=True))

print(df_depto)
print(df_depto.shape)

df_depto.to_csv("dfs/Departamento.csv", index=False, encoding="utf-8-sig", sep=";")

# %%
import pandas as pd

ARCHIVO = "datos_df/Listado_de_Provincias.csv"

# El CSV está separado por ";" y tiene BOM, por eso utf-8-sig
df_prov = pd.read_csv(ARCHIVO, sep=";", encoding="utf-8-sig")

df_prov = df_prov[["Código UTA 2020", "Nombre"]].rename(
    columns={"Código UTA 2020": "codigo_prov", "Nombre": "provincia"}
)

df_prov["codigo_prov"] = df_prov["codigo_prov"].astype(int)

df_prov = df_prov.sort_values("codigo_prov", ignore_index=True)

print(df_prov)

df_prov.to_csv("dfs/Provincia.csv", index=False, encoding="utf-8-sig", sep=";")
