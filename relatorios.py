"""Exportações estatísticas CSV, TXT e gráfico PNG sem servidor gráfico."""
import csv
from datetime import datetime
from pathlib import Path
from utils import estatisticas, ordenar_registros, formatar_numero


def resumo_cidades(historico):
    return [{'cidade': cidade, **estatisticas(registros)}
            for cidade, registros in sorted(historico.items()) if registros]


def exportar_relatorio(historico, pasta, demo=False):
    linhas = resumo_cidades(historico)
    if not linhas:
        raise ValueError('Não há consultas para exportar.')
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    identificador = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    prefixo = ('demo_' if demo else 'clima_') + identificador
    csv_path, txt_path = (pasta / f'{prefixo}.{ext}' for ext in ('csv', 'txt'))
    todos = [r for registros in historico.values() for r in registros]
    geral = estatisticas(todos)
    fonte = 'DEMONSTRAÇÃO — dados fictícios' if demo else 'OpenWeatherMap'
    with csv_path.open('w', encoding='utf-8-sig', newline='') as arquivo:
        campos = ['cidade', 'total', 'media_temperatura', 'minima', 'maxima',
                  'media_umidade', 'media_vento', 'fonte']
        writer = csv.DictWriter(arquivo, fieldnames=campos, delimiter=';')
        writer.writeheader()
        for linha in linhas:
            dados = {k: (f'{v:.2f}'.replace('.', ',') if k not in ('cidade', 'total') else v)
                     for k, v in linha.items()}
            # Impede interpretação de nomes externos como fórmulas no Excel.
            if dados['cidade'].lstrip().startswith(('=', '+', '-', '@')):
                dados['cidade'] = "'" + dados['cidade']
            writer.writerow({**dados, 'fonte': fonte})
    texto = ['ATMOSCLI | RELATÓRIO ESTATÍSTICO', '=' * 48,
             f'Gerado em: {datetime.now().astimezone():%d/%m/%Y %H:%M:%S %z}',
             f'Fonte: {fonte}', f'Cidades: {len(linhas)}', f"Total de consultas: {geral['total']}",
             f"Média geral por consulta: {formatar_numero(geral['media_temperatura'], ' °C')}",
             'Unidades: temperatura °C, umidade %, vento km/h.',
             'Estatísticas das amostras consultadas, não de todos os dias.', '']
    for linha in linhas:
        texto.extend([linha['cidade'], f"  Consultas: {linha['total']}",
                      f"  Média: {formatar_numero(linha['media_temperatura'], ' °C')}",
                      f"  Mínima / máxima: {formatar_numero(linha['minima'])} / {formatar_numero(linha['maxima'], ' °C')}",
                      f"  Umidade média: {formatar_numero(linha['media_umidade'], '%')}",
                      f"  Vento médio: {formatar_numero(linha['media_vento'], ' km/h')}", ''])
    txt_path.write_text('\n'.join(texto), encoding='utf-8')
    return csv_path, txt_path


def exportar_grafico(cidade, registros, pasta, demo=False):
    if not registros:
        raise ValueError('Não há registros para gerar o gráfico.')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from datetime import datetime as dt
    registros = ordenar_registros(registros, decrescente=False)
    datas = [dt.fromisoformat(r['data_hora']) for r in registros]
    temperaturas = [r['temperatura'] for r in registros]
    sensacoes = [r['sensacao_termica'] for r in registros]
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{'demo_' if demo else 'clima_'}grafico_{dt.now():%Y%m%d_%H%M%S_%f}.png"
    fig, ax = plt.subplots(figsize=(10, 5.5), layout='constrained')
    try:
        fig.patch.set_facecolor('#f1f5f9')
        ax.set_facecolor('#ffffff')
        ax.plot(datas, temperaturas, color='#007c91', marker='o', label='Temperatura')
        ax.plot(datas, sensacoes, color='#d97706', marker='.', linestyle='--', label='Sensação térmica')
        ax.set_title(f'ATMOSCLI | {cidade}', loc='left', fontweight='bold')
        ax.set_ylabel('Temperatura (°C)')
        ax.set_xlabel('Data/hora da consulta')
        ax.grid(alpha=.2)
        ax.legend()
        fig.autofmt_xdate()
        fig.text(.01, .005, 'DADOS FICTÍCIOS' if demo else 'Fonte: OpenWeatherMap | Amostras consultadas', fontsize=8)
        fig.savefig(destino, dpi=150)
    finally:
        plt.close(fig)
    return destino
