"""Testes offline de API, persistência, utilitários e relatórios."""
import csv
import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from armazenamento import ErroHistorico, adicionar_registro, carregar_historico, salvar_historico
from clima_api import ErroClima, consultar_clima
from demonstracao import consultar_demo
from relatorios import exportar_grafico, exportar_relatorio
from utils import (buscar_cidades, estatisticas, filtrar_registros, interpretar_data,
                   validar_cidade, validar_quantidade)


def registro(temperatura=20, dia=1):
    return {'data_hora': f'2026-11-{dia:02d}T12:00:00-03:00',
            'temperatura': temperatura, 'sensacao_termica': temperatura + 1,
            'umidade': 70, 'condicao': 'nublado', 'vento': 10.8,
            'pressao': 1015, 'fonte': 'DEMONSTRAÇÃO — dados fictícios'}


class TestAPI(unittest.TestCase):
    @patch('clima_api.requests.get')
    def test_sucesso(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {'name': 'Varginha', 'sys': {'country': 'BR'},
            'main': {'temp': 20, 'feels_like': 21, 'humidity': 70, 'pressure': 1015},
            'weather': [{'description': 'nublado'}], 'wind': {'speed': 3}}
        cidade, r = consultar_clima('Varginha,BR', 'chave-de-teste')
        self.assertEqual(cidade, 'Varginha, BR')
        self.assertEqual(r['vento'], 10.8)
        self.assertEqual(r['temperatura'], 20)
        self.assertEqual(get.call_args.kwargs['params']['units'], 'metric')
        self.assertEqual(get.call_args.kwargs['params']['lang'], 'pt_br')
        self.assertEqual(get.call_args.kwargs['params']['q'], 'Varginha,BR')
        self.assertIn('timeout', get.call_args.kwargs)

    @patch('clima_api.requests.get')
    def test_chave_ausente(self, get):
        with self.assertRaisesRegex(ErroClima, 'ausente'):
            consultar_clima('Varginha', '')
        get.assert_not_called()

    @patch('clima_api.requests.get')
    def test_cidade_vazia(self, get):
        with self.assertRaisesRegex(ErroClima, 'cidade'):
            consultar_clima(' ', 'teste')
        get.assert_not_called()

    @patch('clima_api.requests.get')
    def test_status_http(self, get):
        for codigo, mensagem in [(404, 'não encontrada'), (401, 'inválida'),
                                (429, 'Limite'), (500, 'indisponível')]:
            with self.subTest(codigo=codigo):
                get.return_value = Mock(status_code=codigo)
                with self.assertRaisesRegex(ErroClima, mensagem):
                    consultar_clima('Varginha', 'teste')

    @patch('clima_api.requests.get')
    def test_timeout(self, get):
        get.side_effect = requests.Timeout('segredo-que-nao-deve-aparecer')
        with self.assertRaisesRegex(ErroClima, 'excedido') as erro:
            consultar_clima('Varginha', 'teste')
        self.assertNotIn('segredo', str(erro.exception))

    @patch('clima_api.requests.get')
    def test_conexao(self, get):
        get.side_effect = requests.ConnectionError()
        with self.assertRaisesRegex(ErroClima, 'conexão'):
            consultar_clima('Varginha', 'teste')

    @patch('clima_api.requests.get')
    def test_resposta_incompleta(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {}
        with self.assertRaisesRegex(ErroClima, 'incompletos'):
            consultar_clima('Varginha', 'teste')

    @patch('clima_api.requests.get')
    def test_json_invalido(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.side_effect = ValueError()
        with self.assertRaisesRegex(ErroClima, 'inválida'):
            consultar_clima('Varginha', 'teste')


class TestHistorico(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.caminho = Path(self.temp.name) / 'historico.json'

    def test_arquivo_ausente(self):
        self.assertEqual(carregar_historico(self.caminho), {})

    def test_salvar_carregar(self):
        h = {}
        adicionar_registro(h, 'São Paulo, BR', registro())
        adicionar_registro(h, 'São Paulo, BR', registro(25, 2))
        salvar_historico(h, self.caminho)
        self.assertEqual(carregar_historico(self.caminho), h)
        self.assertIn('São Paulo', self.caminho.read_text(encoding='utf-8'))

    def test_corrompido_preservado(self):
        self.caminho.write_text('{quebrado', encoding='utf-8')
        with self.assertRaisesRegex(ErroHistorico, 'corrompido'):
            carregar_historico(self.caminho)
        self.assertEqual(self.caminho.read_text(encoding='utf-8'), '{quebrado')

    def test_estrutura_invalida(self):
        self.caminho.write_text(json.dumps({'Varginha': 'errado'}))
        with self.assertRaises(ErroHistorico):
            carregar_historico(self.caminho)

    def test_gravacao_invalida_preserva_anterior(self):
        salvar_historico({'Varginha': [registro()]}, self.caminho)
        anterior = self.caminho.read_bytes()
        with self.assertRaises(ErroHistorico):
            salvar_historico({'Varginha': [{}]}, self.caminho)
        self.assertEqual(anterior, self.caminho.read_bytes())


class TestUtils(unittest.TestCase):
    def test_ordenacao_e_limite(self):
        self.assertEqual(filtrar_registros([registro(20, 1), registro(25, 3), registro(21, 2)], 2),
                         [registro(25, 3), registro(21, 2)])

    def test_filtro_datas(self):
        self.assertEqual(filtrar_registros([registro(20, 1), registro(25, 3)], inicio=date(2026, 11, 2)),
                         [registro(25, 3)])
        with self.assertRaises(ValueError):
            filtrar_registros([], inicio=date(2026, 11, 3), fim=date(2026, 11, 1))

    def test_estatisticas(self):
        e = estatisticas([registro(20), registro(30)])
        self.assertEqual((e['total'], e['media_temperatura'], e['minima'], e['maxima']), (2, 25, 20, 30))
        self.assertIsNone(estatisticas([])['media_temperatura'])

    def test_validacoes(self):
        for valor in ('', '123'):
            with self.assertRaises(ValueError):
                validar_cidade(valor)
        for valor in ('0', '-1', 'abc'):
            with self.assertRaises(ValueError):
                validar_quantidade(valor)
        self.assertIsNone(validar_quantidade(''))
        self.assertEqual(validar_quantidade('3'), 3)
        with self.assertRaises(ValueError):
            interpretar_data('31/02/2026')

    def test_busca_sem_acento(self):
        self.assertEqual(buscar_cidades({'São Paulo, BR': []}, 'sao paulo'), ['São Paulo, BR'])

    def test_demo(self):
        nome, r = consultar_demo('Varginha,BR')
        self.assertEqual(nome, 'Varginha, BR')
        self.assertIn('fictícios', r['fonte'])
        with self.assertRaises(ErroClima):
            consultar_demo('Atlantida')


class TestRelatorios(unittest.TestCase):
    def test_exportacao(self):
        with tempfile.TemporaryDirectory() as pasta:
            csv_path, txt_path = exportar_relatorio({'Varginha, BR': [registro(20), registro(30)]}, pasta, True)
            with csv_path.open(encoding='utf-8-sig', newline='') as f:
                linha = next(csv.DictReader(f, delimiter=';'))
            self.assertEqual(linha['total'], '2')
            self.assertEqual(linha['media_temperatura'], '25')
            self.assertIn('fictícios', txt_path.read_text(encoding='utf-8'))
            self.assertTrue(csv_path.name.startswith('demo_'))

    def test_grafico(self):
        with tempfile.TemporaryDirectory() as pasta:
            p = exportar_grafico('Varginha', [registro(20), registro(25, 2)], pasta, True)
            self.assertTrue(p.read_bytes().startswith(b'\x89PNG'))

    def test_sem_dados(self):
        with tempfile.TemporaryDirectory() as pasta:
            with self.assertRaises(ValueError):
                exportar_relatorio({}, pasta)


if __name__ == '__main__':
    unittest.main()
