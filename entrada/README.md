# Modelo de entrada — obtenção externa obrigatória

O repositório **não inclui** o modelo `Viadotto_Acerno.ifc` nem o IFC enriquecido derivado, pois não foi identificada uma autorização clara para que o autor deste TCC os redistribua em novo repositório público.

## Fonte identificada

- ACCA software S.p.A., contribuição de Michelangelo no repositório público buildingSMART IFC4.x-IF.
- Modelo no repositório de origem: [Viadotto Acerno.zip](https://github.com/buildingSMART/IFC4.x-IF/blob/main/IFC-files/ACCA/Bridge-for-MINnD/Viadotto%20Acerno.zip).
- Contexto da versão IFC4X3_ADD2: [pull request #148](https://github.com/buildingSMART/IFC4.x-IF/pull/148), incorporado em 04/06/2024.

Baixe o modelo diretamente do detentor/repositório de origem e cumpra suas condições de uso. **Não foi possível demonstrar que o arquivo local de estudo é byte a byte idêntico à versão atualmente hospedada nessa fonte.**

Após a obtenção, extraia o IFC correspondente e coloque uma cópia nesta pasta com o nome exatamente `Viadotto_Acerno.ifc`.

**Identificador do arquivo ORIGINAL efetivamente empregado no estudo, conferido neste ambiente:**

```text
SHA-256 21fe8b26f0bb425aa250709005f795db06bfc98853a252d8dce97d58c2474e28
Nome   Viadotto_Acerno.ifc
Tamanho 32.993.144 bytes
Esquema IFC4X3_ADD2
```

Windows PowerShell:

```powershell
(Get-FileHash .\entrada\Viadotto_Acerno.ifc -Algorithm SHA256).Hash.ToLower()
```

Se o SHA-256 diferir, **não considere a reprodução byte a byte garantida**. O arquivo hospedado na fonte pode ter sido atualizado; documente a diferença e confira sua compatibilidade antes da execução. Não force modificações no código ou no IDS para compensar resultados divergentes.

Os IFCs são ignorados por `.gitignore` para evitar sua inclusão acidental em commits.
