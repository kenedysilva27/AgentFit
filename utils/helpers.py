import re


def extrair_numero(texto):
    numeros = re.findall(r'\d+', texto)
    return int(numeros[0]) if numeros else 7
