"""Validação, filtros, estatísticas e formatação de dados meteorológicos."""
import unicodedata
from datetime import datetime, date
from statistics import mean


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize('NFKD', texto.casefold())
    return ''.join(c for c in texto if not unicodedata.combining(c)).strip()


def validar_cidade(texto: str) -> str:
    cidade = texto.strip()
    if not cidade or len(cidade) > 120 or not any(c.isalpha() for c in cidade):
        raise ValueError('Digite um nome de cidade válido.')
    return cidade


def validar_quantidade(texto: str) -> int | None:
    if not texto.strip():
        return None
    try:
        quantidade = int(texto)
    except ValueError:
        raise ValueError('Digite um número inteiro positivo ou deixe em branco.') from None
    if quantidade <= 0:
        raise ValueError('A quantidade deve ser maior que zero.')
    return quantidade


def interpretar_data(texto: str) -> date | None:
    if not texto.strip():
        return None
    try:
        return datetime.strptime(texto.strip(), '%d/%m/%Y').date()
    except ValueError:
        raise ValueError('Data inválida. Use DD/MM/AAAA.') from None


def ordenar_registros(registros: list, decrescente: bool = True) -> list:
    return sorted(registros, key=lambda r: datetime.fromisoformat(r['data_hora']), reverse=decrescente)


def filtrar_registros(registros: list, limite: int | None = None,
                      inicio: date | None = None, fim: date | None = None) -> list:
    if inicio and fim and inicio > fim:
        raise ValueError('A data inicial não pode ser posterior à final.')
    if limite is not None and limite <= 0:
        raise ValueError('O limite deve ser positivo.')
    filtrados = []
    for registro in ordenar_registros(registros):
        dia = datetime.fromisoformat(registro['data_hora']).date()
        if (inicio is None or dia >= inicio) and (fim is None or dia <= fim):
            filtrados.append(registro)
    return filtrados if limite is None else filtrados[:limite]


def estatisticas(registros: list) -> dict:
    if not registros:
        return {'total': 0, 'media_temperatura': None, 'minima': None,
                'maxima': None, 'media_umidade': None, 'media_vento': None}
    temperaturas = [r['temperatura'] for r in registros]
    return {
        'total': len(registros),
        'media_temperatura': mean(temperaturas),
        'minima': min(temperaturas),
        'maxima': max(temperaturas),
        'media_umidade': mean(r['umidade'] for r in registros),
        'media_vento': mean(r['vento'] for r in registros),
    }


def formatar_numero(valor: float | None, unidade: str = '') -> str:
    return '—' if valor is None else f'{valor:.1f}'.replace('.', ',') + unidade


def formatar_data(valor: str) -> str:
    return datetime.fromisoformat(valor).strftime('%d/%m/%Y %H:%M:%S %z')


def buscar_cidades(historico: dict, termo: str) -> list:
    chave = normalizar(termo)
    return sorted((nome for nome in historico if chave in normalizar(nome)), key=normalizar)
