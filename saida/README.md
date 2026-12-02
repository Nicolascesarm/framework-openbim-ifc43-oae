# Saídas locais de novas execuções

Use esta pasta somente para resultados produzidos na máquina do pesquisador.

Exemplo:

```text
saida/execucao_01/
├── Viadotto_Acerno_Quantitativos.csv
├── Viadotto_Acerno_Enriquecido.ifc
├── Viadotto_Acerno_Auditoria.csv
├── Viadotto_Acerno_Resumo.json
├── IDS_Original.html                    (gerado separadamente pelo IfcTester)
└── IDS_Enriquecido.html                 (gerado separadamente pelo IfcTester)
```

O diretório `saida/` é ignorado pelo Git, à exceção deste README, pois pode conter um IFC derivado de terceiro e caminhos absolutos no JSON. O conteúdo em `resultados/referencia_tcc_v2/` é o registro histórico do TCC, não é uma saída desta máquina.
