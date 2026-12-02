# Protocolo de reprodução do experimento

## 1. Dados e integridade

1. Baixe o IFC original na fonte descrita em [`entrada/README.md`](../entrada/README.md).
2. Coloque `entrada/Viadotto_Acerno.ifc` e compare seu SHA-256 ao arquivo original do estudo (identificador em `MANIFESTO_SHA256.txt`). O modelo local de referência NÃO está redistribuído neste repositório.
3. Confira os hashes de `codigo/framework_ifc43_viadotto_v2.py` e `ids/IDS_Viadotto_Acerno_Protocolo_Final_v4.ids` usando `Get-FileHash` no PowerShell.
4. Execute o código SEM alterar parâmetros, filtros, tolerâncias ou o IDS.

## 2. Dependências

O histórico recomenda Python 3.11 x64 e nomeia as bibliotecas `ifcopenshell`, `numpy`, `trimesh`, `shapely`, `ifctester`. **Não há `pip freeze` ou instalação experimental histórica recuperável, portanto suas versões exatas são desconhecidas.** `requirements.txt` expressa dependências diretas, sem inventar versões fixadas.

Em PowerShell na raiz do repositório:

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip freeze > .\ambiente_python.txt
.\.venv\Scripts\python.exe .\codigo\framework_ifc43_viadotto_v2.py --autoteste
```

O arquivo `ambiente_python.txt` contém as versões **da nova instalação** e não deve ser rotulado como ambiente histórico do TCC. Salve sua cópia fora do repositório ou na pasta ignorada `saida/`.

## 3. Processamento

```powershell
.\.venv\Scripts\python.exe .\codigo\framework_ifc43_viadotto_v2.py --entrada .\entrada\Viadotto_Acerno.ifc --saida-dir .\saida\execucao_01 --cenario-formas convencional --subdivisoes 160 --limite-convergencia-pct 0.1 --taxa-vigas 150 --taxa-lajes 120
```

Espera-se seleção de 76 vigas e 19 lajes para o mesmo arquivo IFC. O script não sobrescreve saídas existentes; escolha `execucao_02` na segunda execução. Nunca use o IFC enriquecido como entrada. Não altere a opção `--permitir-outra-contagem` para forçar a reprodução do experimento.

## 4. Verificação pelo mesmo IDS

```powershell
.\.venv\Scripts\python.exe -m ifctester .\ids\IDS_Viadotto_Acerno_Protocolo_Final_v4.ids .\entrada\Viadotto_Acerno.ifc -r Html -o .\saida\execucao_01\IDS_Original.html
.\.venv\Scripts\python.exe -m ifctester .\ids\IDS_Viadotto_Acerno_Protocolo_Final_v4.ids .\saida\execucao_01\Viadotto_Acerno_Enriquecido.ifc -r Html -o .\saida\execucao_01\IDS_Enriquecido.html
```

Os relatórios originais permanecem preservados em `resultados/referencia_tcc_v2/relatorios_ids`. Não renomeie um modelo enriquecido de versão diferente para fazê-lo parecer o IFC histórico v2.

## 5. Critérios de comparação

Compare quantidades, totais e `GlobalId` dos CSVs; leia o relatório de auditoria e compare 0/190 e 174/190 checks. A execução histórica apresentou 3/6 requisitos integralmente atendidos e 1/4 especificações aprovadas. Se os resultados divergirem, anote hash do IFC, versões das bibliotecas, Python e logs. Não ajustá-los para coincidir com as contagens publicadas.

## 6. Limite do que é reproduzível hoje

- **Disponíveis:** fonte do framework, IDS congelado, quantitativos v2, auditoria v2 e HTMLs originais de avaliação.
- **Não recuperados:** IFC enriquecido v2 exato e `Viadotto_Acerno_Resumo.json` exato; a nova execução os pode gerar, mas com hash diferente e metadados próprios.
- **Não recuperado:** inventário original completo das versões do ambiente Python, de modo que uma instalação atualizada não garante resultados idênticos bit a bit.
