# Registro de alterações — empacotamento candidato à release v1.0.0

**Código computacional:** NENHUMA alteração. O arquivo `framework_ifc43_viadotto_v2.py` foi copiado byte a byte do artefato final identificado, SHA-256 `7110db55eaf56ba4ebea65b271b68112deaa8030dc2e1fbea9d22284048194f2`. Não houve correção de comentários, importações, caminhos padrão, parâmetros, tolerâncias, algoritmos ou tratamentos de erro.

**IDS:** NENHUMA alteração. O IDS v4 preserva SHA-256 `f8bd69d6987f9ca4c73b4881e9b7a2d1acc7e58f59b76c3a341fa6d69287db29` e não foi flexibilizado para elevar conformidade.

| Operação | Classificação | Efeito sobre cálculo |
|---|---|---|
| Cópia do código para `codigo/` | Movimentação de arquivo, sem modificação de bytes | Nenhum |
| Cópia do IDS para `ids/` | Movimentação, sem modificação de bytes | Nenhum |
| Cópia dos CSVs e HTMLs de execução histórica | Preservação de evidência (alguns nomes de arquivo de HTML normalizados) | Nenhum |
| Novo `README.md` e documentação em `docs/` | Documentação para terceiros | Nenhum |
| Novo `requirements.txt` | Lista das cinco dependências diretas, **sem atribuir versões históricas desconhecidas** | Nenhum no algoritmo; versões instaladas podem afetar resultados |
| Novo `.gitignore` | Segurança de publicação; ignora IFCs e saídas locais | Nenhum |
| Novo `CITATION.cff` | Metadados citáveis; v1.0.0 é identificação de publicação proposta | Nenhum |
| `LICENSE` (MIT, 2026) | Licença selecionada pelo usuário em 02/12/2026; **titularidade ainda sujeita a confirmação antes da divulgação pública**. Substitui `LICENSE_PROPOSTA_MIT.txt`. | Nenhum |
| `RESUMO_DERIVADO.json` | Consolidação nova, com proveniência declarada, baseada nos CSVs/HTMLs originais | Nenhum |
| IFC original e enriquecido omitidos | Restrição cautelar de redistribuição | Requer obtenção do original pelo interessado |
| Verificação SHA-256 e autoteste | Verificação documental/sintética de integridade e executabilidade | Nenhuma alteração |

**Adendo documental de 02/12/2026:** atualizado `README.md`, `docs/DIREITOS_AUTORAIS_E_FONTES.md`, `docs/PENDENCIAS_ANTES_PUBLICAR.md`, `docs/PUBLICAR_NO_GITHUB.md`, `docs/RELATORIO_VERIFICACOES.md` e este registro para refletir as decisões de licença MIT e consentimento do contato de autoria no IDS. O arquivo `LICENSE_PROPOSTA_MIT.txt` foi retirado e substituído pelo texto padrão MIT em `LICENSE`, com ano 2026 e titular identificado nos metadados. O `MANIFESTO_SHA256.txt` foi refeito em razão das mudanças documentais. Nenhuma linha do código Python, byte do IDS, CSV ou HTML de referência foi alterada.

As opções de entrada/saída **já eram parametrizadas** no código (`--entrada` e `--saida-dir`); não foi necessária a substituição de caminhos absolutos no código. O texto de exemplo na docstring original cita um nome de arquivo antigo, mas foi mantido para preservar os bytes; utilize os comandos do README, que apontam para o arquivo real.

Os arquivos dos relatórios intermediários são preservados para análise histórica e **não** são tratados como o modelo enriquecido v2 definitivo.
