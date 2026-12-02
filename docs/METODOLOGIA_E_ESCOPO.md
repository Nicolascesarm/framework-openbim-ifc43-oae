# Metodologia computacional preservada (versão experimental v2)

A fonte primária é `codigo/framework_ifc43_viadotto_v2.py`, preservada byte a byte. Este documento é descritivo e não substitui a implementação.

## Seleção e representação

O código utiliza IfcOpenShell e seleciona as ocorrências `IfcBeam/GIRDER_SEGMENT` contidas em `IfcBridgePart/SUPERSTRUCTURE` e as `IfcSlab/FLOOR` contidas em `IfcBridgePart/DECK`. Exige, por padrão, 76 vigas e 19 lajes. A quantificação explora `IfcSectionedSolidHorizontal` com exatamente duas seções e duas posições. Não interpreta generalizadamente todos os esquemas e representações IFC.

## Vigas

Para diretriz `IfcPolyline` retilínea de dois pontos e seção transversal constante, computa a área do polígono pela fórmula de Gauss (*shoelace*), o comprimento do eixo e `V = A_seção × L`. Para vigas sem `IfcRelVoidsElement`, a área geométrica de superfície adotada é `NetSurfaceArea = perímetro da seção × comprimento + 2 × área da seção`. O método não comprova ausência de outros tipos de recorte geométrico.

## Lajes

Para `IfcGradientCurve`, o código faz uma reconstrução tridimensional experimental (`IfcSectionedSolidHorizontal`). A orientação da diretriz do estudo é invertida para `inicio_maior_X`, com quadro transversal/vertical; interpola-se linearmente a seção entre as duas posições. Com 160 subdivisões (padrão), constroem-se faces triangulares e tampas da malha. A biblioteca Trimesh calcula o volume e as áreas das faces.

Verificações: malha fechada, orientada e volumetricamente válida; confronto entre 80 e 160 subdivisões por desvio relativo, com limite de **0,1%**. Esse ensaio verifica estabilidade em relação ao refinamento, **não exatidão geométrica independente**.

## Aplicabilidade de `NetArea`

O preenchimento de `Qto_SlabBaseQuantities.NetArea` exige, além da inexistência de aberturas `IfcRelVoidsElement`, seções constantes e anéis intermediários relacionados por translação retilínea dentro da tolerância **1×10⁻⁵ m**. Somente três lajes satisfizeram o critério. As demais áreas geométricas continuam nos metadados experimentais, sem preencher indevidamente um QTO oficial.

## Estimativas complementares

Cenário convencional de fôrmas: superfícies inferiores e laterais. Cenário com pré-lajes: hipótese específica implementada no código. Não há desconto automático de superfícies em contato e não há aplicação integral de critérios SICRO. O aço é apenas uma estimativa por taxas de **150 kg/m³ nas vigas** e **120 kg/m³ nas lajes**, sem modelagem de barras ou detalhamento executivo.

## Enriquecimento informacional

O algoritmo grava `Qto_BeamBaseQuantities` e `Qto_SlabBaseQuantities` em `IfcElementQuantity`, com `MethodOfMeasurement=BaseQuantities` e unidades SI explícitas. Registra 95 `NetVolume`, 76 `NetSurfaceArea` e 3 `NetArea`, além de `TCC_QuantificationMethod` e `TCC_SteelEstimate` para estimativas e metadados que NÃO devem ser confundidos com quantidades oficiais.

## Persistência e conformidade

O IFC gerado é reaberto para conferência por `GlobalId`, tipagem/unidade/valor das quantidades e conteúdo dos Psets. O IDS v4 é aplicado **separadamente** pelo IfcTester, sem adaptação às saídas. O IDS avalia presença e adequação formal de requisitos, não substitui auditoria geométrica independente e não orça serviços SICRO.

## Limitações técnicas

A implementação está limitada às representações, seleção, tipologias e hipóteses do modelo de estudo. Os resultados não são medições executivas certificadas, nem cálculos universais para quaisquer IFC. Nenhuma execução deve alterar o conjunto de requisitos para aumentar artificialmente a conformidade. O conjunto de armaduras individualizadas não está presente e os requisitos IDS de comprimento/diâmetro permanecem não atendidos.
