import pandas as pd

df = pd.read_csv("datos/emae.csv")
print(df.groupby(["tipo_de_indicador", "tipo_de_indicador_descripcion"]).size())