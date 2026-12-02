# Relatório de verificações de preparação — 01/12/2026

## 1. Identificação da versão

- Framework final recuperado: `framework_ifc43_viadotto_v2.py`; SHA-256 `7110db55eaf56ba4ebea65b271b68112deaa8030dc2e1fbea9d22284048194f2`.
- IDS final recuperado: `IDS_Viadotto_Acerno_Protocolo_Final_v4.ids`; SHA-256 `f8bd69d6987f9ca4c73b4881e9b7a2d1acc7e58f59b76c3a341fa6d69287db29`.
- Copiados sem alteração de bytes. O código é idêntico ao arquivo recuperado e à versão presente no pacote de divulgação de novembro de 2026. Não existe evidência de outro código de processamento posterior usado para a avaliação final.
- HTML final recuperado: `IDS_Enriquecido(1).html`, renomeado somente no destino para `IDS_Enriquecido_v2.html`; SHA-256 `9ded6961e3d4c124cefa1c644def028c061a727f20333ac544345e6e6a44df70`.
- IFC enriquecido `Viadotto_Acerno_Enriquecido.ifc` recuperado refere-se à versão intermediária, **não à versão final v2**, e foi excluído.

## 2. Testes efetivamente realizados no ambiente de preparação

| Teste | Status/resultado |
|---|---|
| Compilação sintática Python (fonte original) | PASSOU |
| `python codigo/framework_ifc43_viadotto_v2.py --autoteste` | PASSOU — `AUTOTESTE OK: prismas, volumes, areas, prismaticidade e curvatura` |
| IDS v4: XML bem-formado (`ElementTree`) | PASSOU — **não equivale** à validação integral XSD/IDS |
| `CITATION.cff`: leitura YAML e campos mínimos | PASSOU — não equivale a uma validação completa do esquema CFF |
| CSV de quantitativos: contagem de linhas e `GlobalId` único | PASSOU — 95 linhas, 76 vigas, 19 lajes |
| Quantidades oficiais registradas nos CSVs | PASSOU — NetVolume=95, NetSurfaceArea=76, NetArea=3 (total 174) |
| Soma de volumes a partir do CSV | PASSOU — 2012.759837266 m³ (vigas) + 1889.274715904 m³ (lajes) = 3902.034553171 m³ |
| Auditoria histórica: 95 linhas conformes, GlobalId coincidente | PASSOU — 95/95; status das áreas {'CONFORME': 79, 'NAO_APLICAVEL': 16} |
| HTMLs: extração de resumos do IfcTester | PASSOU — original 0/190; v1 95/190; v2 174/190; 3/6 requisitos; 1/4 especificações |
| SHA-256: comparação de fontes e resultados preservados | PASSOU — identidade byte a byte em código, IDS, dois CSVs e três HTMLs |
| Caminhos absolutos no código-fonte | Nenhuma dependência rígida identificada: entrada/saída parametrizáveis por `--entrada`, `--saida-dir` |
| Scan básico de privacidade | IDS contém e-mail de autoria em metadados, **preservado**. Divulgação expressamente autorizada pelo usuário em 02/12/2026. HTMLs têm créditos padronizados do IfcTester. |
| ZIP | Gerado e checado quanto à integridade do conteúdo; `MANIFESTO_SHA256.txt` lista arquivos preservados e novos. |

**Ambiente utilizado nos testes sintéticos:** Python `3.13.5` em Linux, com bibliotecas numéricas presentes. O estudo foi preparado anteriormente para **Python 3.11 x64 no Windows**. O autoteste atual **não demonstra reprodução integral na plataforma histórica**.

## 3. Testes NÃO executados / limitações

- **Não executados:** abertura e processamento completos do IFC com IfcOpenShell neste ambiente — a biblioteca não está instalada; processamento geométrico, geração de IFC v2 e nova auditoria de persistência não foram reproduzidos aqui.
- **Não executados:** aplicação efetiva do IDS por IfcTester a modelos IFC (IfcTester não instalado); os HTMLs recuperados foram inspecionados sem regeneração.
- **Não executada:** validação completa do XML IDS contra o esquema XSD oficial; apenas leitura estrutural/XML bem-formado.
- **Não executada:** comparação geométrica independente com software de referência.
- **Não obtidas:** as versões exatas das bibliotecas empregadas na execução histórica, `Viadotto_Acerno_Resumo.json` original e o arquivo IFC enriquecido v2 histórico.
- **Não demonstrada:** identidade byte a byte entre o IFC original local e o ZIP atualizado no servidor de origem (a URL pública da ACCA/buildingSMART foi identificada, mas a equivalência de SHA-256 não foi estabelecida).
- **Pendente:** confirmação de titularidade antes de publicar a licença MIT e autorização de redistribuição de conteúdos de terceiros (incluindo o IFC externo). **Resolvidos por manifestação do usuário em 02/12/2026:** escolha da MIT e consentimento para o e-mail do IDS, mantendo os arquivos experimentais intactos.

## 4. Interpretação

A conformidade IDS documentada atesta atendimento dos requisitos formalizados, e a auditoria documentada atesta persistência dos valores no IFC enriquecido usado na execução anterior. **Esses documentos não comprovam exatidão geométrica independente e não permitem inferir que um reprocessamento com dependências atualizadas terá hashes idênticos.**

## 5. Revisão documental para seleção da MIT — 02/12/2026

- Licença padrão MIT incluída como `LICENSE`, removendo o aviso de proposta e preenchendo ano/titular conforme os dados do próprio artefato. **Publicação sob MIT condicionada à confirmação da titularidade.**
- Registro expresso da autorização do usuário para manter o e-mail original no IDS. Nenhum metadado do IDS foi editado.
- O arquivo experimental `framework_ifc43_viadotto_v2.py` e a especificação `IDS_Viadotto_Acerno_Protocolo_Final_v4.ids` continuam com os SHA-256 históricos.
- O manifesto SHA-256 foi regenerado porque houve alterações em arquivos documentais; o próprio manifesto é excluído de sua lista para evitar autorreferência.
- As limitações da seção 3 e os testes realizados na primeira preparação continuam aplicáveis.
