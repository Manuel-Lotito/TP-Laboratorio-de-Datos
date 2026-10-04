# -*- coding: utf-8 -*-
"""
Created on Sat Oct  3 15:39:29 2026

@author: ADM
"""
import pandas as pd
import numpy as np 
import duckdb as dd
import matplotlib.pyplot as plt


carpeta = "dfs/"

censos            = pd.read_csv(carpeta + "Censos.csv",            sep=";", encoding="utf-8-sig")
departamento      = pd.read_csv(carpeta + "Departamento.csv",      sep=";", encoding="utf-8-sig")
establecimientos  = pd.read_csv(carpeta + "Establecimientos.csv",  sep=";", encoding="utf-8-sig")
nacidos           = pd.read_csv(carpeta + "Nacidos.csv",           sep=";", encoding="utf-8-sig")
provincia         = pd.read_csv(carpeta + "Provincia.csv",         sep=";", encoding="utf-8-sig")
tipologia         = pd.read_csv(carpeta + "Tipologia.csv",         sep=";", encoding="utf-8-sig")

# %%

##ejercicio 1 



# i) Cobertura de salud
#    Para cada provincia, cantidad de habitantes con y sin cobertura de salud,
#    desagregada por grupo etario, para los años 2010 y 2022.


# Paso 1: a cada fila del censo le asignamos su grupo etario (de 5 en 5 años)
#         y si la persona tiene o no cobertura de salud.
#         (Se considera "con cobertura" a obra social, prepaga o plan estatal)

consultaSQL = """
               SELECT codigo_prov,
                      "año",
                      (edad // 5) * 5 AS edad_desde,
                      CASE WHEN cobertura_salud = 'No tiene obra social, prepaga ni plan estatal'
                           THEN 'SIN COBERTURA'
                           ELSE 'CON COBERTURA'
                      END AS cobertura,
                      cantidad
               FROM censos;
              """

censosGrupo = dd.sql(consultaSQL).df()


# Paso 2: sumamos la cantidad de habitantes por provincia y grupo etario,
#         separando en columnas cada combinación de año y cobertura.

consultaSQL = """
               SELECT codigo_prov,
                      edad_desde,
                      SUM(CASE WHEN "año" = 2010 AND cobertura = 'CON COBERTURA'
                               THEN cantidad ELSE 0 END) AS con_2010,
                      SUM(CASE WHEN "año" = 2010 AND cobertura = 'SIN COBERTURA'
                               THEN cantidad ELSE 0 END) AS sin_2010,
                      SUM(CASE WHEN "año" = 2022 AND cobertura = 'CON COBERTURA'
                               THEN cantidad ELSE 0 END) AS con_2022,
                      SUM(CASE WHEN "año" = 2022 AND cobertura = 'SIN COBERTURA'
                               THEN cantidad ELSE 0 END) AS sin_2022
               FROM censosGrupo
               GROUP BY codigo_prov, edad_desde;
              """

coberturaPorGrupo = dd.sql(consultaSQL).df()


# Paso 3: vinculamos con la tabla provincia (INNER JOIN) para obtener el nombre
#         y armamos el texto del grupo etario ("0 a 4", "5 a 9", ...).
#         (CAST a BIGINT para que las cantidades queden como enteros y no decimales)

consultaSQL = """
               SELECT p.provincia AS "Provincia",
                      c.edad_desde || ' a ' || c.edad_desde + 4 AS "Grupo etario",
                      c.con_2010  AS "Habitantes con cobertura en 2010",
                      c.sin_2010  AS "Habitantes sin cobertura en 2010",
                      c.con_2022  AS "Habitantes con cobertura en 2022",
                      c.sin_2022  AS "Habitantes sin cobertura en 2022"
               FROM coberturaPorGrupo AS c
               INNER JOIN provincia AS p
               ON c.codigo_prov = p.codigo_prov
               ORDER BY p.provincia ASC, c.edad_desde ASC;
              """

reporteCobertura = dd.sql(consultaSQL).df()

print(reporteCobertura)

# reporteCobertura.to_csv("reporte_cobertura_salud.csv", index=False, encoding="utf-8-sig", sep=";")
# %%

##ejercicio 2

# Paso 1: establecimientos cuya tipología tiene terapia intensiva,
#         clasificados en ESTATAL o PRIVADO

consultaSQL = """
               SELECT e.codigo_prov,
                      CASE WHEN e.origen_financiamiento IN ('Provincial', 'Municipal', 'Nacional',
                                                            'FFAA/Seguridad', 'Universitario público',
                                                            'Servicio Penitenciario Provincial',
                                                            'Servicio Penitenciario Federal')
                           THEN 'ESTATAL'
                           ELSE 'PRIVADO'
                      END AS financiamiento
               FROM establecimientos AS e
               INNER JOIN tipologia AS t
               ON e.tipologia_id = t.tipologia_id
               WHERE t.tiene_intensivo = 'Si';
              """

establecimientosTerapia = dd.sql(consultaSQL).df()


# Paso 2: cantidad por provincia y tipo de financiamiento

consultaSQL = """
               SELECT p.provincia AS "Provincia",
                      SUM(CASE WHEN e.financiamiento = 'ESTATAL' THEN 1 ELSE 0 END)  
                           AS "Establecimientos estatales",
                      SUM(CASE WHEN e.financiamiento = 'PRIVADO' THEN 1 ELSE 0 END) 
                           AS "Establecimientos privados" 
               FROM establecimientosTerapia AS e
               INNER JOIN provincia AS p
               ON e.codigo_prov = p.codigo_prov
               GROUP BY p.provincia
               ORDER BY p.provincia ASC;
              """

reporteTerapia = dd.sql(consultaSQL).df()

print(reporteTerapia)
# %%

##ejercicio 3


# Paso 1: por provincia y grupo de edad de la madre, total de nacidos y
#         nacidos con bajo peso, separados por año

consultaSQL = """
               SELECT codigo_prov,
                      edad_madre,
                      SUM(CASE WHEN "año" = 2010 THEN cuenta ELSE 0 END) AS nacidos_2010,
                      SUM(CASE WHEN "año" = 2010 AND peso_al_nacer = '1.Menos de 2500 gramos'
                               THEN cuenta ELSE 0 END) AS bajo_peso_2010,
                      SUM(CASE WHEN "año" = 2022 THEN cuenta ELSE 0 END) AS nacidos_2022,
                      SUM(CASE WHEN "año" = 2022 AND peso_al_nacer = '1.Menos de 2500 gramos'
                               THEN cuenta ELSE 0 END) AS bajo_peso_2022
               FROM nacidos
               GROUP BY codigo_prov, edad_madre;
              """

nacidosPorGrupo = dd.sql(consultaSQL).df()


# Paso 2: porcentaje de bajo peso, nombre de la provincia y orden pedido

consultaSQL = """
               SELECT p.provincia AS "Provincia",
                      n.edad_madre AS "Grupo de edad de la madre",
                      n.nacidos_2010 AS "Nacidos vivos en 2010",
                      CASE WHEN n.nacidos_2010 = 0 THEN NULL
                           ELSE n.bajo_peso_2010 * 100.0 / n.nacidos_2010
                      END AS "% bajo peso en 2010",
                      n.nacidos_2022 AS "Nacidos vivos en 2022",
                      CASE WHEN n.nacidos_2022 = 0 THEN NULL
                           ELSE n.bajo_peso_2022 * 100.0 / n.nacidos_2022
                      END AS "% bajo peso en 2022"
               FROM nacidosPorGrupo AS n
               INNER JOIN provincia AS p
               ON n.codigo_prov = p.codigo_prov
               ORDER BY p.provincia ASC, n.edad_madre ASC;
              """

reporteNacimientos = dd.sql(consultaSQL).df()

print(reporteNacimientos)
# %%

##ejercicio 4
# Paso 1: mujeres del censo 2022 con el mismo grupo etario que la tabla Nacidos

consultaSQL = """
               SELECT codigo_prov,
                      CASE WHEN edad >= 10 AND edad <= 14 THEN '1.Menor de 15'
                           WHEN edad >= 15 AND edad <= 19 THEN '2.15 a 19'
                           WHEN edad >= 20 AND edad <= 24 THEN '3.20 a 24'
                           WHEN edad >= 25 AND edad <= 29 THEN '4.25 a 29'
                           WHEN edad >= 30 AND edad <= 34 THEN '5.30 a 34'
                           WHEN edad >= 35 AND edad <= 39 THEN '6.35 a 39'
                           WHEN edad >= 40 AND edad <= 44 THEN '7.40 a 44'
                           WHEN edad >= 45 AND edad <= 49 THEN '8.De 45 y más'
                      END AS grupo_etario,
                      cantidad
               FROM censos
               WHERE "año" = 2022
                 AND sexo = 'Mujer/Femenino'
                 AND edad >= 10 AND edad <= 49;
              """

mujeresGrupo = dd.sql(consultaSQL).df()


# Paso 2: cantidad de mujeres por provincia y grupo etario

consultaSQL = """
               SELECT codigo_prov, grupo_etario, SUM(cantidad) AS mujeres
               FROM mujeresGrupo
               GROUP BY codigo_prov, grupo_etario;
              """

mujeres2022 = dd.sql(consultaSQL).df()


# Paso 3: nacimientos 2022 por provincia y grupo de edad de la madre

consultaSQL = """
               SELECT codigo_prov, edad_madre AS grupo_etario, SUM(cuenta) AS nacimientos
               FROM nacidos
               WHERE "año" = 2022
                 AND edad_madre != '9.Sin especificar'
               GROUP BY codigo_prov, edad_madre;
              """

nacimientos2022 = dd.sql(consultaSQL).df()


# Paso 4: tasa de fecundidad cada 1000 mujeres

consultaSQL = """
               SELECT p.provincia AS "Provincia",
                      m.grupo_etario AS "Grupo etario",
                      n.nacimientos * 1000.0 / m.mujeres AS "Tasa de fecundidad (por 1000 mujeres)"
               FROM nacimientos2022 AS n
               INNER JOIN mujeres2022 AS m
               ON n.codigo_prov = m.codigo_prov AND n.grupo_etario = m.grupo_etario
               INNER JOIN provincia AS p
               ON n.codigo_prov = p.codigo_prov
               ORDER BY p.provincia ASC, m.grupo_etario ASC;
              """

reporteFecundidad = dd.sql(consultaSQL).df()

print(reporteFecundidad)

# %%

##ejercicio 5

# Paso 1: por provincia, total de nacimientos y nacimientos de madres
#         menores de 20 años, separados por año

consultaSQL = """
               SELECT codigo_prov,
                      SUM(CASE WHEN "año" = 2010 THEN cuenta ELSE 0 END) AS nacidos_2010,
                      SUM(CASE WHEN "año" = 2010 AND edad_madre IN ('1.Menor de 15', '2.15 a 19')
                               THEN cuenta ELSE 0 END) AS menores20_2010,
                      SUM(CASE WHEN "año" = 2022 THEN cuenta ELSE 0 END) AS nacidos_2022,
                      SUM(CASE WHEN "año" = 2022 AND edad_madre IN ('1.Menor de 15', '2.15 a 19')
                               THEN cuenta ELSE 0 END) AS menores20_2022
               FROM nacidos
               GROUP BY codigo_prov;
              """

nacidosProvincia = dd.sql(consultaSQL).df()


# Paso 2: porcentaje de nacimientos de madres menores de 20 en cada año

consultaSQL = """
               SELECT codigo_prov,
                      menores20_2010 * 100.0 / nacidos_2010 AS porcentaje_2010,
                      menores20_2022 * 100.0 / nacidos_2022 AS porcentaje_2022
               FROM nacidosProvincia;
              """

porcentajes = dd.sql(consultaSQL).df()


# Paso 3: diferencia entre 2022 y 2010, ordenada de mayor a menor

consultaSQL = """
               SELECT p.provincia AS "Provincia",
                      c.porcentaje_2010 AS "% madres menores de 20 en 2010",
                      c.porcentaje_2022 AS "% madres menores de 20 en 2022",
                      c.porcentaje_2022 - c.porcentaje_2010 AS "Diferencia"
               FROM porcentajes AS c
               INNER JOIN provincia AS p
               ON c.codigo_prov = p.codigo_prov
               ORDER BY "Diferencia" DESC;
              """

reporteEdadMadres = dd.sql(consultaSQL).df()

print(reporteEdadMadres)

# %%
##BOXPLOT

##ejercicio 1

# Datos: habitantes por provincia y año (en millones), ordenados por 2022

consultaSQL = """
               SELECT p.provincia,
                      SUM(CASE WHEN c."año" = 2010 THEN c.cantidad ELSE 0 END) / 1000000 AS habitantes_2010,
                      SUM(CASE WHEN c."año" = 2022 THEN c.cantidad ELSE 0 END) / 1000000 AS habitantes_2022
               FROM censos AS c
               INNER JOIN provincia AS p
               ON c.codigo_prov = p.codigo_prov
               GROUP BY p.provincia
               ORDER BY habitantes_2022 DESC;
              """

habitantesProvincia = dd.sql(consultaSQL).df()

# Acortamos el nombre de Tierra del Fuego para que entre en el eje x
habitantesProvincia['provincia'] = habitantesProvincia['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO')

# Gráfico de barras agrupadas
fig, ax = plt.subplots(figsize=(12, 6))

habitantesProvincia.plot(x='provincia',
                         y=['habitantes_2010', 'habitantes_2022'],
                         kind='bar',
                         label=['2010', '2022'],          # Etiquetas de la leyenda
                         color=['#BFACC8', '#4A4063'],    # Claro = 2010, oscuro = 2022
                         width=0.8,
                         ax=ax)

ax.set_title('Cantidad de habitantes por provincia (Censos 2010 y 2022)')
ax.set_xlabel('Provincia')
ax.set_ylabel('Habitantes (millones)')
ax.tick_params(axis='x', labelrotation=90)          # Rota los nombres de las provincias
ax.spines[['right', 'top']].set_visible(False)      # Elimina líneas del recuadro
ax.legend(title='Año')

fig.tight_layout()
plt.show()

# %%

##ejercicio 2

# Paso 1: por provincia, nacimientos totales y prematuros (menos de 37 semanas) por año

consultaSQL = """
               SELECT codigo_prov,
                      SUM(CASE WHEN "año" = 2010 THEN cuenta ELSE 0 END) AS nacidos_2010,
                      SUM(CASE WHEN "año" = 2010 AND tiempo_gestacion IN ('1.Menos de 22', '2.22 a 23',
                                                                        '3.24 a 27', '4.28 a 31', '5.32 a 36')
                               THEN cuenta ELSE 0 END) AS prematuros_2010,
                      SUM(CASE WHEN "año" = 2022 THEN cuenta ELSE 0 END) AS nacidos_2022,
                      SUM(CASE WHEN "año" = 2022 AND tiempo_gestacion IN ('1.Menos de 22', '2.22 a 23',
                                                                        '3.24 a 27', '4.28 a 31', '5.32 a 36')
                               THEN cuenta ELSE 0 END) AS prematuros_2022
               FROM nacidos
               WHERE tiempo_gestacion != '8.Sin especificar'
               GROUP BY codigo_prov;
              """

nacidosProvincia = dd.sql(consultaSQL).df()


# Paso 2: porcentaje de prematuros, ordenado por 2022

consultaSQL = """
               SELECT p.provincia,
                      n.prematuros_2010 * 100.0 / n.nacidos_2010 AS porcentaje_2010,
                      n.prematuros_2022 * 100.0 / n.nacidos_2022 AS porcentaje_2022
               FROM nacidosProvincia AS n
               INNER JOIN provincia AS p
               ON n.codigo_prov = p.codigo_prov
               ORDER BY porcentaje_2022 DESC;
              """

prematurosProvincia = dd.sql(consultaSQL).df()

prematurosProvincia['provincia'] = prematurosProvincia['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO')


# Gráfico de barras agrupadas
fig, ax = plt.subplots(figsize=(12, 6))

prematurosProvincia.plot(x='provincia',
                         y=['porcentaje_2010', 'porcentaje_2022'],
                         kind='bar',
                         label=['2010', '2022'],
                         color=['#BFACC8', '#4A4063'],    # Mismos colores que el gráfico i)
                         width=0.8,
                         ax=ax)

ax.set_title('Porcentaje de nacimientos prematuros (menos de 37 semanas) por provincia')
ax.set_xlabel('Provincia')
ax.set_ylabel('Nacimientos prematuros (%)')
ax.tick_params(axis='x', labelrotation=90)
ax.spines[['right', 'top']].set_visible(False)
ax.legend(title='Año')

fig.tight_layout()
plt.show()
# %%

##ejercicio 3

# Paso 1: mujeres de 15 a 49 años por provincia (Censo 2022)

consultaSQL = """
               SELECT codigo_prov, SUM(cantidad) AS mujeres
               FROM censos
               WHERE "año" = 2022
                 AND sexo = 'Mujer/Femenino'
                 AND edad >= 15 AND edad <= 49
               GROUP BY codigo_prov;
              """

mujeres2022 = dd.sql(consultaSQL).df()


# Paso 2: nacimientos 2022 por provincia, totales y según nivel de instrucción de la madre

consultaSQL = """
               SELECT codigo_prov,
                      SUM(cuenta) AS nacimientos,
                      SUM(CASE WHEN nivel_instruccion LIKE '1.%' THEN cuenta ELSE 0 END) AS hasta_primaria,
                      SUM(CASE WHEN nivel_instruccion LIKE '2.%' THEN cuenta ELSE 0 END) AS secundaria_incompleta,
                      SUM(CASE WHEN nivel_instruccion LIKE '3.%' THEN cuenta ELSE 0 END) AS secundaria_completa,
                      SUM(CASE WHEN nivel_instruccion LIKE '4.%' THEN cuenta ELSE 0 END) AS sin_especificar
               FROM nacidos
               WHERE "año" = 2022
               GROUP BY codigo_prov;
              """

nacimientos2022 = dd.sql(consultaSQL).df()


# Paso 3: tasas cada 1000 mujeres de 15 a 49 años, ordenadas de menor a mayor

consultaSQL = """
               SELECT p.provincia,
                      n.nacimientos * 1000.0 / m.mujeres           AS tasa,
                      n.hasta_primaria * 1000.0 / m.mujeres        AS tasa_hasta_primaria,
                      n.secundaria_incompleta * 1000.0 / m.mujeres AS tasa_secundaria_incompleta,
                      n.secundaria_completa * 1000.0 / m.mujeres   AS tasa_secundaria_completa,
                      n.sin_especificar * 1000.0 / m.mujeres       AS tasa_sin_especificar
               FROM nacimientos2022 AS n
               INNER JOIN mujeres2022 AS m
               ON n.codigo_prov = m.codigo_prov
               INNER JOIN provincia AS p
               ON n.codigo_prov = p.codigo_prov
               ORDER BY tasa ASC;
              """

fecundidad = dd.sql(consultaSQL).df()

fecundidad['provincia'] = fecundidad['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO')


#%% Gráfico 1: tasa de fecundidad por provincia

fig, ax = plt.subplots(figsize=(12, 6))

ax.bar(fecundidad['provincia'], fecundidad['tasa'], color='#4A4063')

ax.set_title('Tasa de fecundidad por provincia (2022)')
ax.set_xlabel('Provincia')
ax.set_ylabel('Nacimientos cada 1000 mujeres de 15 a 49 años')
ax.bar_label(ax.containers[0], fmt='%.1f', fontsize=8)   # Agrega el valor a cada barra
ax.tick_params(axis='x', labelrotation=90)
ax.spines[['right', 'top']].set_visible(False)

fig.tight_layout()
plt.show()


#%% Gráfico 2: tasa de fecundidad según nivel de instrucción de la madre (barras apiladas)

fig, ax = plt.subplots(figsize=(12, 6))

ax.bar(fecundidad['provincia'], fecundidad['tasa_hasta_primaria'],
       label='Hasta primaria completa', color='#4A4063')

ax.bar(fecundidad['provincia'], fecundidad['tasa_secundaria_incompleta'],
       bottom=fecundidad['tasa_hasta_primaria'],
       label='Secundaria incompleta', color='#8E7BA3')

ax.bar(fecundidad['provincia'], fecundidad['tasa_secundaria_completa'],
       bottom=fecundidad['tasa_hasta_primaria'] + fecundidad['tasa_secundaria_incompleta'],
       label='Secundaria completa y más', color='#D4C8DD')

ax.bar(fecundidad['provincia'], fecundidad['tasa_sin_especificar'],
       bottom=fecundidad['tasa_hasta_primaria'] + fecundidad['tasa_secundaria_incompleta']
              + fecundidad['tasa_secundaria_completa'],
       label='Sin especificar', color='lightgray')

ax.set_title('Tasa de fecundidad por provincia (2022) según nivel de instrucción de la madre')
ax.set_xlabel('Provincia')
ax.set_ylabel('Nacimientos cada 1000 mujeres de 15 a 49 años')
ax.tick_params(axis='x', labelrotation=90)
ax.spines[['right', 'top']].set_visible(False)
ax.legend(title='Nivel de instrucción de la madre')

fig.tight_layout()
plt.show()
# %%

##ejercicio 4
# Paso 1: porcentaje de bajo peso por provincia y nivel de instrucción (2022)
#         (se excluyen nivel de instrucción y peso "Sin especificar")

consultaSQL = """
               SELECT codigo_prov,
                      SUM(CASE WHEN nivel_instruccion LIKE '1.%' AND peso_al_nacer LIKE '1.%' THEN cuenta ELSE 0 END) * 100.0
                    / SUM(CASE WHEN nivel_instruccion LIKE '1.%' THEN cuenta ELSE 0 END) AS hasta_primaria,
                      SUM(CASE WHEN nivel_instruccion LIKE '2.%' AND peso_al_nacer LIKE '1.%' THEN cuenta ELSE 0 END) * 100.0
                    / SUM(CASE WHEN nivel_instruccion LIKE '2.%' THEN cuenta ELSE 0 END) AS secundaria_incompleta,
                      SUM(CASE WHEN nivel_instruccion LIKE '3.%' AND peso_al_nacer LIKE '1.%' THEN cuenta ELSE 0 END) * 100.0
                    / SUM(CASE WHEN nivel_instruccion LIKE '3.%' THEN cuenta ELSE 0 END) AS secundaria_completa
               FROM nacidos
               WHERE "año" = 2022
                 AND nivel_instruccion != '4.Sin especificar'
                 AND peso_al_nacer != '3.Sin especificar'
               GROUP BY codigo_prov;
              """

bajoPesoProv = dd.sql(consultaSQL).df()


# Paso 2: nombre de la provincia, ordenado por el porcentaje de "hasta primaria"

consultaSQL = """
               SELECT p.provincia,
                      b.hasta_primaria,
                      b.secundaria_incompleta,
                      b.secundaria_completa
               FROM bajoPesoProv AS b
               INNER JOIN provincia AS p
               ON b.codigo_prov = p.codigo_prov
               ORDER BY b.hasta_primaria DESC;
              """

bajoPeso = dd.sql(consultaSQL).df()

bajoPeso['provincia'] = bajoPeso['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO')


#%% Gráfico de barras agrupadas

fig, ax = plt.subplots(figsize=(14, 6))

bajoPeso.plot(x='provincia',
              y=['hasta_primaria', 'secundaria_incompleta', 'secundaria_completa'],
              kind='bar',
              label=['Hasta primaria completa', 'Secundaria incompleta', 'Secundaria completa y más'],
              color=['#4A4063', '#8E7BA3', '#D4C8DD'],   # Mismos colores que el gráfico iii)
              edgecolor='black',
              linewidth=0.5,
              width=0.8,
              ax=ax)

ax.set_title('Porcentaje de nacimientos con bajo peso al nacer (< 2500 g) en 2022\n'
             'según nivel de instrucción de la madre y provincia')
ax.set_xlabel('Provincia')
ax.set_ylabel('Nacimientos con bajo peso (%)')
ax.set_ylim(0, 12)                                  # Deja lugar para la leyenda arriba
ax.tick_params(axis='x', labelrotation=90)
ax.spines[['right', 'top']].set_visible(False)
ax.legend(title='Nivel de instrucción de la madre', ncol=3)   # Leyenda en una sola fila

fig.tight_layout()
plt.show()

# %%

##ejercicio 5

# Paso 1: cantidad de establecimientos por departamento (con el nombre de la provincia)

consultaSQL = """
               SELECT p.provincia,
                      e.departamento_id,
                      COUNT(*) AS cantidad_establecimientos
               FROM establecimientos AS e
               INNER JOIN provincia AS p
               ON e.codigo_prov = p.codigo_prov
               GROUP BY p.provincia, e.departamento_id;
              """

estPorDepto = dd.sql(consultaSQL).df()

estPorDepto['provincia'] = estPorDepto['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO')


# Paso 2: ordenamos las provincias por la mediana y armamos una lista
#         con los valores de cada provincia (lo que necesita boxplot)

orden = estPorDepto.groupby('provincia')['cantidad_establecimientos'].median().sort_values().index

datos = [estPorDepto[estPorDepto['provincia'] == p]['cantidad_establecimientos'] for p in orden]


#%% Boxplot

fig, ax = plt.subplots(figsize=(10, 9))

ax.boxplot(datos,
           vert=False,                                             # Cajas horizontales
           patch_artist=True,                                      # Permite rellenar las cajas
           boxprops=dict(facecolor='#BFACC8', color='black'),      # Color de la caja
           medianprops=dict(color='#4A4063', linewidth=2),         # Línea de la mediana
           flierprops=dict(marker='o', markersize=4,               # Valores atípicos
                           markerfacecolor='#4A4063', alpha=0.5))

ax.set_yticklabels(orden)                    # Nombre de cada provincia

ax.set_xlim(0, 300)                          # Limita el eje x para que se vean las cajas
ax.set_xticks(range(0, 301, 25))             # Marcas cada 25 establecimientos
ax.grid(axis='x', alpha=0.3)                 # Grilla vertical suave para leer los valores

ax.set_title('Distribución de la cantidad de establecimientos de salud por departamento')
ax.set_xlabel('Establecimientos por departamento')
ax.set_ylabel('Provincia')
ax.spines[['right', 'top']].set_visible(False)

fig.tight_layout()
plt.show()

# %%

##ejercicio 6

# Paso 1: porcentaje de la población sin obra social ni prepaga (2022)

consultaSQL = """
               SELECT codigo_prov,
                      SUM(cantidad) AS habitantes,
                      SUM(CASE WHEN cobertura_salud IN ('Programas o planes estatales de salud',
                                                        'No tiene obra social, prepaga ni plan estatal')
                               THEN cantidad ELSE 0 END) AS sin_obra_social
               FROM censos
               WHERE "año" = 2022
               GROUP BY codigo_prov;
              """

coberturaProvincia = dd.sql(consultaSQL).df()


# Paso 2: porcentaje de establecimientos estatales por provincia

consultaSQL = """
               SELECT codigo_prov,
                      COUNT(*) AS establecimientos,
                      SUM(CASE WHEN origen_financiamiento IN ('Provincial', 'Municipal', 'Nacional',
                                                              'FFAA/Seguridad', 'Universitario público',
                                                              'Servicio Penitenciario Provincial',
                                                              'Servicio Penitenciario Federal')
                               THEN 1 ELSE 0 END) AS estatales
               FROM establecimientos
               GROUP BY codigo_prov;
              """

estProvincia = dd.sql(consultaSQL).df()


# Paso 3: unimos las dos tablas con el nombre de la provincia
#         (privados = todos los que no son estatales)

consultaSQL = """
               SELECT p.provincia,
                      c.sin_obra_social * 100.0 / c.habitantes                       AS porcentaje_sin_obra_social,
                      e.estatales * 100.0 / e.establecimientos                       AS porcentaje_est_estatales,
                      (e.establecimientos - e.estatales) * 100.0 / e.establecimientos AS porcentaje_est_privados
               FROM coberturaProvincia AS c
               INNER JOIN estProvincia AS e
               ON c.codigo_prov = e.codigo_prov
               INNER JOIN provincia AS p
               ON c.codigo_prov = p.codigo_prov;
              """

relacion = dd.sql(consultaSQL).df()

relacion['provincia'] = relacion['provincia'].replace(
    'TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR', 'TIERRA DEL FUEGO').replace(
    'CIUDAD DE BUENOS AIRES', 'CABA')
# Paso 4: ordenamos las provincias por el % de población sin obra social ni prepaga

consultaSQL = """
               SELECT provincia,
                      porcentaje_sin_obra_social,
                      porcentaje_est_estatales,
                      porcentaje_est_privados
               FROM relacion
               ORDER BY porcentaje_sin_obra_social ASC;
              """

relacion = dd.sql(consultaSQL).df()

# Etiqueta de cada barra: nombre de la provincia y su % sin obra social. Ej: "CABA (18%)"
etiquetas = (relacion['provincia'] + ' (' +
             relacion['porcentaje_sin_obra_social'].round(0).astype(int).astype(str) + '%)')


#%% Gráfico de barras apiladas (horizontales)

fig, ax = plt.subplots(figsize=(10, 9))

# Parte estatal de cada barra
ax.barh(etiquetas, relacion['porcentaje_est_estatales'],
        color='#4A4063', label='Estatales')

# Parte privada, apilada a continuación de la estatal
ax.barh(etiquetas, relacion['porcentaje_est_privados'],
        left=relacion['porcentaje_est_estatales'],
        color='#D4C8DD', label='Privados')

# Porcentaje escrito dentro de cada parte de la barra
ax.bar_label(ax.containers[0], fmt='%.0f%%', label_type='center', color='white', fontsize=8)
ax.bar_label(ax.containers[1], fmt='%.0f%%', label_type='center', fontsize=8)

# Línea de referencia en 50 %: a la derecha de la línea hay mayoría estatal
ax.axvline(50, color='black', linestyle='--', linewidth=0.8)

ax.set_title('Establecimientos de salud estatales y privados por provincia (2022)\n'
             'ordenadas según el % de población sin obra social ni prepaga (entre paréntesis)')
ax.set_xlabel('Establecimientos de salud (%)')
ax.set_ylabel('Provincia (% de población sin obra social ni prepaga)')
ax.set_xlim(0, 100)
ax.spines[['right', 'top']].set_visible(False)
ax.legend(title='Tipo de establecimiento', loc='upper center',
          bbox_to_anchor=(0.5, -0.07), ncol=2)        # Leyenda debajo del gráfico

fig.tight_layout()
plt.show()