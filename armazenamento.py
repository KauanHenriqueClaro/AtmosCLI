"""Persistência local: dicionário de cidades com listas de registros."""
import json
import math
import os
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

ARQUIVO = Path(__file__).resolve().parent / 'historico.json'


class ErroHistorico(Exception):
    """Indica falha de leitura, validação ou gravação do histórico."""


def validar_historico(historico: dict) -> None:
    """Rejeita conteúdo inválido antes de usá-lo ou sobrescrevê-lo."""
    if not isinstance(historico, dict):
        raise ValueError('O histórico precisa ser um dicionário.')
    for cidade, registros in historico.items():
        if not isinstance(cidade, str) or not cidade.strip() or not isinstance(registros, list):
            raise ValueError('Cidade ou lista de registros inválida.')
        for registro in registros:
            data = datetime.fromisoformat(registro['data_hora'])
            if data.utcoffset() is None:
                raise ValueError('Data sem fuso horário.')
            for campo in ('temperatura', 'sensacao_termica', 'umidade', 'vento', 'pressao'):
                valor = registro[campo]
                if type(valor) not in (int, float) or not math.isfinite(valor):
                    raise ValueError(f'Campo inválido: {campo}')
            if not 0 <= registro['umidade'] <= 100 or registro['vento'] < 0:
                raise ValueError('Umidade ou vento fora do intervalo válido.')
            for campo in ('condicao', 'fonte'):
                if not isinstance(registro[campo], str) or not registro[campo].strip():
                    raise ValueError(f'Campo inválido: {campo}')


def carregar_historico(caminho: Path = ARQUIVO) -> dict:
    """Retorna {} se inexistente; preserva o arquivo caso esteja corrompido."""
    caminho = Path(caminho)
    try:
        with caminho.open(encoding='utf-8') as arquivo:
            historico = json.load(arquivo)
        validar_historico(historico)
        return historico
    except FileNotFoundError:
        return {}
    except (ValueError, TypeError, KeyError, OverflowError, UnicodeError) as erro:
        raise ErroHistorico('Histórico JSON corrompido ou incompatível. O original foi preservado. '
                            'Renomeie o arquivo para guardá-lo antes de reiniciar.') from erro
    except OSError as erro:
        raise ErroHistorico('Não foi possível ler o histórico. Verifique as permissões.') from erro


def salvar_historico(historico: dict, caminho: Path = ARQUIVO) -> None:
    """Grava o dicionário completo por substituição atômica do arquivo."""
    caminho = Path(caminho)
    temporario = None
    try:
        validar_historico(historico)
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=caminho.parent,
                                prefix='historico-', suffix='.tmp', delete=False) as arquivo:
            temporario = Path(arquivo.name)
            json.dump(historico, arquivo, ensure_ascii=False, indent=4, allow_nan=False)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        temporario.replace(caminho)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as erro:
        raise ErroHistorico('Não foi possível salvar o histórico. Os dados anteriores foram preservados.') from erro
    finally:
        if temporario is not None:
            try:
                temporario.unlink(missing_ok=True)
            except OSError:
                pass


def adicionar_registro(historico: dict, cidade: str, registro: dict) -> None:
    """Cria a lista de uma cidade nova e adiciona seu registro."""
    historico.setdefault(cidade, []).append(registro)
