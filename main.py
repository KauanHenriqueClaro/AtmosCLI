"""AtmosCLI: ponto de entrada e interação com o usuário."""
import argparse
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from armazenamento import (ARQUIVO, ErroHistorico, adicionar_registro,
                           carregar_historico, salvar_historico)
from clima_api import ErroClima, consultar_clima
from utils import (buscar_cidades, estatisticas, filtrar_registros, formatar_data,
                   formatar_numero, interpretar_data, validar_cidade, validar_quantidade)

console = Console()
BASE = Path(__file__).resolve().parent


def mensagem(texto, estilo='green'):
    console.print(Text(texto, style=estilo))


def cabecalho(demo=False):
    console.print(Panel.fit('[bold bright_cyan]A T M O S  C L I[/]\n'
                            '[dim]Weather Intelligence System | v1.0.0[/]\n'
                            '[cyan]Monitoramento meteorológico e análise de histórico[/]',
                            border_style='cyan', padding=(1, 3)))
    if demo:
        mensagem('MODO DEMONSTRAÇÃO — dados fictícios, histórico separado.', 'yellow')
    else:
        mensagem('Fonte dos dados meteorológicos: OpenWeatherMap.', 'dim')


def menu():
    tabela = Table(box=None, show_header=False, padding=(0, 2))
    tabela.add_column(style='bold bright_cyan', justify='right')
    tabela.add_column()
    for numero, descricao in [('1', 'Consultar clima atual'), ('2', 'Ver histórico de uma cidade'),
                              ('3', 'Listar cidades consultadas'), ('4', 'Exportar relatório estatístico'),
                              ('5', 'Comparar cidades e ranking'), ('6', 'Exportar gráfico de temperatura'), ('0', 'Sair')]:
        tabela.add_row(numero, descricao)
    console.print(Panel(tabela, title='Painel principal', border_style='cyan'))
    return Prompt.ask('Selecione uma opção').strip()


def exibir_clima(cidade, registro):
    tabela = Table(show_header=False, box=None, padding=(0, 2))
    tabela.add_column(style='dim')
    tabela.add_column(style='bold')
    for titulo, valor in [
        ('Data da consulta', formatar_data(registro['data_hora'])),
        ('Temperatura', formatar_numero(registro['temperatura'], ' °C')),
        ('Sensação térmica', formatar_numero(registro['sensacao_termica'], ' °C')),
        ('Umidade', f"{registro['umidade']}%"),
        ('Condição', registro['condicao'].capitalize()),
        ('Vento', formatar_numero(registro['vento'], ' km/h')),
        ('Pressão', f"{registro['pressao']} hPa"),
        ('Fonte', registro['fonte']),
    ]:
        tabela.add_row(titulo, Text(str(valor)))
    console.print(Panel(tabela, title=Text(cidade, style='bold cyan'), border_style='cyan'))


def nova_consulta(historico, caminho, demo=False):
    cidade = validar_cidade(Prompt.ask('Cidade (ex.: Varginha,BR)'))
    if demo:
        from demonstracao import consultar_demo
        nome, registro = consultar_demo(cidade)
    else:
        with console.status('Consultando OpenWeatherMap...', spinner='dots'):
            nome, registro = consultar_clima(cidade)
    # Trabalha com uma cópia para não alterar a sessão se a gravação falhar.
    atualizado = {nome_cidade: registros.copy() for nome_cidade, registros in historico.items()}
    adicionar_registro(atualizado, nome, registro)
    salvar_historico(atualizado, caminho)
    historico.update(atualizado)
    exibir_clima(nome, registro)
    mensagem('Consulta realizada e registro salvo no histórico local.')


def selecionar_cidade(historico):
    if not historico:
        mensagem('Nenhuma cidade consultada ainda.', 'yellow')
        return None
    termo = Prompt.ask('Busque uma cidade (vazio para listar todas)', default='')
    encontradas = buscar_cidades(historico, termo)
    if not encontradas:
        mensagem('Nenhuma cidade encontrada no histórico.', 'yellow')
        return None
    if len(encontradas) == 1:
        return encontradas[0]
    for i, cidade in enumerate(encontradas, 1):
        console.print(Text(f'{i}. {cidade}'))
    escolha = Prompt.ask('Número da cidade ou 0 para voltar').strip()
    if escolha == '0':
        return None
    if not escolha.isdecimal() or not 1 <= int(escolha) <= len(encontradas):
        raise ValueError('Selecione um número da lista.')
    return encontradas[int(escolha) - 1]


def mostrar_historico(historico):
    cidade = selecionar_cidade(historico)
    if cidade is None:
        return
    limite = validar_quantidade(Prompt.ask('Últimos N registros (vazio = todos)', default=''))
    inicio = interpretar_data(Prompt.ask('Data inicial DD/MM/AAAA (opcional)', default=''))
    fim = interpretar_data(Prompt.ask('Data final DD/MM/AAAA (opcional)', default=''))
    registros = filtrar_registros(historico[cidade], limite, inicio, fim)
    if not registros:
        mensagem('Nenhum registro corresponde aos filtros.', 'yellow')
        return
    tabela = Table(title=Text(f'Histórico | {cidade}'), header_style='bold cyan')
    for coluna in ['Data/hora', 'Temp. °C', 'Sens. °C', 'Umid. %', 'Vento km/h', 'Condição']:
        tabela.add_column(coluna)
    for r in registros:
        tabela.add_row(formatar_data(r['data_hora']), formatar_numero(r['temperatura']),
                       formatar_numero(r['sensacao_termica']), str(r['umidade']),
                       formatar_numero(r['vento']), Text(r['condicao']))
    console.print(tabela)
    e = estatisticas(registros)
    mensagem(f"Registros: {e['total']} | Média: {formatar_numero(e['media_temperatura'], ' °C')}", 'cyan')


def listar_cidades(historico):
    if not historico:
        mensagem('Nenhuma cidade consultada ainda.', 'yellow')
        return
    tabela = Table(title='Cidades monitoradas', header_style='bold cyan')
    for coluna in ['Cidade', 'Consultas', 'Média °C', 'Mín. °C', 'Máx. °C']:
        tabela.add_column(coluna)
    for cidade in sorted(historico, key=str.casefold):
        e = estatisticas(historico[cidade])
        tabela.add_row(Text(cidade), str(e['total']), formatar_numero(e['media_temperatura']),
                       formatar_numero(e['minima']), formatar_numero(e['maxima']))
    console.print(tabela)
    mensagem(f'Cidades: {len(historico)} | Consultas: {sum(map(len, historico.values()))}', 'cyan')


def comparar_cidades(historico):
    from relatorios import resumo_cidades
    linhas = sorted(resumo_cidades(historico), key=lambda r: r['media_temperatura'], reverse=True)
    if not linhas:
        mensagem('Nenhuma consulta para comparar.', 'yellow')
        return
    tabela = Table(title='Ranking por temperatura média das consultas', header_style='bold cyan')
    for coluna in ['Posição', 'Cidade', 'Média °C', 'Umidade %', 'Consultas']:
        tabela.add_column(coluna)
    for i, linha in enumerate(linhas, 1):
        tabela.add_row(str(i), Text(linha['cidade']), formatar_numero(linha['media_temperatura']),
                       formatar_numero(linha['media_umidade']), str(linha['total']))
    console.print(tabela)
    mensagem('Mais quente: ' + linhas[0]['cidade'] + ' | Mais fria: ' + linhas[-1]['cidade'], 'cyan')


def executar(demo=False):
    caminho = BASE / 'historico.demo.json' if demo else ARQUIVO
    cabecalho(demo)
    try:
        historico = carregar_historico(caminho)
    except ErroHistorico as erro:
        mensagem(str(erro), 'red')
        return 1
    while True:
        try:
            opcao = menu()
            if opcao == '0':
                mensagem('AtmosCLI encerrado. Até a próxima!', 'cyan')
                return 0
            if opcao == '1':
                nova_consulta(historico, caminho, demo)
            elif opcao == '2':
                mostrar_historico(historico)
            elif opcao == '3':
                listar_cidades(historico)
            elif opcao == '4':
                from relatorios import exportar_relatorio
                for arquivo in exportar_relatorio(historico, BASE / 'relatorios', demo):
                    mensagem(f'Relatório salvo: {arquivo}')
            elif opcao == '5':
                comparar_cidades(historico)
            elif opcao == '6':
                from relatorios import exportar_grafico
                cidade = selecionar_cidade(historico)
                if cidade:
                    arquivo = exportar_grafico(cidade, historico[cidade], BASE / 'relatorios', demo)
                    mensagem(f'Gráfico salvo: {arquivo}')
            else:
                mensagem('Opção inválida. Escolha um número do menu.', 'yellow')
        except (ErroClima, ErroHistorico, ValueError, OSError) as erro:
            mensagem(str(erro), 'red')
        except (KeyboardInterrupt, EOFError):
            mensagem('\nSessão encerrada.', 'cyan')
            return 0


def main():
    parser = argparse.ArgumentParser(description='AtmosCLI — monitoramento meteorológico')
    parser.add_argument('--demo', action='store_true', help='Usa dados fictícios sem API ou internet.')
    args = parser.parse_args()
    return executar(args.demo)


if __name__ == '__main__':
    raise SystemExit(main())
