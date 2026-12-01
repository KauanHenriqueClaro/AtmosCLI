"""Integração REST com o serviço de clima atual OpenWeatherMap."""
import os
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

URL = 'https://api.openweathermap.org/data/2.5/weather'
BASE = Path(__file__).resolve().parent


class ErroClima(Exception):
    """Falha de consulta com mensagem segura para o usuário."""


def consultar_clima(cidade: str, chave: str | None = None) -> tuple[str, dict]:
    """Consulta por nome (ex.: Varginha,BR) e retorna cidade e registro."""
    cidade = cidade.strip()
    if not cidade:
        raise ErroClima('Informe o nome de uma cidade.')
    load_dotenv(BASE / '.env')
    chave = (chave if chave is not None else os.getenv('OPENWEATHER_API_KEY', '')).strip()
    if not chave:
        raise ErroClima('Chave de API ausente. Configure OPENWEATHER_API_KEY no arquivo .env.')

    parametros = {'q': cidade, 'appid': chave, 'units': 'metric', 'lang': 'pt_br'}
    try:
        resposta = requests.get(URL, params=parametros, timeout=(5, 12))
        if resposta.status_code == 404:
            raise ErroClima('Cidade não encontrada. Tente nome,BR (ex.: Varginha,BR).')
        if resposta.status_code == 401:
            raise ErroClima('Chave inválida ou ainda não ativada pelo OpenWeatherMap.')
        if resposta.status_code == 429:
            raise ErroClima('Limite de consultas atingido. Tente novamente mais tarde.')
        if resposta.status_code != 200:
            raise ErroClima(f'Serviço meteorológico indisponível (HTTP {resposta.status_code}).')
        dados = resposta.json()
    except requests.exceptions.Timeout:
        raise ErroClima('Tempo de resposta excedido. Tente novamente.') from None
    except requests.exceptions.ConnectionError:
        raise ErroClima('Falha de conexão. Verifique sua internet.') from None
    except requests.exceptions.RequestException:
        raise ErroClima('Não foi possível obter uma resposta válida da API.') from None
    except ValueError:
        raise ErroClima('A API retornou uma resposta inválida.') from None

    try:
        nome = f"{dados['name']}, {dados['sys']['country']}"
        clima = dados['main']
        registro = {
            'data_hora': datetime.now().astimezone().isoformat(timespec='seconds'),
            'temperatura': float(clima['temp']),
            'sensacao_termica': float(clima['feels_like']),
            'umidade': int(clima['humidity']),
            'condicao': str(dados['weather'][0]['description']),
            'vento': round(float(dados['wind']['speed']) * 3.6, 2),
            'pressao': int(clima['pressure']),
            'fonte': 'OpenWeatherMap',
        }
    except (KeyError, TypeError, IndexError, ValueError, OverflowError):
        raise ErroClima('A API retornou dados meteorológicos incompletos.') from None
    return nome, registro
