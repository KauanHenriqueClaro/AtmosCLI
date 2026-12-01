"""Modo offline explícito: não representa condições meteorológicas reais."""
from datetime import datetime
from clima_api import ErroClima
from utils import normalizar

CIDADES = {
    'varginha': ('Varginha, BR', 26.0, 72, 'parcialmente nublado'),
    'sao paulo': ('São Paulo, BR', 23.5, 68, 'nublado'),
    'belo horizonte': ('Belo Horizonte, BR', 28.0, 54, 'céu limpo'),
    'curitiba': ('Curitiba, BR', 19.0, 81, 'chuva leve'),
}


def consultar_demo(cidade):
    partes = cidade.split(',')
    if len(partes) > 2 or (len(partes) == 2 and partes[1].strip().upper() != 'BR'):
        raise ErroClima('O modo demo contém somente cidades brasileiras predefinidas.')
    chave = normalizar(partes[0])
    if chave not in CIDADES:
        raise ErroClima('Modo demo: escolha Varginha, São Paulo, Belo Horizonte ou Curitiba.')
    nome, temperatura, umidade, condicao = CIDADES[chave]
    return nome, {'data_hora': datetime.now().astimezone().isoformat(timespec='seconds'),
                  'temperatura': temperatura, 'sensacao_termica': temperatura + 1.5,
                  'umidade': umidade, 'condicao': condicao, 'vento': 12.4,
                  'pressao': 1015, 'fonte': 'DEMONSTRAÇÃO — dados fictícios'}
