# Procedimento detalhado: publicar no GitHub e criar a release v1.0.0

## Antes de tornar público

1. Leia `docs/PENDENCIAS_ANTES_PUBLICAR.md` e `docs/DIREITOS_AUTORAIS_E_FONTES.md`.
2. A licença **MIT** foi selecionada pelo usuário e o arquivo [`LICENSE`](../LICENSE) foi preparado. **Confirme a titularidade do código e dos materiais autorais, os créditos e possíveis direitos de colaboradores/UnB antes do repositório ser público.** Na dúvida, crie-o como privado e não publique release até resolver a pendência.
3. A divulgação do e-mail de autoria no IDS foi **autorizada pelo usuário em 02/12/2026**. O arquivo experimental segue inalterado. Não modifique o IDS e simultaneamente o apresente como idêntico ao usado no TCC.
4. Verifique `git status` e confira que NENHUM `*.ifc`, `.venv`, arquivo `saida/execucao_*` ou outro dado restrito foi adicionado.

## Método A — interface do GitHub

1. Entre em https://github.com/ e clique em `+` → `New repository`.
2. Sugestão de nome: `framework-openbim-ifc43-oae`. Descrição: `Framework experimental de verificação de requisitos de informação e enriquecimento IFC 4.3 para OAEs — TCC/UnB`.
3. Escolha `Public` apenas depois de resolver as pendências e **não** marque inicialização automática de README/licença/gitignore, pois estes arquivos já existem localmente.
4. Crie o repositório. Na página inicial vazia, escolha `uploading an existing file` ou `Add file` → `Upload files`; envie os **arquivos e pastas contidos dentro** de `framework-openbim-ifc43-oae`, não o ZIP como único arquivo.
5. Confira a presença de `.gitignore` e `CITATION.cff`; alguns sistemas ocultam arquivos começados por ponto no Explorador, então verifique o commit final. O método de linha de comando abaixo é mais confiável para preservar toda a árvore.
6. Utilize uma mensagem como `Publica artefato experimental do TCC (candidato v1.0.0)` e finalize `Commit changes`.
7. Confirme que os relatórios HTML e os CSVs estão disponíveis e nenhum IFC foi incluído.

## Método B — VS Code / Git (preferencial)

Abra o terminal na raiz da pasta extraída do ZIP, **após confirmar titularidade e revisar os dados**, e execute:

```powershell
git init
git branch -M main
git add .
git status
# CONFIRA OS ARQUIVOS E OS DIREITOS ANTES DE CONTINUAR:
git commit -m "Publica artefato experimental do TCC"
git remote add origin https://github.com/SEU_USUARIO/framework-openbim-ifc43-oae.git
git push -u origin main
```

O repositório remoto deve ter sido criado antes, preferencialmente vazio. Substitua `SEU_USUARIO` pelo login real. Caso Git solicite identidade, configure nome e e-mail de commit conforme sua preferência de privacidade; use o endereço `noreply` disponibilizado pelo GitHub, se desejar. **Não copie instruções de token, senha ou credencial para arquivos versionados.**

## Identificar a release v1.0.0

O nome público `v1.0.0` representa o **primeiro lançamento do artefato experimental já concluído**, cujo **código interno continua denominado `v2`** e cujo IDS permanece **v4**. Não significa que o algoritmo tenha sido atualizado. Esta correspondência está registrada em `docs/ALTERACOES_PARA_PUBLICACAO.md`.

### Pela interface do GitHub

1. Confirme que o commit do código corresponde ao hash informado em `MANIFESTO_SHA256.txt`.
2. No repositório, entre em `Releases` → `Draft a new release`.
3. Em `Choose a tag`, digite `v1.0.0` e selecione `Create new tag on publish` (a partir de `main` no commit conferido).
4. Título recomendado: `v1.0.0 — artefato experimental do TCC/UnB`.
5. Em descrição, destaque: fonte v2 e IDS v4 **inalterados**; 95 elementos; 174/190 verificações; modelo IFC de terceiros não redistribuído; versões históricas de bibliotecas desconhecidas.
6. Confira que a release **não anexa IFCs** e clique em `Publish release`.
7. Copie a URL real da release e preencha o Apêndice A, a referência ABNT e, se pertinente, `CITATION.cff`. Considere que mudanças no CFF após a publicação geram novo commit e **não alteram retroativamente** os arquivos da tag: idealmente configure metadados e licença antes de criar a tag.

### Por terminal Git (opcional)

```powershell
git tag -a v1.0.0 -m "Artefato experimental TCC/UnB: framework v2 e IDS v4"
git push origin v1.0.0
```

Depois, publique a release via interface, selecionando o tag existente. O tag deve apontar para o commit auditado.

### Citação e arquivamento permanente

Após a publicação, o botão `Cite this repository` poderá ser oferecido pelo GitHub com base no `CITATION.cff`. Se for necessário DOI, faça isso apenas por um serviço de arquivamento legítimo, como Zenodo, e registre o DOI real; não invente endereços permanentes.

Fontes: https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository ; https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository ; https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files
