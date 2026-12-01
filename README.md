<div align="center">

# AtmosCLI

**Weather Intelligence System** · Python CLI

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![API](https://img.shields.io/badge/API-OpenWeatherMap-ED6D3A)
![Storage](https://img.shields.io/badge/Storage-JSON-0891B2)
![Interface](https://img.shields.io/badge/Interface-CLI-334155)

Monitoramento meteorológico, histórico local e análise estatística em uma aplicação de terminal.

</div>

## Sobre o projeto

O AtmosCLI é uma aplicação acadêmica desenvolvida em Python para consultar condições meteorológicas atuais de cidades com a API REST do OpenWeatherMap. Cada consulta bem-sucedida é registrada localmente em JSON, permitindo recuperação do histórico, filtros por data e quantidade, comparação de cidades e exportação de relatórios.

O endpoint utilizado é `/data/2.5/weather` (clima atual, não previsão futura). As médias descrevem apenas as amostras consultadas, não uma série meteorológica diária completa. A aplicação é destinada ao uso local por um usuário, sem servidor ou banco de dados externo.

## Demonstração

![Exemplo de consulta no terminal com dados fictícios](assets/terminal.svg)

A imagem mostra dados fictícios, não condições meteorológicas observadas. No modo normal, os dados são obtidos pela API.

## Recursos

- Consulta por nome de cidade e país, com temperatura e sensação térmica em °C, umidade, condição climática, vento em km/h e pressão atmosférica.
- Histórico persistente, com ordenação cronológica, pesquisa sem distinção de acentos e filtros por data ou últimos N registros.
- Estatísticas por cidade: total, média, mínima e máxima; ranking de temperaturas médias.
- Relatórios CSV (compatível com Excel em português), TXT e gráficos PNG.
- Validação de entradas, tratamento de erros HTTP e de conexão, proteção de credenciais e preservação de JSON corrompido.
- Modo offline demonstrativo, com arquivo separado e indicação explícita de dados fictícios.

## Instalação

**Requisitos:** Python 3.10 ou superior, Git (para versionamento), terminal e internet para instalar dependências e consultar a API. O VS Code é opcional.

Abra a pasta do projeto no terminal. Se já recebeu a pasta compactada, não precisa cloná-la novamente.

### Windows — PowerShell

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Se a ativação for bloqueada pela política do PowerShell, utilize `Set-ExecutionPolicy -Scope Process Bypass` e repita a ativação. Essa alteração vale apenas para o processo atual. Outra opção é executar ` .\venv\Scripts\python.exe ` diretamente sem ativar.

### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

O arquivo `requirements.txt` contém os intervalos de versões compatíveis das dependências diretas. Para reproduzir o ambiente exato após a instalação, o comando `python -m pip freeze` lista todas as versões instaladas. Se o professor exigir a saída literal do freeze, execute `python -m pip freeze > requirements.txt` dentro do ambiente virtual e versione a alteração.

## Chave da API

1. Crie uma conta em [OpenWeatherMap](https://home.openweathermap.org/users/sign_up) e confirme o e-mail.
2. Acesse [API keys](https://home.openweathermap.org/api_keys) e copie uma chave ativa.
3. Copie `.env.example` para `.env` na raiz do projeto.

No PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

No Linux/macOS: `cp .env.example .env` e edite o arquivo em seu editor.

Preencha:

```dotenv
OPENWEATHER_API_KEY=SUA_CHAVE_AQUI
```

Substitua `SUA_CHAVE_AQUI` pela chave real. Também é possível definir a variável `OPENWEATHER_API_KEY` no ambiente do sistema. Uma chave recém-criada pode levar algum tempo para ficar ativa. Em caso de HTTP 401, confira a chave, a confirmação da conta e a ativação do serviço.

**Nunca publique a chave.** O `.env` real e o histórico são ignorados pelo Git. A aplicação não imprime a URL completa da requisição em erros, pois ela pode conter a credencial.

## Execução

```bash
python main.py
```

| Opção | Ação |
|---|---|
| 1 | Consultar clima atual |
| 2 | Ver histórico de uma cidade e aplicar filtros |
| 3 | Listar cidades e quantidade de consultas |
| 4 | Exportar resumo estatístico em CSV e TXT |
| 5 | Comparar cidades pelo histórico |
| 6 | Exportar gráfico PNG de uma cidade |
| 0 | Encerrar |

Para testar sem chave de API:

```bash
python main.py --demo
```

O modo demo possui quatro cidades: Varginha, São Paulo, Belo Horizonte e Curitiba. Use a opção 1 para criar registros fictícios e depois explore o menu. As consultas demo vão para `historico.demo.json`; os relatórios começam com `demo_`. Nunca use esse modo como comprovação de uma consulta real.

## Exemplo de saída

```text
Varginha, BR
Data da consulta   30/11/2026 14:35:22 -0300
Temperatura       26,0 °C
Sensação térmica  27,5 °C
Umidade           72%
Condição          Parcialmente nublado
Vento             12,4 km/h
Pressão           1015 hPa
Fonte             DEMONSTRAÇÃO — dados fictícios
-----------------------------------------------
Consulta realizada e registro salvo no histórico local.
```

## Arquitetura

```text
AtmosCLI/
├── main.py              # Menu e fluxo de execução
├── clima_api.py         # API REST e montagem do registro
├── armazenamento.py    # Leitura e gravação JSON
├── utils.py             # Formatação, validação, filtros e médias
├── relatorios.py        # Exportação CSV, TXT e PNG
├── demonstracao.py      # Simulação offline independente
├── tests/               # Testes automatizados
├── assets/              # Exemplo visual do terminal
├── requirements.txt    # Dependências
├── .env.example         # Modelo de configuração
├── .gitignore           # Exclusões de versionamento
└── README.md            # Documentação
```

Em tempo de execução são criados `historico.json`, `historico.demo.json` (se usado) e `relatorios/`. A pasta `venv/` é criada na instalação. Esses itens, caches e o `.env` real não são versionados.

Fluxo: usuário → `main.py` → `clima_api.py` → OpenWeatherMap → `armazenamento.py` → JSON. Os módulos `utils.py` e `relatorios.py` utilizam os registros locais para consultas e análises.

### Estrutura de dados

O histórico usa um dicionário de cidades, com listas de dicionários de registros. Exemplo ilustrativo:

```json
{
  "Varginha, BR": [
    {
      "data_hora": "2026-11-30T14:35:22-03:00",
      "temperatura": 26.0,
      "sensacao_termica": 27.5,
      "umidade": 72,
      "condicao": "parcialmente nublado",
      "vento": 12.4,
      "pressao": 1015,
      "fonte": "DEMONSTRAÇÃO — dados fictícios"
    }
  ]
}
```

`datetime` registra a data da consulta com o fuso local no padrão ISO 8601. O histórico é ordenado por instantes de tempo e filtrado pela data local registrada. `setdefault()` cria a lista para uma cidade nova. `statistics.mean()` calcula médias das consultas. A velocidade do vento recebida em m/s é convertida para km/h multiplicando por 3,6.

### Integração HTTP

A requisição HTTPS usa `requests.get()` com parâmetros `q`, `appid`, `units=metric` e `lang=pt_br`, além de timeout. A consulta por nome atende ao enunciado; o geocodificador dedicado do provedor é a alternativa recomendada para futuras evoluções. Cidades homônimas podem exigir país ou identificação geográfica adicional.

### Tratamento de erros

| Cenário | Resposta do sistema |
|---|---|
| Entrada vazia ou menu inválido | Orienta o usuário a corrigir a entrada |
| Cidade inexistente (404) | Sugere informar cidade e país |
| Chave ausente ou inválida (401) | Explica como configurar ou verificar a chave |
| Timeout / falta de internet | Mensagem amigável, sem expor credenciais |
| Limite da API (429) / falha do serviço | Informa indisponibilidade |
| Histórico inexistente | Inicia com dicionário vazio |
| JSON inválido ou incompatível | Preserva o original e interrompe a abertura para evitar perda |
| Falha de gravação | Mantém o arquivo anterior e informa o erro |

Para recuperar um JSON corrompido, guarde uma cópia com outro nome, corrija o arquivo se possível, ou renomeie-o e reinicie para criar um histórico novo. Não execute duas instâncias que escrevam no mesmo histórico ao mesmo tempo.

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes utilizam `unittest.mock` para simular respostas HTTP e diretórios temporários para validar persistência e exportação. Não exigem chave de API. Uma consulta real com chave ativa deve ser realizada separadamente para validar a integração externa. O modo demo não substitui essa validação.

## Tecnologias

- Python, `datetime`, `json`, `statistics`, `unittest` e `pathlib`.
- Requests (HTTP), python-dotenv (configuração), Rich (terminal), Matplotlib (gráficos).
- Git e GitHub (versionamento e documentação).

## Referências

- [Documentação de clima atual OpenWeatherMap](https://openweathermap.org/api/current)
- [Configuração da API OpenWeatherMap](https://openweathermap.org/appid)
- [Requests](https://requests.readthedocs.io/)
- [Rich](https://rich.readthedocs.io/)
- [Documentação Python](https://docs.python.org/3/)

Projeto acadêmico; os dados meteorológicos reais são fornecidos pelo OpenWeatherMap.
