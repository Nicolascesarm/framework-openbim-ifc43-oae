# Direitos autorais, licenças e créditos

## Código do TCC

**Decisão registrada em 02/12/2026:** o usuário selecionou a licença **MIT** para os materiais autorais de sua titularidade e solicitou o arquivo `LICENSE`. O texto licenciante padrão foi preparado com o ano **2026** e a identificação **Nícolas César Marques Leite**, recuperada dos metadados do IDS; essa identificação deve ser confirmada pelo(s) titular(es). **Antes do envio público, verificar a titularidade e eventuais direitos de colaboradores ou da UnB.** A seleção não é prova dessa titularidade. O arquivo `LICENSE` expressa a licença a ser publicada após essa verificação; ele não confere direitos sobre obras de terceiros. O escopo pretendido é o código-fonte original e a documentação autoral na extensão dos direitos efetivamente detidos; não são licenciados por esse ato os IFCs de terceiros, as bibliotecas externas, conteúdos de terceiros de relatórios HTML ou componentes preexistentes do IDS original.

## Modelo IFC — ACCA / buildingSMART

O arquivo original foi identificado no histórico do TCC como modelo do Viadotto Acerno, com cabeçalho `ACCA - usBIM` e `ACCA software S.p.A.`. Há uma fonte pública na contribuição [Viadotto Acerno.zip](https://github.com/buildingSMART/IFC4.x-IF/blob/main/IFC-files/ACCA/Bridge-for-MINnD/Viadotto%20Acerno.zip) e contexto na [PR #148](https://github.com/buildingSMART/IFC4.x-IF/pull/148). O repositório ser público não prova autorização para redistribuição pelo pesquisador, muito menos do IFC **modificado**. **Por prudência, os IFCs original e enriquecido estão omitidos**. O hash local do modelo original é divulgado para autenticação; sua correspondência byte a byte com a fonte remota não foi demonstrada.

Em outros repositórios de especificação da buildingSMART encontram-se condições CC BY-ND 4.0 para determinados conteúdos; isso **não autoriza automaticamente a adaptação/redistribuição deste modelo** nem deve ser confundido com a licença do código.

## Bibliotecas externas

As dependências são instaladas pelos usuários, **não redistribuídas** no ZIP. Licenças verificadas em fontes oficiais:

| Biblioteca | Licença declarada | Fonte |
|---|---|---|
| IfcOpenShell e IfcTester | LGPL-3.0-or-later | https://github.com/IfcOpenShell/IfcOpenShell |
| NumPy | BSD-3-Clause | https://github.com/numpy/numpy/blob/main/doc/source/license.rst |
| Trimesh | MIT | https://github.com/mikedh/trimesh/blob/main/LICENSE.md |
| Shapely | BSD-3-Clause | https://github.com/shapely/shapely/blob/main/pyproject.toml |

A existência de bibliotecas copyleft fraco (LGPL) **não implica automaticamente** que o código de aplicação Python, que as usa como dependências externas, precise adotar a mesma licença; obrigações de cada dependência permanecem aplicáveis conforme sua distribuição efetiva.

## IDS e relatórios

O IDS v4 foi criado/adaptado no contexto do trabalho a partir de um IDS antecedente elaborado em `usBIM.IDSeditor`; esta relação deve ser creditada no texto acadêmico. O arquivo IDS contém, em metadados originais, **nome e e-mail pessoal do autor**, preservados integralmente para manter a identidade criptográfica. Em **02/12/2026**, o usuário **autorizou expressamente manter o e-mail original na distribuição pública**. Nenhuma versão sanitizada foi produzida. Essa autorização não substitui a verificação da titularidade das partes derivadas de terceiros.

Os relatórios HTML históricos contêm o cabeçalho de licença e créditos do **IfcTester**, mantidos sem remoção. Avalie também as condições de eventual redistribuição dos relatórios gerados pela ferramenta e evite atribuir o HTML original inteiramente ao autor do TCC.

## Condição de publicação

A validação dos direitos de distribuição cabe ao(s) titular(es). A escolha da MIT e a autorização para publicar o contato foram informadas pelo usuário, sem alterar o conteúdo do IDS ou do código. Este material não constitui parecer jurídico. Recomenda-se documentar uma eventual permissão obtida da ACCA/buildingSMART se futuramente for desejável distribuir os IFCs no próprio repositório.
