# Verificação de requisitos de informação para quantificação de Obras de Arte Especiais: um framework openBIM baseado em IFC 4.3

**Artefato computacional do Trabalho de Conclusão de Curso em Engenharia Civil — Universidade de Brasília (UnB).**  
**Autor identificado no IDS:** Nícolas César Marques Leite.  
**Versão experimental preservada:** `framework_ifc43_viadotto_v2.py` + `IDS_Viadotto_Acerno_Protocolo_Final_v4.ids`.  
**Identificação da primeira release pretendida:** `v1.0.0` (somente após publicação efetiva).

Este repositório documenta o **framework experimental para atendimento e verificação automatizada de requisitos de informação** aplicáveis à quantificação física de elementos estruturais de Obras de Arte Especiais (OAEs). A quantificação geométrica é utilizada como meio de **enriquecimento informacional de um modelo IFC 4.3**, que é posteriormente submetido, juntamente com o modelo original, à **mesma especificação IDS**. O estudo também discute a relação entre informação geométrica e critérios de medição SICRO, **sem integração automática a composições de custos**.

> **Estado desta distribuição:** pacote documental revisado, candidato à publicação de `v1.0.0`. O código e o IDS são cópias idênticas aos artefatos experimentais finais. O modelo IFC original **não é redistribuído**, por ausência de permissão de terceiros confirmada; a fonte para obtenção é indicada abaixo. A licença MIT foi **selecionada pelo usuário e preparada em [`LICENSE`](LICENSE)**, condicionada à confirmação da titularidade e de eventuais direitos de colaboradores/instituição **antes de tornar o repositório público**. O usuário autorizou a divulgação do e-mail presente nos metadados originais do IDS. Consulte [`docs/PENDENCIAS_ANTES_PUBLICAR.md`](docs/PENDENCIAS_ANTES_PUBLICAR.md).

## 1. Escopo e fundamentos

O estudo de caso utiliza o modelo do **Viadotto Acerno**, no esquema `IFC4X3_ADD2`, e seleciona exatamente **76 vigas longitudinais** (`IfcBeam/GIRDER_SEGMENT`, na superestrutura) e **19 lajes** (`IfcSlab/FLOOR`, no tabuleiro), totalizando **95 elementos estruturais**. O fluxo usa:

- **IFC 4.3 / IfcOpenShell:** leitura e manipulação semântica do modelo, obtenção de perfis/diretrizes e gravação de QTOs e Psets;
- **NumPy:** operações vetoriais e geométricas;
- **Trimesh:** geometria de malhas triangulares, áreas, volumes e validação topológica básica;
- **Shapely:** operações sobre perfis poligonais no processamento;
- **IDS 1.0 / IfcTester:** verificação automatizada dos requisitos de informação (etapa separada do framework).

Os cálculos estão ajustados à representação `IfcSectionedSolidHorizontal` desse estudo. **O software não é um motor universal de quantificação IFC, não realiza validação geométrica independente, não automatiza orçamento SICRO nem certifica medições executivas.**

## 2. Fluxo de processamento

```text
IFC original de terceiros (obtido pelo pesquisador)
     │
     ▼
Seleção semântica: 76 vigas + 19 lajes
     │
     ▼
Leitura das seções e diretrizes IFC4X3_ADD2
     │
     ├── Vigas: área poligonal × comprimento; áreas laterais e testas
     └── Lajes: malha 3D; volume e áreas; teste 80 × 160 divisões
     │
     ▼
CSV de quantitativos (95 registros)
     │
     ▼
Cópia IFC enriquecida (95 NetVolume, 76 NetSurfaceArea, 3 NetArea)
     │
     ▼
Reabertura do IFC + auditoria de persistência (95 elementos)
     │
     └── Etapa separada: IfcTester + MESMO IDS v4 para original/enriquecido
```

## 3. Estrutura do repositório

```text
framework-openbim-ifc43-oae/
├── README.md
├── requirements.txt
├── CITATION.cff
├── LICENSE                          # MIT — conferir titularidade antes da publicação
├── .gitignore
├── MANIFESTO_SHA256.txt
├── codigo/
│   └── framework_ifc43_viadotto_v2.py
├── ids/
│   └── IDS_Viadotto_Acerno_Protocolo_Final_v4.ids
├── entrada/
│   └── README.md                      # instruções de obtenção, sem IFC
├── saida/
│   └── README.md                      # novas execuções locais, ignoradas no Git
├── resultados/
│   └── referencia_tcc_v2/
│       ├── README.md
│       ├── Viadotto_Acerno_Quantitativos.csv
│       ├── Viadotto_Acerno_Auditoria.csv
│       ├── RESUMO_DERIVADO.json
│       └── relatorios_ids/
│           ├── IDS_Original.html
│           ├── IDS_Enriquecido_v1.html
│           └── IDS_Enriquecido_v2.html
└── docs/
    ├── METODOLOGIA_E_ESCOPO.md
    ├── REPRODUTIBILIDADE.md
    ├── DIREITOS_AUTORAIS_E_FONTES.md
    ├── ALTERACOES_PARA_PUBLICACAO.md
    ├── PENDENCIAS_ANTES_PUBLICAR.md
    ├── PUBLICAR_NO_GITHUB.md
    ├── APENDICE_A_TCC.md
    ├── REFERENCIA_ABNT.md
    └── RELATORIO_VERIFICACOES.md
```

Os resultados da v1 servem exclusivamente como etapa histórica intermediária; **o código final distribuído é apenas a v2**.

## 4. Pré-requisitos

- **Python 3.11 de 64 bits**, utilizado como recomendação da execução histórica. Os comandos abaixo usam Windows PowerShell e o inicializador `py -3.11`; em Linux/macOS adapte o executável para `python3.11`.
- Acesso à internet na instalação inicial das bibliotecas.
- Disponibilidade do **modelo IFC original**, que deve ser obtido da fonte externa e colocado em `entrada/Viadotto_Acerno.ifc`. Leia [`entrada/README.md`](entrada/README.md) e confira o SHA-256.
- Bibliotecas listadas em [`requirements.txt`](requirements.txt): `ifcopenshell`, `numpy`, `trimesh`, `shapely`, `ifctester`.

**Versões de dependências:** não foi recuperado um `pip freeze` da máquina que produziu os resultados históricos; **não se presume nenhuma versão exata das bibliotecas**. O `requirements.txt` identifica somente as dependências necessárias. Para novos experimentos, registre as versões efetivamente instaladas (`pip freeze`) e documente eventuais diferenças.

### 4.1 Criar o ambiente virtual (PowerShell)

Primeiro, extraia o ZIP e **abra no VS Code a pasta raiz `framework-openbim-ifc43-oae`**. Todos os comandos seguintes são relativos a essa pasta. Se o terminal estiver na pasta que contém o repositório, use `cd .\framework-openbim-ifc43-oae` antes dos demais comandos.

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -c "import ifcopenshell, numpy, trimesh, shapely, ifctester; print('Dependencias OK')"
```

**Registro do ambiente:**

```powershell
.\.venv\Scripts\python.exe -m pip freeze > .\saida\ambiente_python.txt
```

Esse arquivo documenta **a nova instalação**, não as versões históricas utilizadas no TCC. Ele não será versionado em Git.

### 4.2 Executar o autoteste sintético

```powershell
.\.venv\Scripts\python.exe .\codigo\framework_ifc43_viadotto_v2.py --autoteste
```

Saída esperada: `AUTOTESTE OK: prismas, volumes, areas, prismaticidade e curvatura`.

O autoteste cobre rotinas sintéticas e **não testa integralmente o modelo de ponte**.

## 5. Preparar o IFC de entrada

O arquivo oficial de terceiros está publicamente localizável em [buildingSMART/IFC4.x-IF — Viadotto Acerno.zip](https://github.com/buildingSMART/IFC4.x-IF/blob/main/IFC-files/ACCA/Bridge-for-MINnD/Viadotto%20Acerno.zip); a atualização para `IFC4X3_ADD2` está documentada na [PR #148](https://github.com/buildingSMART/IFC4.x-IF/pull/148).

Como a autorização para redistribuição pública do IFC de terceiros, sobretudo de sua versão modificada, não foi confirmada, **nenhum `.ifc` acompanha este repositório**. Baixe o modelo diretamente da fonte, extraia o IFC correspondente, atribua-lhe localmente o nome `Viadotto_Acerno.ifc` e guarde uma cópia em `entrada/`.

Identidade do arquivo original efetivamente utilizado no experimento:

```text
SHA-256: 21fe8b26f0bb425aa250709005f795db06bfc98853a252d8dce97d58c2474e28
Tamanho: 32.993.144 bytes
Esquema: IFC4X3_ADD2
```

Conferir no PowerShell:

```powershell
Test-Path .\entrada\Viadotto_Acerno.ifc
(Get-FileHash .\entrada\Viadotto_Acerno.ifc -Algorithm SHA256).Hash.ToLower()
```

**Atenção:** não foi comprovado que o arquivo que pode ser baixado hoje é byte a byte idêntico ao utilizado no estudo; compare os hashes antes de afirmar reprodução exata.

## 6. Executar o experimento

Na raiz do repositório:

```powershell
.\.venv\Scripts\python.exe .\codigo\framework_ifc43_viadotto_v2.py --entrada .\entrada\Viadotto_Acerno.ifc --saida-dir .\saida\execucao_01 --cenario-formas convencional --subdivisoes 160 --limite-convergencia-pct 0.1 --taxa-vigas 150 --taxa-lajes 120
```

**Entradas:** `entrada/Viadotto_Acerno.ifc` e parâmetros no comando. O programa requer o IFC original, sem `NetVolume` oficial preexistente nos elementos selecionados. Não use um arquivo já enriquecido como entrada.

**Saídas criadas em `saida/execucao_01`:**

| Arquivo | Conteúdo |
|---|---|
| `Viadotto_Acerno_Quantitativos.csv` | Volume, áreas geométricas, cenários de fôrmas, aço exploratório, `GlobalId` e indicadores geométricos para 95 elementos |
| `Viadotto_Acerno_Enriquecido.ifc` | Cópia de modelo IFC com QTOs oficiais aplicáveis e Psets experimentais |
| `Viadotto_Acerno_Auditoria.csv` | Auditoria de persistência após reabertura do IFC gravado |
| `Viadotto_Acerno_Resumo.json` | Parâmetros, totais, ressalvas e identificadores SHA-256 da entrada/saída |

O código **não substitui saídas existentes por padrão**. Utilize uma nova pasta de saída para repetir o processamento. O JSON recém-gerado inclui caminhos absolutos da máquina onde foi executado; evite publicá-lo sem revisão de privacidade.

### 6.1 Parâmetros fundamentais preservados

| Argumento | Valor experimental padrão | Significado |
|---|---|---|
| `--entrada` | `Viadotto_Acerno.ifc` | IFC de entrada; informe caminho relativo ao invocá-lo em outra estrutura |
| `--saida-dir` | `Resultados_Framework_IFC43` | Pasta de saída; forneça uma nova em cada execução |
| `--cenario-formas` | `convencional` | Hipótese construtiva selecionada; opção alternativa `prelaje` |
| `--subdivisoes` | `160` | Discretização da malha de lajes; o código também calcula com 80 |
| `--limite-convergencia-pct` | `0.1` | Limite de diferença relativa em porcentagem (80 versus 160) |
| `--taxa-vigas` | `150.0` | Taxa hipotética de aço (kg/m³), não extraída de barras |
| `--taxa-lajes` | `120.0` | Taxa hipotética de aço (kg/m³), não extraída de barras |
| `--autoteste` | desligado | Testes sintéticos das funções geométricas |

O arquivo ainda expõe `--fonte-vigas`, `--fonte-lajes`, `--somente-csv`, `--permitir-outra-contagem` e `--substituir-saidas`. Essas opções **não devem ser acionadas para modificar ou forçar o experimento histórico**. Execute `--help` para a documentação exata do parser. A tolerância geométrica da análise de prismaticidade de lajes é **1×10⁻⁵ m**, definida internamente no código e não modificada no experimento.

## 7. Métodos de quantificação

### Vigas

A área da seção é calculada pelos vértices do perfil (fórmula poligonal de Gauss); o volume é obtido por `V = A_seção × L`, usando comprimento da diretriz retilínea e seções constantes. Para as vigas sem aberturas relacionais, `NetSurfaceArea = perímetro × comprimento + 2 × área da seção`, incluindo as extremidades. **`NetSurfaceArea` não equivale à área de fôrmas.**

### Lajes

O método recompõe uma malha triangular 3D a partir de duas seções e da diretriz `IfcGradientCurve`. Calcula volume e áreas de superfícies, exige malha fechada, orientação consistente e teste de refinamento 80/160 divisões. O `Qto_SlabBaseQuantities.NetArea` oficial somente é escrito quando a seção é constante e a malha demonstra uma extrusão retilínea sob tolerância de 0,00001 m. Apenas três das 19 lajes foram elegíveis; **não** houve preenchimento artificial para elevar a conformidade IDS.

### Fôrmas e aço

As áreas de fôrmas são cenários construtivos **simplificados**, sem abatimento automático das interfaces entre elementos, e não representam medição de serviços SICRO. O aço foi calculado por taxas exploratórias de 150 e 120 kg/m³, pois o modelo não contém armaduras individualizadas. **Esses resultados não são quantitativos executivos certificados.**

## 8. Enriquecimento informacional e auditoria

O código grava quantidades oficiais em `IfcElementQuantity`, utilizando `Qto_BeamBaseQuantities` e `Qto_SlabBaseQuantities`, `MethodOfMeasurement=BaseQuantities`, `IfcQuantityVolume` e `IfcQuantityArea`, com unidades SI explícitas. Registra `NetVolume` para todas as 95 peças, `NetSurfaceArea` para 76 vigas e `NetArea` somente para 3 lajes.

Dados suplementares são armazenados em `TCC_QuantificationMethod` e `TCC_SteelEstimate`. Para conferir a persistência, o framework reabre a cópia IFC e confere, por `GlobalId`, presença e tipos dos QTOs, unidades, valores e propriedades complementares. A auditoria confirma **gravação e rastreabilidade**, não exatidão física independente.

## 9. Aplicação da IDS — comparação antes/depois

O arquivo [`ids/IDS_Viadotto_Acerno_Protocolo_Final_v4.ids`](ids/IDS_Viadotto_Acerno_Protocolo_Final_v4.ids) contém quatro especificações E01 (vigas), E02 (lajes), E03a (comprimento das barras) e E03b (diâmetro de tipos de barras), distribuídas em seis requisitos. Os dois requisitos de armaduras permanecem não atendidos, pela ausência de barras/tipos.

Após concluir o processamento, execute separadamente o IfcTester **com o mesmo IDS**:

```powershell
.\.venv\Scripts\python.exe -m ifctester .\ids\IDS_Viadotto_Acerno_Protocolo_Final_v4.ids .\entrada\Viadotto_Acerno.ifc -r Html -o .\saida\execucao_01\IDS_Original.html
.\.venv\Scripts\python.exe -m ifctester .\ids\IDS_Viadotto_Acerno_Protocolo_Final_v4.ids .\saida\execucao_01\Viadotto_Acerno_Enriquecido.ifc -r Html -o .\saida\execucao_01\IDS_Enriquecido.html
```

O framework **não executa o IfcTester internamente**. A verificação IDS atesta conformidade de informações aos requisitos formalizados, não precisão independente do volume ou adequação integral à composição de custo SICRO.

## 10. Evidências históricas verificadas

Os resultados a seguir foram confrontados com os CSVs e os HTMLs recuperados do experimento, e não recalculados artificialmente para publicação:

| Indicador | Valor histórico |
|---|---:|
| Elementos processados | **95** (76 vigas + 19 lajes) |
| Volume de concreto das vigas | **2.012,760 m³** |
| Volume de concreto das lajes | **1.889,275 m³** |
| Volume total de concreto | **3.902,035 m³** |
| QTO `NetVolume` | **95** |
| QTO `NetSurfaceArea` | **76** |
| QTO `NetArea` | **3** |
| **Total de quantidades padronizadas** | **174** |
| Auditoria de persistência | **95/95 elementos** |
| IFC original — verificações IDS | **0/190** |
| IFC enriquecido v1 — verificações IDS | **95/190** |
| IFC enriquecido v2 — verificações IDS | **174/190 (91,58%)** |
| Requisitos integralmente atendidos na v2 | **3/6** |
| Especificações integralmente aprovadas na v2 | **1/4** |

**Atenção à interpretação:** 174/190 é percentual de **verificações individuais contabilizadas** para vigas e lajes; não implica que a IDS inteira tenha sido aprovada. Ausência de barras e tipos produz não atendimento das especificações obrigatórias E03a/E03b, sem checks individuais contabilizados para objetos inexistentes. O restante não atendido corresponde a 16 lajes sem `NetArea` oficial, por critério conservador de prismaticidade.

Os relatórios históricos estão em [`resultados/referencia_tcc_v2`](resultados/referencia_tcc_v2/README.md). O `RESUMO_DERIVADO.json` é uma consolidação documental **produzida na preparação do repositório**, não o JSON original da máquina do TCC.

## 11. Limitações e reprodutibilidade

1. O processamento é especializado no modelo e no conjunto de representações adotados, e não foi generalizado para quaisquer OAEs.
2. O IFC original e o IFC enriquecido v2 histórico estão ausentes do repositório por restrições de distribuição/recuperação, respectivamente. O IFC original pode ser obtido na fonte; sua identidade deve ser conferida.
3. Não foram recuperadas as versões exatas das dependências da execução histórica; a configuração Python 3.11 x64 é a referência documentada, não um lockfile.
4. Há testes geométricos sintéticos e de persistência dos QTOs, **sem referência independente que certifique exatidão dos volumes ou áreas**.
5. O vínculo com o SICRO constitui análise dos requisitos e critérios de medição; o código não extrai composições SICRO nem gera orçamento automático.
6. O IDS original possui dados de autoria/contato que foram preservados. Sua divulgação pública foi autorizada pelo usuário durante a preparação do pacote em 02/12/2026.

Veja [`docs/REPRODUTIBILIDADE.md`](docs/REPRODUTIBILIDADE.md) e [`docs/RELATORIO_VERIFICACOES.md`](docs/RELATORIO_VERIFICACOES.md).

## 12. Identidade científica, publicação e citação

A publicação pública deverá usar o **código-fonte experimental `v2` sem modificações** e o **IDS experimental `v4` sem modificações**. A etiqueta de distribuição `v1.0.0` representa a **primeira versão pública congelada do artefato**, não uma nova versão dos algoritmos. O arquivo [`MANIFESTO_SHA256.txt`](MANIFESTO_SHA256.txt) registra as identidades criptográficas dos arquivos.

- Para citar o framework, consulte [`CITATION.cff`](CITATION.cff) e [`docs/REFERENCIA_ABNT.md`](docs/REFERENCIA_ABNT.md).
- Para o texto do Apêndice A do TCC, consulte [`docs/APENDICE_A_TCC.md`](docs/APENDICE_A_TCC.md).
- Para publicar no GitHub e criar uma release, consulte [`docs/PUBLICAR_NO_GITHUB.md`](docs/PUBLICAR_NO_GITHUB.md).
- **Licença do código e da documentação autoral:** [`LICENSE`](LICENSE) (MIT, selecionada pelo usuário em 02/12/2026). **Antes de tornar público**, confirmar a titularidade e os direitos de eventuais colaboradores ou da UnB. A licença não cobre automaticamente o IFC de terceiros, as bibliotecas externas, os conteúdos de terceiros dos relatórios nem direitos preexistentes sobre o IDS de origem; consulte [`docs/DIREITOS_AUTORAIS_E_FONTES.md`](docs/DIREITOS_AUTORAIS_E_FONTES.md).

### Créditos e fontes

- **Modelo geométrico de terceiro:** ACCA software S.p.A., disponibilizado em contribuição à buildingSMART no repositório [IFC4.x-IF](https://github.com/buildingSMART/IFC4.x-IF/pull/148), cuja licença de redistribuição individual não foi confirmada.
- **IDS de origem:** especificação antecedente elaborada no ambiente ACCA usBIM.IDSeditor, adaptada para o protocolo do TCC.
- **Normas e ferramentas:** [buildingSMART IFC](https://www.buildingsmart.org/standards/bsi-standards/industry-foundation-classes/), [IDS](https://www.buildingsmart.org/standards/bsi-standards/information-delivery-specification-ids/), [IfcOpenShell/IfcTester](https://github.com/IfcOpenShell/IfcOpenShell), [NumPy](https://numpy.org/), [Trimesh](https://trimesh.org/), [Shapely](https://shapely.readthedocs.io/).

**Situação da execução nesta preparação:** o autoteste sintético passou; a execução completa do arquivo IFC com IfcOpenShell e a regeneração dos HTMLs IDS não foram realizadas no ambiente da preparação. O registro detalhado encontra-se em `docs/RELATORIO_VERIFICACOES.md`.
