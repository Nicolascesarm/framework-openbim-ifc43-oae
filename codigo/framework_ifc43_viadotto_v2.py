#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Framework experimental openBIM para quantificacao e enriquecimento IFC 4.3.

Pipeline integral: IFC original -> selecao semantica -> volume (m3), superficies
geometricas e cenarios de formas (m2), aco estimado por taxa (kg) -> CSV ->
QTOs padronizados NetVolume e NetSurfaceArea (vigas), NetArea condicional
(lajes prismaticas) -> auditoria de persistencia e resumo JSON.

IMPLEMENTACAO ESPECIFICA DO ESTUDO DE CASO VIADOTTO ACERNO:
  * IfcBeam GIRDER_SEGMENT em SUPERSTRUCTURE: 2 secoes iguais, IfcPolyline reta.
  * IfcSlab FLOOR em DECK: 2 secoes, IfcGradientCurve e orientacao experimental
    maior-X + transversal_vertical, com malha reconstruida de 160 intervalos.
  * Faces de formas sao calculadas por hipotese e NAO representam automaticamente
    medicao de servicos SICRO. Sem subtrair contato entre elementos.
  * Aco e estimado com taxa externa; nao ha detalhamento de armaduras.
  * NetVolume e valor experimental adotado, nao medicao executiva certificada.
  * NetSurfaceArea e area geometrica completa das vigas (inclui testas),
    e nao a area de formas. Checa-se a ausencia de aberturas relacionais.
  * NetArea de lajes SOMENTE se a malha demonstrar prisma retilineo com
    secao transversal constante e sem aberturas; demais casos ficam ausentes.
  * IDS devera ser aplicado separadamente a IFC original e enriquecido.

Para uso: python framework_ifc43_viadotto.py --entrada Viadotto_Acerno.ifc
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Polygon

REF_VIGAS_M3 = 2012.75983731
REF_LAJES_3D_M3 = 1889.27471592
REF_FORMAS_CONV_M2 = 24023.52


# --- METODOS GEOMETRICOS: lajes (refatorados dos pilotos) ---

def transformar_pontos(pontos, operador):
    if operador is None:
        raise ValueError("IfcDerivedProfileDef sem Operator")
    if not operador.is_a("IfcCartesianTransformationOperator2D"):
        raise ValueError("Operador 2D nao suportado: " + operador.is_a())
    origem = tuple(float(v) for v in operador.LocalOrigin.Coordinates)
    if len(origem) != 2:
        raise ValueError("Origem do operador nao e 2D")
    a1 = tuple(float(v) for v in operador.Axis1.DirectionRatios) if operador.Axis1 else (1., 0.)
    a2 = tuple(float(v) for v in operador.Axis2.DirectionRatios) if operador.Axis2 else (-a1[1], a1[0])
    def unitario(v):
        norma = math.hypot(*v)
        if norma < 1e-12:
            raise ValueError("Eixo do operador degenerado")
        return (v[0]/norma, v[1]/norma)
    a1, a2 = unitario(a1), unitario(a2)
    if abs(a1[0]*a2[0] + a1[1]*a2[1]) > 1e-7:
        raise ValueError("Eixos do operador nao ortogonais; exige interpretacao adicional")
    escala1 = float(operador.Scale) if operador.Scale is not None else 1.0
    escala2 = escala1
    if operador.is_a("IfcCartesianTransformationOperator2DnonUniform"):
        escala2 = float(operador.Scale2) if operador.Scale2 is not None else escala1
    if not (math.isfinite(escala1) and math.isfinite(escala2) and escala1*escala2 != 0.0):
        raise ValueError("Escala invalida no perfil")
    return [
        (origem[0] + a1[0]*escala1*x + a2[0]*escala2*y,
         origem[1] + a1[1]*escala1*x + a2[1]*escala2*y)
        for x, y in pontos
    ]


def pontos_perfil(perfil):
    """Extrai vertices 2D com correspondencia de indices e validacao de segmentos."""
    if perfil.is_a("IfcDerivedProfileDef"):
        return transformar_pontos(pontos_perfil(perfil.ParentProfile), perfil.Operator)
    if not perfil.is_a("IfcArbitraryClosedProfileDef") or perfil.is_a("IfcArbitraryProfileDefWithVoids"):
        raise ValueError("Perfil nao suportado ou com furos: " + perfil.is_a())
    curva = perfil.OuterCurve
    if not curva.is_a("IfcIndexedPolyCurve") or not curva.Points.is_a("IfcCartesianPointList2D"):
        raise ValueError("Perfil nao definido por IfcIndexedPolyCurve com pontos 2D")
    pontos = [tuple(map(float, p)) for p in curva.Points.CoordList]
    if len(pontos) < 3 or any(len(p) != 2 for p in pontos):
        raise ValueError("Lista de pontos 2D invalida")
    if curva.Segments:
        arestas = []
        for seg in curva.Segments:
            if not seg.is_a("IfcLineIndex"):
                raise ValueError("Perfil tem arco; tratar separadamente")
            conteudo = getattr(seg, "wrappedValue", None)
            if conteudo is None:
                # Algumas versoes de IfcOpenShell expõem o LIST em seg[0].
                conteudo = seg[0] if hasattr(seg, "__getitem__") else None
            if not isinstance(conteudo, (tuple, list)) or len(conteudo) != 2:
                raise ValueError("Segmento nao e aresta simples com dois indices")
            arestas.append(tuple(map(int, conteudo)))
        esperadas = [(i+1, i+2) for i in range(len(pontos)-1)] + [(len(pontos), 1)]
        if arestas != esperadas:
            raise ValueError("Conectividade diferente da ordem de vertices; revisar")
    # Rejeita vertices consecutivos iguais; o modelo original nao os possui.
    if any(math.dist(a,b) < 1e-12 for a,b in zip(pontos,pontos[1:]+pontos[:1])):
        raise ValueError("Perfil com arestas de comprimento nulo")
    return pontos


def obter_secao_horizontal(elemento):
    rep = elemento.Representation
    if rep is None:
        raise ValueError("Sem representacao do produto")
    candidatos = [item for geometria in rep.Representations or ()
                  if geometria.RepresentationIdentifier == "Body"
                  for item in geometria.Items or ()
                  if item.is_a("IfcSectionedSolidHorizontal")]
    if len(candidatos) != 1:
        raise ValueError(f"Esperado um IfcSectionedSolidHorizontal no Body; encontrados {len(candidatos)}")
    return candidatos[0]


def estacao(posicao, diretriz, fator_m):
    if posicao.Axis is not None or posicao.RefDirection is not None:
        raise ValueError("Orientacao explicita de secao ainda nao validada")
    loc = posicao.Location
    if not loc or not loc.is_a("IfcPointByDistanceExpression"):
        raise ValueError("Posicao nao e IfcPointByDistanceExpression")
    if loc.BasisCurve is not None and loc.BasisCurve.id() != diretriz.id():
        raise ValueError("BasisCurve da estacao diferente da diretriz do solido")
    if any(getattr(loc, k, None) is not None for k in
           ("OffsetLateral", "OffsetVertical", "OffsetLongitudinal")):
        raise ValueError("Posicao possui deslocamentos que ainda nao foram considerados")
    medida = loc.DistanceAlong
    if medida is None:
        raise ValueError("Estacao nao informada")
    if hasattr(medida, "is_a") and medida.is_a("IfcParameterValue"):
        raise ValueError("Estacao e parametro adimensional; nao corresponde a comprimento")
    valor = float(getattr(medida, "wrappedValue", medida)) * fator_m
    if not math.isfinite(valor):
        raise ValueError("Valor de estacao invalido")
    return valor


def material_nome(elemento):
    import ifcopenshell.util.element
    m = ifcopenshell.util.element.get_material(elemento, should_skip_usage=True)
    return str(getattr(m, "Name", "") or "") if m is not None else ""



# --- METODOS GEOMETRICOS: 3d (refatorados dos pilotos) ---

def contorno_cap(p):
    """Triangulacao de poligono simples com reentrancias e vertices colineares.

    Ear clipping sem inserir novos vertices; verifica area com Shapely.
    """
    p = np.asarray(p, dtype=float)
    pol = Polygon(p)
    if not pol.is_valid or pol.area <= 1e-12:
        raise ValueError("Perfil 2D invalido ou autointersectante")
    if len(p) < 3:
        raise ValueError("Perfil 2D possui menos de tres vertices")
    sentido = 1.0 if area_assinada(p) > 0 else -1.0
    indices = list(range(len(p)))
    saida = []
    escala = max(1.0, np.ptp(p, axis=0).max())
    eps = 1e-12 * escala * escala

    def cross(a, b, c):
        u, v = p[b] - p[a], p[c] - p[a]
        return float(u[0] * v[1] - u[1] * v[0])

    def dentro_estrito(a, b, c, q):
        # Detecta vertices ESTRITAMENTE dentro do triangulo, nao em bordas.
        cr = [sentido * cross(a, b, q), sentido * cross(b, c, q),
              sentido * cross(c, a, q)]
        return all(x > eps for x in cr)

    tentativas = 0
    while len(indices) > 3:
        aceitou = False
        for pos in range(len(indices)):
            a, b, c = (indices[(pos - 1) % len(indices)], indices[pos],
                       indices[(pos + 1) % len(indices)])
            if sentido * cross(a, b, c) <= eps:
                continue
            tri_pol = Polygon([p[a], p[b], p[c]])
            if not pol.buffer(1e-9 * escala).covers(tri_pol):
                continue
            if any(dentro_estrito(a, b, c, q) for q in indices if q not in (a, b, c)):
                continue
            saida.append((a, b, c) if sentido > 0 else (c, b, a))
            indices.pop(pos)
            aceitou = True
            break
        tentativas += 1
        if not aceitou or tentativas > len(p) * 2:
            raise ValueError("Falha na triangulacao concava do contorno")
    a, b, c = indices
    if sentido * cross(a, b, c) <= eps:
        raise ValueError("Ultimo triangulo da tampa e degenerado")
    saida.append((a, b, c) if sentido > 0 else (c, b, a))
    acumulado = sum(abs(cross(*tri)) / 2 for tri in saida)
    if abs(acumulado - pol.area) / pol.area > 1e-6:
        raise ValueError(f"Area da tampa nao confere: {acumulado} vs {pol.area}")
    return np.asarray(saida, dtype=np.int64)


def polilinha_das_arestas(verts, edges, tolerancia=1e-7):
    """Reordena arestas da geometria de eixo como uma cadeia aberta unica."""
    verts = np.asarray(verts, dtype=float).reshape((-1, 3))
    edges = np.asarray(edges, dtype=np.int64).reshape((-1, 2))
    if len(verts) < 2 or len(edges) < 1:
        raise ValueError("A triangulacao da diretriz nao trouxe arestas utilizaveis")
    if not np.isfinite(verts).all():
        raise ValueError("Diretriz possui coordenadas nao finitas")
    # Alguns kernels repetem as coordenadas de vertices nas transicoes.
    chaves = np.round(verts / tolerancia).astype(np.int64)
    mapa = {}
    por_indice = []
    pontos = []
    for ind, chave in enumerate(chaves):
        t = tuple(chave)
        if t not in mapa:
            mapa[t] = len(pontos)
            pontos.append(verts[ind])
        por_indice.append(mapa[t])
    adj = defaultdict(set)
    for a, b in edges:
        ai, bi = por_indice[int(a)], por_indice[int(b)]
        if ai != bi:
            adj[ai].add(bi)
            adj[bi].add(ai)
    extremos = [i for i in adj if len(adj[i]) == 1]
    ramificacoes = [i for i in adj if len(adj[i]) > 2]
    if len(extremos) != 2 or ramificacoes:
        raise ValueError(f"Diretriz nao e uma cadeia aberta simples: "
                         f"extremos={len(extremos)}, ramificacoes={len(ramificacoes)}")
    # Neste arquivo, a orientacao do eixo e aproximadamente +X.
    inicio = min(extremos, key=lambda i: pontos[i][0])
    ordem = [inicio]
    anterior = -1
    atual = inicio
    while True:
        vizinhos = [i for i in adj[atual] if i != anterior]
        if not vizinhos:
            break
        if len(vizinhos) != 1:
            raise ValueError("Diretriz apresenta bifurcacao")
        prox = vizinhos[0]
        anterior, atual = atual, prox
        ordem.append(atual)
        if len(ordem) > len(adj) + 1:
            raise ValueError("Ciclo inesperado nas arestas da diretriz")
    if len(ordem) != len(adj):
        raise ValueError(f"Diretriz desconectada: {len(ordem)}/{len(adj)} pontos")
    saida = np.asarray(pontos, dtype=float)[ordem]
    dist = np.linalg.norm(np.diff(saida, axis=0), axis=1)
    if np.any(dist <= 1e-10):
        raise ValueError("Amostra da diretriz possui segmentos nulos")
    return saida


def caminho_ifc(diretriz, settings, geom, fator_m):
    result = geom.create_shape(settings, diretriz)
    g = getattr(result, "geometry", result)
    pontos = polilinha_das_arestas(g.verts, g.edges)
    comprimentos = np.linalg.norm(np.diff(pontos, axis=0), axis=1)
    declarados = []
    for seg in diretriz.Segments or ():
        valor = getattr(seg.SegmentLength, "wrappedValue", None)
        if valor is not None and seg.SegmentLength.is_a("IfcLengthMeasure"):
            declarados.append(abs(float(valor)))
        elif valor is not None and abs(float(valor)) < 1e-10:
            pass
        else:
            raise ValueError("SegmentLength nao medido em comprimento; nao inferir estacas")
    declarado = sum(declarados) * fator_m
    amostrado = float(np.sum(comprimentos))
    diferenca = (abs(amostrado - declarado) / declarado * 100.0
                 if declarado > 0 else float("nan"))
    return {"pontos": pontos, "estacas": np.r_[0.0, np.cumsum(comprimentos)],
            "total": amostrado, "declarado": declarado,
            "diferenca_pct": diferenca,
            "maior_passo": float(comprimentos.max())}


def avaliar_caminho(d, s):
    curva = d["pontos"]
    esta = d["estacas"]
    s = np.asarray(s, dtype=float)
    if s.min() < -1e-7 or s.max() > esta[-1] + 1e-7:
        raise ValueError("Estacoes fora da curva 3D amostrada")
    # Interpolacao linear conservadora dos pontos obtidos do kernel.
    centers = np.column_stack([np.interp(s, esta, curva[:, k]) for k in range(3)])
    # Tangentes de cordas centradas. Respeita grade quando a curva e suave.
    h = max(0.005, min(0.05, d["maior_passo"] / 20.0))
    antes = np.clip(s - h, 0.0, esta[-1])
    depois = np.clip(s + h, 0.0, esta[-1])
    left = np.column_stack([np.interp(antes, esta, curva[:, k]) for k in range(3)])
    right = np.column_stack([np.interp(depois, esta, curva[:, k]) for k in range(3)])
    tg = right - left
    mod = np.linalg.norm(tg, axis=1)
    if np.any(mod <= 1e-10):
        raise ValueError("Tangente nao definida em uma das estacoes")
    return centers, tg / mod[:, None]


def marcos_perfis(s0, s1, p0, p1, s):
    t = ((np.asarray(s) - s0) / (s1 - s0))[:, None, None]
    return ((1 - t) * np.asarray(p0)[None, :, :]
            + t * np.asarray(p1)[None, :, :])


def construir_malha(curva, s0, s1, p0, p1, subdivisoes, orientacao):
    if subdivisoes < 2:
        raise ValueError("Refinamento insuficiente")
    estacas = np.linspace(s0, s1, subdivisoes + 1)
    centros, tangentes = avaliar_caminho(curva, estacas)
    xy = marcos_perfis(s0, s1, p0, p1, estacas)
    zglobal = np.array([0., 0., 1.])
    z = zglobal[None, :] - np.sum(tangentes * zglobal, axis=1)[:, None] * tangentes
    nz = np.linalg.norm(z, axis=1)
    if np.any(nz <= 1e-8):
        raise ValueError("Tangente vertical: plano de secao indefinido")
    z = z / nz[:, None]
    if orientacao == "transversal_vertical":
        x = np.cross(z, tangentes)
        y = z
    elif orientacao == "padrao_linear":
        x = tangentes
        y = z
    else:
        raise ValueError("Orientacao desconhecida")
    nx = np.linalg.norm(x, axis=1)
    x = x / nx[:, None]
    vertices = centros[:, None, :] + xy[..., 0, None] * x[:, None, :] + xy[..., 1, None] * y[:, None, :]
    k, n, _ = vertices.shape
    # As tampas precisam usar triangulos que respeitem as concavidades.
    cap_ini = contorno_cap(p0)
    cap_fim = contorno_cap(p1)
    faces = []
    for i in range(k - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            nxt = (j + 1) % n
            faces.append((a + j, a + nxt, b + nxt))
            faces.append((a + j, b + nxt, b + j))
    # Corrige orientacao nas tampas, pois o perfil pode ser horario.
    sinal = 1 if area_assinada(p0) > 0 else -1
    for tri in cap_ini:
        a, b, c = map(int, tri)
        # As triangulacoes da funcao contorno_cap estao sempre no sentido CCW.
        faces.append((c, b, a))
    for tri in cap_fim:
        a, b, c = map(int, tri)
        faces.append(((k-1)*n+a, (k-1)*n+b, (k-1)*n+c))
    if sinal < 0:
        # Para perfis horarios, a orientacao das paredes e inversa.
        paredes = (k - 1) * n * 2
        faces[:paredes] = [(a,c,b) for (a,b,c) in faces[:paredes]]
    malha = trimesh.Trimesh(vertices=vertices.reshape((-1, 3)),
                            faces=np.asarray(faces, dtype=np.int64),
                            process=False, validate=False)
    return malha



# --- METODOS GEOMETRICOS: formas (refatorados dos pilotos) ---

def area_assinada(perfil: np.ndarray) -> float:
    perfil = np.asarray(perfil, dtype=np.float64)
    return float(0.5 * np.sum(perfil[:, 0] * np.roll(perfil[:, 1], -1) -
                              np.roll(perfil[:, 0], -1) * perfil[:, 1]))


def classes_de_arestas(p0: np.ndarray, p1: np.ndarray | None = None) -> list[str]:
    """Normal externa no perfil XY; Y local considerado vertical.

    Para perfis interpolados, usa a secao media. Exige que nenhuma aresta
    perca comprimento e que as orientacoes sejam consistentes.
    """
    a = np.asarray(p0, dtype=float)
    b = a if p1 is None else np.asarray(p1, dtype=float)
    if a.ndim != 2 or a.shape[1] != 2 or a.shape != b.shape or len(a) < 3:
        raise ValueError("Perfis 2D invalidos ou com vertices nao correspondentes")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Coordenadas nao finitas nos perfis")
    if area_assinada(a) * area_assinada(b) <= 0:
        raise ValueError("Orientacoes divergentes nas secoes")
    pontos = (a + b) * 0.5
    if abs(area_assinada(pontos)) <= 1e-10:
        raise ValueError("Perfil interpolado com area nula")
    sentido = 1.0 if area_assinada(pontos) > 0 else -1.0
    arestas = np.roll(pontos, -1, axis=0) - pontos
    tam = np.linalg.norm(arestas, axis=1)
    if np.any(tam <= 1e-10):
        raise ValueError("Perfil com arestas degeneradas")
    # Para contorno anti-horario, o exterior e a direita da aresta.
    nx, ny = sentido * arestas[:, 1], -sentido * arestas[:, 0]
    return [
        ("SUPERIOR" if ny[i] > 0 else "INFERIOR")
        if abs(ny[i]) >= abs(nx[i]) else "LATERAL"
        for i in range(len(tam))
    ]


def agregacao_paredes(areas_por_aresta: np.ndarray,
                       categorias: list[str]) -> dict[str, float]:
    vals = np.asarray(areas_por_aresta, dtype=float)
    if vals.ndim != 1 or len(vals) != len(categorias):
        raise ValueError("Dimensao das areas nao confere com numero de arestas")
    if not np.isfinite(vals).all() or np.any(vals < 0):
        raise ValueError("Areas negativas ou invalidas")
    retorno = {"SUPERIOR": 0., "INFERIOR": 0., "LATERAL": 0.}
    for area, classe in zip(vals, categorias):
        retorno[classe] += float(area)
    if not math.isclose(sum(retorno.values()), float(vals.sum()), rel_tol=1e-10, abs_tol=1e-8):
        raise ValueError("Particao das areas nao confere")
    return retorno


def areas_viga_prismatica(p0: np.ndarray, p1: np.ndarray, comprimento: float):
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    if not np.allclose(a, b, atol=1e-7, rtol=1e-9):
        raise ValueError("Perfis diferentes; formula perimetro x comprimento nao aplicavel")
    if not math.isfinite(comprimento) or comprimento <= 0:
        raise ValueError("Comprimento invalido")
    cat = classes_de_arestas(a)
    arestas = np.linalg.norm(np.roll(a, -1, axis=0) - a, axis=1)
    areas = agregacao_paredes(arestas * comprimento, cat)
    soma = float(areas["SUPERIOR"] + areas["INFERIOR"] + areas["LATERAL"])
    perimetro = float(arestas.sum())
    if not math.isclose(soma, perimetro * comprimento, rel_tol=1e-10):
        raise ValueError("Area exterior diferente de perimetro x comprimento")
    caps = 2 * abs(area_assinada(a))
    return areas, caps, perimetro


def analisar_prismaticidade_laje(malha, p0, p1, subdivisoes,
                                 tolerancia_geometrica_m=1e-5):
    """Verificacao conservadora de PRISMA retilineo com secao constante.

    Um IfcGradientCurve nao prova que a laje seja prismatica. Somente libera
    Qto_SlabBaseQuantities.NetArea quando as secoes coincidem e todos os aneis
    3D da malha sao transladados linearmente segundo UM vetor constante.
    Nao substituir este criterio por igualdade de areas das secoes.
    """
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    if p0.shape != p1.shape or len(p0) < 3:
        return False, float('nan'), 'PERFIS_INCOMPATIVEIS'
    dif_secoes = float(np.max(np.linalg.norm(p0 - p1, axis=1)))
    if dif_secoes > tolerancia_geometrica_m:
        return False, dif_secoes * 1000.0, 'SECAO_NAO_CONSTANTE'
    n = len(p0)
    verts = np.asarray(malha.vertices, float)
    if len(verts) != (subdivisoes+1)*n:
        raise ValueError('Quantidade inesperada de vertices nos aneis da laje')
    aneis = verts.reshape((subdivisoes+1, n, 3))
    deslocamentos = aneis[-1] - aneis[0]
    translacao = np.mean(deslocamentos, axis=0)
    dif_fim = float(np.max(np.linalg.norm(deslocamentos - translacao, axis=1)))
    if dif_fim > tolerancia_geometrica_m:
        return False, max(dif_secoes, dif_fim)*1000., 'SECOES_NAO_TRANSLAÇÃO_RIGIDA'
    t = np.linspace(0., 1., subdivisoes+1)[:, None, None]
    previsto = aneis[0][None,:,:] + t*translacao[None,None,:]
    dif_eixo = float(np.max(np.linalg.norm(aneis - previsto, axis=2)))
    desvio = max(dif_secoes, dif_fim, dif_eixo)
    if dif_eixo > tolerancia_geometrica_m:
        return False, desvio*1000., 'DIRETRIZ_NAO_RETA'
    return True, desvio*1000., 'PRISMA_VERIFICADO'


def possui_aberturas(elemento):
    """Se houver relacoes IfcRelVoidsElement, nao assumir superficie liquida."""
    return bool(getattr(elemento, 'HasOpenings', None))


def areas_laje_malha(malha, p0: np.ndarray, p1: np.ndarray, subdivisoes: int):
    """Soma area dos triangulos laterais, preservando indices do piloto 3D.

    A construcao vigente cria duas faces triangulares por aresta do contorno
    em cada intervalo; todas as faces das tampas vem depois.
    """
    n = len(p0)
    qtd_paredes = subdivisoes * n * 2
    if len(malha.faces) < qtd_paredes + 2:
        raise ValueError("Numero de triangulos insuficiente para identificar paredes")
    if not (malha.is_watertight and malha.is_winding_consistent and malha.is_volume):
        raise ValueError("Malha nao e volume fechado e orientado")
    a_faces = np.asarray(malha.area_faces, float)
    # O arquivo piloto gera faces em ordem: intervalo->aresta->2 triangulos.
    a_paredes = a_faces[:qtd_paredes].reshape(subdivisoes, n, 2).sum(axis=(0, 2))
    a_tampas = float(a_faces[qtd_paredes:].sum())
    categorias = classes_de_arestas(p0, p1)
    particao = agregacao_paredes(a_paredes, categorias)
    area_total = float(a_faces.sum())
    if not math.isclose(sum(particao.values()) + a_tampas, area_total,
                        rel_tol=1e-9, abs_tol=1e-5):
        raise ValueError("Areas classificadas nao reproduzem a area total da malha")
    return particao, a_tampas


def obter_parte_ponte(el, util):
    atual = util.get_container(el)
    vistos = set()
    while atual is not None and atual.id() not in vistos:
        vistos.add(atual.id())
        if atual.is_a("IfcBridgePart"):
            return (str(getattr(atual, "Name", "") or ""),
                    str(getattr(atual, "PredefinedType", "") or "").upper())
        atual = util.get_aggregate(atual)
    return "", ""


def selecionar(modelo, util):
    selecionados = []
    for el in list(modelo.by_type("IfcBeam")) + list(modelo.by_type("IfcSlab")):
        tipo = str(util.get_predefined_type(el) or "").upper()
        nomeparte, parte = obter_parte_ponte(el, util)
        if el.is_a("IfcBeam") and tipo == "GIRDER_SEGMENT" and parte == "SUPERSTRUCTURE":
            selecionados.append((el, "viga", tipo, nomeparte))
        if el.is_a("IfcSlab") and tipo == "FLOOR" and parte == "DECK":
            selecionados.append((el, "laje", tipo, nomeparte))
    return sorted(selecionados, key=lambda x: (x[1] != "viga", x[0].Name or "", x[0].GlobalId))



# --- EXECUCAO UNIFICADA ---

COLUNAS = [
    "GlobalId", "ClasseIFC", "PredefinedType", "Nome", "IfcBridgePart", "MaterialIFC",
    "RepresentacaoIFC", "DiretrizIFC", "MetodoVolume", "VolumeConcreto_m3",
    "AreaSecao_m2", "ComprimentoViga_m", "EstacaInicial_m", "EstacaFinal_m",
    "SubdivisoesLaje", "Convergencia80_160_pct", "MalhaLajeFechada",
    "AreaSuperior_m2", "AreaInferior_m2", "AreaLateral_m2", "AreaTestas_m2",
    "AreaGeometricaTotal_m2", "AreaQtoNetSurfaceArea_m2",
    "AreaQtoNetArea_m2", "StatusAreaQto", "CriterioAreaQto",
    "DesvioPrismaticidade_mm", "AreaFormaConvencional_m2", "AreaFormaPrelaje_m2",
    "CenarioFormaSelecionado", "AreaFormaCenario_m2", "TaxaAco_kg_m3",
    "FonteTaxaAco", "AcoEstimado_kg", "QTOOficial", "TipoQuantidade",
    "Situacao", "Observacoes", "Erro",
]


def autoteste():
    # Sem IfcOpenShell: prisma retangular 2 x 1 x 3 m
    p = np.asarray([[0., 0.], [2., 0.], [2., 1.], [0., 1.]])
    areas, testas, perimetro = areas_viga_prismatica(p,p,3.0)
    assert math.isclose(perimetro,6.0)
    assert all(math.isclose(areas[c],6.0) for c in ('SUPERIOR','INFERIOR','LATERAL'))
    assert math.isclose(testas,4.0)
    curva = {'pontos':np.asarray([[0.,0.,0.],[3.,0.,0.]]),
             'estacas':np.asarray([0.,3.]), 'total':3., 'maior_passo':3.}
    m = construir_malha(curva,0.,3.,p,p,20,'transversal_vertical')
    assert m.is_watertight and m.is_winding_consistent and m.is_volume
    assert math.isclose(m.volume,6.,rel_tol=1e-10)
    superficies, caps = areas_laje_malha(m,p,p,20)
    assert all(math.isclose(superficies[c],6.0,abs_tol=1e-8)
               for c in ('SUPERIOR','INFERIOR','LATERAL'))
    assert math.isclose(caps,4.,abs_tol=1e-8)
    ok, desvio, motivo = analisar_prismaticidade_laje(m,p,p,20)
    assert ok and motivo == 'PRISMA_VERIFICADO' and desvio < 0.001
    p_irregular = p.copy(); p_irregular[1,1] += .25
    ok2, _, motivo2 = analisar_prismaticidade_laje(m,p,p_irregular,20)
    assert not ok2 and motivo2 == 'SECAO_NAO_CONSTANTE'
    m_curva = m.copy()
    # Curvatura com deslocamento variavel entre inicio e fim, mantendo caps.
    malha_vertices = m_curva.vertices.reshape((21, len(p), 3)).copy()
    malha_vertices[10,:,2] += .05
    m_curva.vertices = malha_vertices.reshape((-1,3))
    ok3, _, motivo3 = analisar_prismaticidade_laje(m_curva,p,p,20)
    assert not ok3 and motivo3 == 'DIRETRIZ_NAO_RETA'
    print('AUTOTESTE OK: prismas, volumes, areas, prismaticidade e curvatura')


def sha256(arquivo: Path) -> str:
    digest = hashlib.sha256()
    with arquivo.open('rb') as fp:
        for bloco in iter(lambda: fp.read(1024 * 1024), b''):
            digest.update(bloco)
    return digest.hexdigest()


def conjunto_direto(elemento, nome: str, classe: str):
    for rel in (getattr(elemento, 'IsDefinedBy', ()) or ()):
        if rel.is_a('IfcRelDefinesByProperties'):
            definicao = rel.RelatingPropertyDefinition
            if definicao.is_a(classe) and definicao.Name == nome:
                return definicao
    return None


def valor_decimal(valor, nome: str) -> float:
    v = float(valor)
    if not math.isfinite(v) or v < 0:
        raise ValueError(f'{nome} deve ser numerico, finito e nao negativo')
    return v


def calcular_elemento(el, tipo, predefined, parte_nome, scale, settings,
                      geom, cache_curvas, args):
    registro = {c: '' for c in COLUNAS}
    registro.update({
        'GlobalId': el.GlobalId, 'ClasseIFC': el.is_a(), 'PredefinedType': predefined,
        'Nome': el.Name or '', 'IfcBridgePart': parte_nome,
        'MaterialIFC': material_nome(el),
        'CenarioFormaSelecionado': args.cenario_formas,
        'QTOOficial': 'Qto_BeamBaseQuantities.NetVolume' if tipo == 'viga'
                      else 'Qto_SlabBaseQuantities.NetVolume',
        'TipoQuantidade': 'IfcQuantityVolume',
        'Situacao': 'NAO_CALCULADO',
    })
    try:
        solido = obter_secao_horizontal(el)
        if not solido.is_a('IfcSectionedSolidHorizontal'):
            raise ValueError('Representacao nao suportada')
        registro['RepresentacaoIFC'] = solido.is_a()
        registro['DiretrizIFC'] = solido.Directrix.is_a()
        perfis = list(solido.CrossSections or ())
        posicoes = list(solido.CrossSectionPositions or ())
        if len(perfis) != 2 or len(posicoes) != 2:
            raise ValueError('A implementacao exige duas secoes e duas posicoes')
        p0, p1 = [np.asarray(pontos_perfil(p), dtype=np.float64)*scale for p in perfis]
        if len(p0) != len(p1) or len(p0) < 3:
            raise ValueError('Perfis com quantidade de vertices distinta/invalida')
        if area_assinada(p0)*area_assinada(p1) <= 0:
            raise ValueError('Orientacao dos perfis incompatível')
        s0, s1 = [estacao(pos, solido.Directrix, scale) for pos in posicoes]
        if s1 <= s0:
            raise ValueError('Estacas nao crescentes')
        registro['EstacaInicial_m'] = s0
        registro['EstacaFinal_m'] = s1

        if tipo == 'viga':
            if not solido.Directrix.is_a('IfcPolyline'):
                raise ValueError('Viga com diretriz nao reta')
            pts = np.asarray([pt.Coordinates for pt in solido.Directrix.Points], dtype=float)*scale
            if pts.shape != (2, 3):
                raise ValueError('Viga exige IfcPolyline tridimensional de 2 pontos')
            comprimento = float(np.linalg.norm(pts[1]-pts[0]))
            if abs((s1-s0)-comprimento) > max(1e-4, comprimento*1e-6):
                raise ValueError('Estacas nao correspondem ao comprimento de diretriz')
            if not np.allclose(p0, p1, rtol=1e-9, atol=1e-7):
                raise ValueError('Viga nao possui secao constante')
            area_secao = abs(area_assinada(p0))
            volume = area_secao*comprimento
            superficies, testas, _ = areas_viga_prismatica(p0, p1, comprimento)
            metodo = 'Secao_constante_vezes_comprimento_eixo'
            registro.update(AreaSecao_m2=area_secao, ComprimentoViga_m=comprimento)
            registro['Observacoes'] = ('Comprimento da diretriz reta; efeitos de interfaces, '
                                       'recortes e detalhes executivos nao verificados.')
            if possui_aberturas(el):
                registro.update(StatusAreaQto='NAO_ADOTADA_COM_ABERTURAS',
                                CriterioAreaQto='IfcRelVoidsElement presente; rever descontagens')
            else:
                # NetSurfaceArea inclui todas as faces, inclusive testas; nao e forma.
                area_neta = sum(float(v) for v in superficies.values()) + float(testas)
                if not (math.isfinite(area_neta) and area_neta > 0):
                    raise ValueError('NetSurfaceArea de viga invalida')
                registro.update(AreaQtoNetSurfaceArea_m2=area_neta,
                                StatusAreaQto='NETSURFACEAREA_APLICAVEL',
                                CriterioAreaQto='Perimetro x comprimento + 2 x area da secao; sem aberturas')
        else:
            if not solido.Directrix.is_a('IfcGradientCurve'):
                raise ValueError('Laje exige IfcGradientCurve')
            chave_curva = solido.Directrix.id()
            if chave_curva not in cache_curvas:
                curva = caminho_ifc(solido.Directrix, settings, geom, scale)
                # Configuracao experimental identificada na comparacao geometrica
                # do modelo Viadotto Acerno: inicio_maior_X.
                pontos = np.asarray(curva['pontos'], float)[::-1].copy()
                dists = np.linalg.norm(np.diff(pontos, axis=0), axis=1)
                curva.update(pontos=pontos, estacas=np.r_[0., np.cumsum(dists)],
                             total=float(dists.sum()), maior_passo=float(dists.max()))
                cache_curvas[chave_curva] = curva
            curva = cache_curvas[chave_curva]
            if args.subdivisoes < 20 or args.subdivisoes % 2:
                raise ValueError('Subdivisoes para lajes: numero par >= 20')
            malha = construir_malha(curva, s0, s1, p0, p1,
                                   args.subdivisoes, 'transversal_vertical')
            if not (malha.is_watertight and malha.is_winding_consistent and malha.is_volume):
                raise ValueError('Malha reconstruida nao e volume valido')
            volume = float(malha.volume)
            metade = construir_malha(curva, s0, s1, p0, p1,
                                    args.subdivisoes//2, 'transversal_vertical')
            if not metade.is_volume:
                raise ValueError('Malha de refinamento intermediario invalida')
            convergencia = abs(volume-float(metade.volume))/volume*100
            if convergencia > args.limite_convergencia_pct:
                raise ValueError(f'Convergencia insuficiente {convergencia:.6f}%')
            superficies, testas = areas_laje_malha(malha, p0, p1, args.subdivisoes)
            metodo = 'Reconstrucao_3D_IfcSectionedSolidHorizontal'
            registro.update(SubdivisoesLaje=args.subdivisoes,
                            Convergencia80_160_pct=convergencia,
                            MalhaLajeFechada='SIM')
            registro['Observacoes'] = ('Diretriz invertida para inicio_maior_X: '
                                       'configuracao empirica do estudo de caso; '
                                       'superficies com desvios pontuais documentados.')
            prisma, desvio_mm, motivo_prisma = analisar_prismaticidade_laje(
                malha, p0, p1, args.subdivisoes)
            registro['DesvioPrismaticidade_mm'] = desvio_mm
            if possui_aberturas(el):
                registro.update(StatusAreaQto='NAO_ADOTADA_COM_ABERTURAS',
                                CriterioAreaQto='IfcRelVoidsElement presente; revisar descontagens')
            elif prisma:
                # IFC Qto_SlabBaseQuantities.NetArea = area da face extrudada da
                # laje PRISMATICA, nao soma de todas as suas faces nem area de formas.
                # Para a orientacao validada neste estudo e a face superior da malha.
                area_topo = float(superficies['SUPERIOR'])
                if not (math.isfinite(area_topo) and area_topo > 0):
                    raise ValueError('NetArea de laje prismatica invalida')
                registro.update(AreaQtoNetArea_m2=area_topo,
                                StatusAreaQto='NETAREA_PRISMA_APLICAVEL',
                                CriterioAreaQto='Area superior extrudada de prisma, sem aberturas')
            else:
                registro.update(StatusAreaQto='NETAREA_NAO_APLICAVEL',
                                CriterioAreaQto=motivo_prisma +
                                ': laje nao demonstrada prismatica; area total permanece em Pset TCC')

        if not (math.isfinite(volume) and volume > 0):
            raise ValueError('Volume nulo ou nao finito')
        superior = float(superficies['SUPERIOR'])
        inferior = float(superficies['INFERIOR'])
        lateral = float(superficies['LATERAL'])
        a_conv = inferior+lateral
        a_prelaje = lateral if tipo == 'laje' else a_conv
        a_cenario = a_prelaje if args.cenario_formas == 'prelaje' else a_conv
        taxa = args.taxa_vigas if tipo == 'viga' else args.taxa_lajes
        fonte = args.fonte_vigas if tipo == 'viga' else args.fonte_lajes
        if taxa > 0 and not fonte.strip():
            raise ValueError('Taxa de armadura sem fonte/justificativa informada')
        massa = volume*taxa
        registro.update(VolumeConcreto_m3=volume,
                        MetodoVolume=metodo,
                        AreaSuperior_m2=superior, AreaInferior_m2=inferior,
                        AreaLateral_m2=lateral, AreaTestas_m2=float(testas),
                        AreaGeometricaTotal_m2=superior+inferior+lateral+float(testas),
                        AreaFormaConvencional_m2=a_conv,
                        AreaFormaPrelaje_m2=a_prelaje,
                        AreaFormaCenario_m2=a_cenario,
                        TaxaAco_kg_m3=taxa, FonteTaxaAco=fonte,
                        AcoEstimado_kg=massa,
                        Situacao='QUANTITATIVO_EXPERIMENTAL_ADOTADO')
    except Exception as exc:
        registro['Erro'] = f'{type(exc).__name__}: {exc}'
        registro['Situacao'] = 'ERRO'
    return registro


def verificar_original_sem_quantidades(modelo, selecionados):
    for el, _, _, _ in selecionados:
        qto_nome = ('Qto_BeamBaseQuantities' if el.is_a('IfcBeam')
                    else 'Qto_SlabBaseQuantities')
        qto = conjunto_direto(el, qto_nome, 'IfcElementQuantity')
        if qto is not None and any(q.Name == 'NetVolume' for q in qto.Quantities):
            raise ValueError(f'Elemento ja possui NetVolume: {el.Name} ({el.GlobalId}). '
                             'Use o IFC original sem enriquecimento como entrada.')


def escrever_qtos(modelo, dados):
    """Grava QTOs OFICIAIS sem confundir area geometrica com area de formas."""
    import ifcopenshell.api.pset
    import ifcopenshell.api.unit
    unidade_vol = ifcopenshell.api.unit.add_si_unit(modelo, unit_type='VOLUMEUNIT')
    unidade_area = ifcopenshell.api.unit.add_si_unit(modelo, unit_type='AREAUNIT')
    for el, r in dados:
        qto_nome = 'Qto_BeamBaseQuantities' if el.is_a('IfcBeam') else 'Qto_SlabBaseQuantities'
        qto = conjunto_direto(el, qto_nome, 'IfcElementQuantity')
        if qto is None:
            qto = ifcopenshell.api.pset.add_qto(modelo, product=el, name=qto_nome)
        props = {'NetVolume': modelo.createIfcVolumeMeasure(float(r['VolumeConcreto_m3']))}
        if r['AreaQtoNetSurfaceArea_m2'] != '':
            if not el.is_a('IfcBeam'):
                raise ValueError('NetSurfaceArea somente aplicavel a vigas neste experimento')
            props['NetSurfaceArea'] = modelo.createIfcAreaMeasure(float(r['AreaQtoNetSurfaceArea_m2']))
        if r['AreaQtoNetArea_m2'] != '':
            if not el.is_a('IfcSlab') or r['StatusAreaQto'] != 'NETAREA_PRISMA_APLICAVEL':
                raise ValueError('NetArea de laje sem comprovacao de prisma')
            props['NetArea'] = modelo.createIfcAreaMeasure(float(r['AreaQtoNetArea_m2']))
        ifcopenshell.api.pset.edit_qto(modelo, qto=qto, properties=props)
        for nome_qtd, value in props.items():
            matches = [q for q in qto.Quantities if q.Name == nome_qtd]
            esperado_classe = 'IfcQuantityVolume' if nome_qtd == 'NetVolume' else 'IfcQuantityArea'
            if len(matches) != 1 or not matches[0].is_a(esperado_classe):
                raise ValueError(f'{nome_qtd} foi gravado com tipo incorreto: {el.GlobalId}')
            matches[0].Unit = unidade_vol if nome_qtd == 'NetVolume' else unidade_area
        # QTOs oficiais IFC4.3 precisam utilizar a convencao BaseQuantities.
        # A metodologia experimental permanece documentada no Pset TCC.
        qto.MethodOfMeasurement = 'BaseQuantities'

        meta = conjunto_direto(el, 'TCC_QuantificationMethod', 'IfcPropertySet')
        if meta is None:
            meta = ifcopenshell.api.pset.add_pset(modelo, product=el,
                                                 name='TCC_QuantificationMethod')
        ifcopenshell.api.pset.edit_pset(modelo, pset=meta, properties={
            'VolumeMethod': str(r['MetodoVolume']),
            'ExperimentalStudy': True,
            'ExecutiveMeasurement': False,
            'VolumeOrigin': 'IfcSectionedSolidHorizontal',
            'OfficialAreaStatus': str(r['StatusAreaQto']),
            'OfficialAreaCriterion': str(r['CriterioAreaQto']),
            'GeometricTotalSurface_m2': float(r['AreaGeometricaTotal_m2']),
            'FormworkAssumption': str(r['CenarioFormaSelecionado']),
            'FormworkArea_m2': float(r['AreaFormaCenario_m2']),
            'FormworkConventional_m2': float(r['AreaFormaConvencional_m2']),
            'FormworkPreSlab_m2': float(r['AreaFormaPrelaje_m2']),
            'TopSurface_m2': float(r['AreaSuperior_m2']),
            'BottomSurface_m2': float(r['AreaInferior_m2']),
            'SideSurface_m2': float(r['AreaLateral_m2']),
            'SurfaceMeasurementStatus': 'CENARIO_NAO_SICRO',
        })
        if float(r['TaxaAco_kg_m3']) > 0:
            pset_aco = conjunto_direto(el, 'TCC_SteelEstimate', 'IfcPropertySet')
            if pset_aco is None:
                pset_aco = ifcopenshell.api.pset.add_pset(modelo, product=el,
                                                         name='TCC_SteelEstimate')
            ifcopenshell.api.pset.edit_pset(modelo, pset=pset_aco, properties={
                'EstimatedSteelMass_kg': float(r['AcoEstimado_kg']),
                'ReinforcementRate_kg_m3': float(r['TaxaAco_kg_m3']),
                'RateSource': str(r['FonteTaxaAco']),
                'Method': 'ExperimentalVolume_m3 x ReinforcementRate_kg_m3',
                'ExecutiveQuantity': False,
            })


def validar_persistencia(caminho: Path, dados):
    """Auditoria independente reabrindo IFC: QTOs oficiais + Psets TCC."""
    import ifcopenshell
    import ifcopenshell.util.element as util
    reaberto = ifcopenshell.open(str(caminho))
    verificados = []
    for _, r in dados:
        el = reaberto.by_guid(r['GlobalId'])
        if el is None:
            raise ValueError(f'Elemento nao encontrado ao reabrir: {r["GlobalId"]}')
        nome = 'Qto_BeamBaseQuantities' if r['ClasseIFC'] == 'IfcBeam' else 'Qto_SlabBaseQuantities'
        qto = conjunto_direto(el, nome, 'IfcElementQuantity')
        if qto is None or qto.MethodOfMeasurement != 'BaseQuantities':
            raise ValueError(f'QTO oficial ausente ou MethodOfMeasurement incorreto: {r["GlobalId"]}')
        qmap = {}
        for q in qto.Quantities:
            if q.Name in qmap:
                raise ValueError(f'Quantidade repetida em {r["GlobalId"]}: {q.Name}')
            qmap[q.Name] = q
        def auditar_quantidade(nome_qtd, campo_csv, classe, atributo, unidade):
            esperado = r[campo_csv]
            if esperado == '':
                if nome_qtd in qmap:
                    raise ValueError(f'{nome_qtd} nao aplicavel, mas gravado: {r["GlobalId"]}')
                return 'NAO_APLICAVEL', ''
            q = qmap.get(nome_qtd)
            if q is None or not q.is_a(classe):
                raise ValueError(f'{nome_qtd}/{classe} ausente ou incorreto: {r["GlobalId"]}')
            if q.Unit is None or q.Unit.Name != unidade:
                raise ValueError(f'{nome_qtd} com unidade incorreta em {r["GlobalId"]}')
            recebido = float(getattr(q, atributo))
            if not math.isclose(recebido, float(esperado), rel_tol=1e-9, abs_tol=1e-7):
                raise ValueError(f'{nome_qtd} diverge do CSV: {r["GlobalId"]}')
            return 'CONFORME', recebido
        st_vol, vol_ifc = auditar_quantidade('NetVolume','VolumeConcreto_m3',
                                             'IfcQuantityVolume','VolumeValue','CUBIC_METRE')
        campo_area = 'AreaQtoNetSurfaceArea_m2' if r['ClasseIFC']=='IfcBeam' else 'AreaQtoNetArea_m2'
        nome_area = 'NetSurfaceArea' if r['ClasseIFC']=='IfcBeam' else 'NetArea'
        st_area, area_ifc = auditar_quantidade(nome_area, campo_area,
                                               'IfcQuantityArea','AreaValue','SQUARE_METRE')
        meta = util.get_pset(el, 'TCC_QuantificationMethod', should_inherit=False)
        if not meta:
            raise ValueError(f'Pset de rastreabilidade ausente: {r["GlobalId"]}')
        if str(meta.get('OfficialAreaStatus')) != str(r['StatusAreaQto']):
            raise ValueError(f'Status de area nao persistiu: {r["GlobalId"]}')
        for nome_meta, campo_reg in (
            ('FormworkArea_m2','AreaFormaCenario_m2'),
            ('FormworkConventional_m2','AreaFormaConvencional_m2'),
            ('FormworkPreSlab_m2','AreaFormaPrelaje_m2'),
            ('GeometricTotalSurface_m2','AreaGeometricaTotal_m2'),
            ('TopSurface_m2','AreaSuperior_m2'),
            ('BottomSurface_m2','AreaInferior_m2'),
            ('SideSurface_m2','AreaLateral_m2'),
        ):
            val = meta.get(nome_meta)
            if val is None or not math.isclose(float(val),float(r[campo_reg]),rel_tol=1e-9,abs_tol=1e-7):
                raise ValueError(f'{nome_meta} nao persistiu: {r["GlobalId"]}')
        aco = util.get_pset(el,'TCC_SteelEstimate', should_inherit=False)
        if float(r['TaxaAco_kg_m3']) > 0:
            if not aco:
                raise ValueError(f'Pset de aco nao persistiu: {r["GlobalId"]}')
            for nome_aco, campo_reg in (('EstimatedSteelMass_kg','AcoEstimado_kg'),
                                        ('ReinforcementRate_kg_m3','TaxaAco_kg_m3')):
                if aco.get(nome_aco) is None or not math.isclose(float(aco[nome_aco]),float(r[campo_reg]),rel_tol=1e-9,abs_tol=1e-7):
                    raise ValueError(f'{nome_aco} nao persistiu: {r["GlobalId"]}')
            if aco.get('RateSource') != r['FonteTaxaAco']:
                raise ValueError(f'Fonte de taxa nao persistiu: {r["GlobalId"]}')
        elif aco:
            raise ValueError(f'Pset de estimativa de aco inesperado: {r["GlobalId"]}')
        verificados.append({
            'GlobalId':r['GlobalId'], 'Nome':r['Nome'], 'ClasseIFC':r['ClasseIFC'],
            'QTO':nome, 'VolumeCSV_m3':f'{float(r["VolumeConcreto_m3"]):.10f}',
            'VolumeIFC_m3':f'{float(vol_ifc):.10f}',
            'QuantidadeArea':nome_area, 'AreaCSV_m2':r[campo_area],
            'AreaIFC_m2':area_ifc, 'StatusArea':st_area,
            'StatusForma':'CONFERIDA', 'StatusAco':'CONFERIDO' if float(r['TaxaAco_kg_m3'])>0 else 'SEM_TAXA',
            'Resultado':'CONFORME_PERSISTENCIA',
        })
    return verificados


def escrever_csv(path: Path, linhas, colunas):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=colunas, delimiter=';')
        writer.writeheader()
        writer.writerows(linhas)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                 formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--entrada', default='Viadotto_Acerno.ifc')
    parser.add_argument('--saida-dir', default='Resultados_Framework_IFC43')
    parser.add_argument('--cenario-formas', choices=['convencional', 'prelaje'],
                        default='convencional')
    parser.add_argument('--subdivisoes', type=int, default=160)
    parser.add_argument('--limite-convergencia-pct', type=float, default=0.1)
    parser.add_argument('--taxa-vigas', type=float, default=150.0)
    parser.add_argument('--taxa-lajes', type=float, default=120.0)
    parser.add_argument('--fonte-vigas', default='Hipotese exploratoria 150 kg/m3 - nao normativa')
    parser.add_argument('--fonte-lajes', default='Hipotese exploratoria 120 kg/m3 - nao normativa')
    parser.add_argument('--somente-csv', action='store_true', help='Calcula e gera CSV/JSON; nao grava IFC')
    parser.add_argument('--permitir-outra-contagem', action='store_true',
                        help='Desabilita exigencia de 76 vigas e 19 lajes')
    parser.add_argument('--substituir-saidas', action='store_true',
                        help='Autoriza substituir resultados, nunca o IFC original')
    parser.add_argument('--autoteste', action='store_true',
                        help='Testes sinteticos sem abrir IFC')
    args = parser.parse_args()

    if args.autoteste:
        autoteste()
        return
    for nome in ('taxa_vigas', 'taxa_lajes'):
        valor_decimal(getattr(args, nome), nome)
    if args.subdivisoes < 20 or args.subdivisoes % 2:
        parser.error('--subdivisoes deve ser par e >=20')
    if args.limite_convergencia_pct <= 0:
        parser.error('--limite-convergencia-pct deve ser maior que zero')
    entrada = Path(args.entrada).resolve()
    if not entrada.is_file():
        parser.error(f'IFC nao encontrado: {entrada}')
    saida_dir = Path(args.saida_dir).resolve()
    arquivos = {
        'quantitativos': saida_dir / 'Viadotto_Acerno_Quantitativos.csv',
        'ifc': saida_dir / 'Viadotto_Acerno_Enriquecido.ifc',
        'auditoria': saida_dir / 'Viadotto_Acerno_Auditoria.csv',
        'resumo': saida_dir / 'Viadotto_Acerno_Resumo.json',
    }
    if entrada in [x.resolve() for x in arquivos.values()]:
        parser.error('Caminho de saida coincide com IFC original')
    previstas = [arquivos['quantitativos'], arquivos['resumo']]
    if not args.somente_csv:
        previstas += [arquivos['ifc'], arquivos['auditoria']]
    if not args.substituir_saidas:
        ocupados = [str(p) for p in previstas if p.exists()]
        if ocupados:
            parser.error('Saidas existentes; use --substituir-saidas: '+', '.join(ocupados))

    try:
        import ifcopenshell
        import ifcopenshell.geom
        import ifcopenshell.util.element as util
        import ifcopenshell.util.unit
    except ImportError as exc:
        raise SystemExit('IfcOpenShell ausente. Use Python 3.11 no ambiente .venv.') from exc
    modelo = ifcopenshell.open(str(entrada))
    if not modelo.schema.upper().startswith('IFC4X3'):
        raise ValueError(f'Modelo nao e IFC 4.3: {modelo.schema}')
    scale = float(ifcopenshell.util.unit.calculate_unit_scale(modelo))
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('Fator de conversao de unidades IFC invalido')
    selecionados = selecionar(modelo, util)
    n_vigas = sum(1 for _, tipo, _, _ in selecionados if tipo == 'viga')
    n_lajes = sum(1 for _, tipo, _, _ in selecionados if tipo == 'laje')
    if not args.permitir_outra_contagem and (n_vigas, n_lajes) != (76, 19):
        raise ValueError(f'Selecao inesperada: {n_vigas} vigas, {n_lajes} lajes')
    ids = [el.GlobalId for el,_,_,_ in selecionados]
    if len(ids) != len(set(ids)):
        raise ValueError('GlobalId duplicado na selecao')
    verificar_original_sem_quantidades(modelo, selecionados)

    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, False)
    settings.set(settings.WELD_VERTICES, True)
    cache = {}
    linhas, dados = [], []
    for i, (el, tipo, predefined, parte) in enumerate(selecionados, 1):
        r = calcular_elemento(el, tipo, predefined, parte, scale, settings,
                             ifcopenshell.geom, cache, args)
        linhas.append(r)
        if not r['Erro']:
            dados.append((el, r))
        print(f'[{i:02d}/{len(selecionados)}] {r["Nome"]}: '
              f'V={r["VolumeConcreto_m3"]} m3 | {r["Situacao"]}'
              + (f' | {r["Erro"]}' if r['Erro'] else ''))

    saida_dir.mkdir(parents=True, exist_ok=True)
    escrever_csv(arquivos['quantitativos'], linhas, COLUNAS)
    if len(dados) != len(linhas):
        erros = [r for r in linhas if r['Erro']]
        print(f'ERROS: {len(erros)}. CSV de diagnostico salvo, IFC NAO gravado.')
        raise SystemExit(2)
    tot_vigas = sum(float(r['VolumeConcreto_m3']) for _,r in dados if r['ClasseIFC']=='IfcBeam')
    tot_lajes = sum(float(r['VolumeConcreto_m3']) for _,r in dados if r['ClasseIFC']=='IfcSlab')
    total_aco = sum(float(r['AcoEstimado_kg']) for _,r in dados)
    form_conv = sum(float(r['AreaFormaConvencional_m2']) for _,r in dados)
    form_prelaje = sum(float(r['AreaFormaPrelaje_m2']) for _,r in dados)
    vigas_area_oficial = [float(r['AreaQtoNetSurfaceArea_m2']) for _,r in dados
                           if r['AreaQtoNetSurfaceArea_m2'] != '']
    lajes_area_oficial = [float(r['AreaQtoNetArea_m2']) for _,r in dados
                           if r['AreaQtoNetArea_m2'] != '']
    status_areas = dict(Counter(str(r['StatusAreaQto']) for _,r in dados))
    referencias = {'vigas_m3': REF_VIGAS_M3, 'lajes_3d_m3': REF_LAJES_3D_M3,
                   'formas_convencional_m2': REF_FORMAS_CONV_M2}
    totais = {'vigas_m3': tot_vigas, 'lajes_m3': tot_lajes,
              'concreto_m3': tot_vigas+tot_lajes, 'aco_estimado_kg': total_aco,
              'net_surface_area_vigas_m2': sum(vigas_area_oficial),
              'net_area_lajes_m2': sum(lajes_area_oficial),
              'net_area_lajes_aplicaveis': len(lajes_area_oficial),
              'net_surface_area_vigas_aplicaveis': len(vigas_area_oficial),
              'status_areas_qto': status_areas,
              'formas_convencional_m2': form_conv,
              'formas_prelaje_m2': form_prelaje,
              'formas_cenario_m2': form_prelaje if args.cenario_formas=='prelaje' else form_conv}
    desvios = {
        'vigas_vs_piloto_m3': tot_vigas-REF_VIGAS_M3,
        'lajes_vs_piloto_m3': tot_lajes-REF_LAJES_3D_M3,
        'formas_vs_piloto_m2': form_conv-REF_FORMAS_CONV_M2,
    }
    print('CONCRETO: vigas={:.3f} m3; lajes={:.3f} m3; TOTAL={:.3f} m3'.format(
          tot_vigas,tot_lajes,tot_vigas+tot_lajes))
    print('AREAS OFICIAIS: NetSurfaceArea em {} vigas ({:.3f} m2); NetArea em {} lajes ({:.3f} m2).'.format(
          len(vigas_area_oficial),sum(vigas_area_oficial),len(lajes_area_oficial),sum(lajes_area_oficial)))
    print('ACO (taxas de estudo): {:.3f} t'.format(total_aco/1000))
    print('FORMAS: convencional={:.3f} m2; com pre-lajes={:.3f} m2'.format(
          form_conv,form_prelaje))

    audit = []
    if not args.somente_csv:
        escrever_qtos(modelo, dados)
        destino_temp = arquivos['ifc'].with_name(arquivos['ifc'].stem + '.tmp.ifc')
        if destino_temp.exists():
            raise FileExistsError('Arquivo temporario ja existe: '+str(destino_temp))
        try:
            modelo.write(str(destino_temp))
            audit = validar_persistencia(destino_temp, dados)
            os.replace(destino_temp, arquivos['ifc'])
        finally:
            if destino_temp.exists():
                destino_temp.unlink()
        escrever_csv(arquivos['auditoria'], audit, list(audit[0].keys()))
        print('Volumes e areas oficiais aplicaveis, formas e aco conferidos em {} elementos.'.format(len(audit)))

    resumo = {
        'titulo': 'Framework openBIM IFC4.3 - Viadotto Acerno',
        'natureza': 'RESULTADOS_EXPERIMENTAIS_NAO_EXECUTIVOS',
        'esquema': modelo.schema,
        'fonte_ifc': {'caminho': str(entrada), 'sha256': sha256(entrada)},
        'saidas': {key:str(val) for key,val in arquivos.items() if key not in ('ifc','auditoria') or not args.somente_csv},
        'elementos': {'vigas': n_vigas, 'lajes': n_lajes, 'total': len(linhas)},
        'parametros': {'subdivisoes_3d': args.subdivisoes,
                       'limite_convergencia_pct': args.limite_convergencia_pct,
                       'cenario_formas':args.cenario_formas,
                       'taxa_vigas_kg_m3':args.taxa_vigas,
                       'taxa_lajes_kg_m3':args.taxa_lajes,
                       'fonte_vigas':args.fonte_vigas,
                       'fonte_lajes':args.fonte_lajes},
        'totais':totais, 'referencias_historicas':referencias,
        'desvios_historicos':desvios,
        'persistencia_ifc': {'gravado':not args.somente_csv, 'verificados':len(audit),
                             'areas_qto_verificadas':sum(1 for row in audit if row['StatusArea']=='CONFORME'),
                             'areas_qto_nao_aplicaveis':sum(1 for row in audit if row['StatusArea']=='NAO_APLICAVEL')},
        'ressalvas':[
            'Volume de concreto adotado para experimento academico, nao medicao executiva.',
            'Convergencia da reconstrução 3D nao prova exatidao fisica absoluta.',
            'Areas de formas sao cenarios de contato, sem desconto de interfaces e sem criterio de medicao SICRO.',
            'Estimativa de aco por taxa externa nao equivale a lista de ferro nem inclui protensao validada.',
            'NetSurfaceArea da viga e area geometrica TOTAL e inclui testas: NAO equivale a area de formas.',
            'NetArea da laje e gravado somente se prisma retilineo de secao constante foi demonstrado.',
            'Omissao de NetArea em lajes nao prismaticas preserva semantica do IFC e nao e erro do script.',
            'IDS v4 permanece inalterado; aplicar identicamente ao IFC original e enriquecido.',
            'IDS ainda nao executado por este script. Validar original e enriquecido separadamente.', 
            'Implementacao especifica dos perfis e diretrizes do estudo de caso Viadotto Acerno.',
        ]
    }
    if not args.somente_csv:
        resumo['saida_ifc_sha256'] = sha256(arquivos['ifc'])
    arquivos['resumo'].write_text(json.dumps(resumo, ensure_ascii=False, indent=2),
                                 encoding='utf-8')
    print('CSV:', arquivos['quantitativos'])
    if not args.somente_csv:
        print('IFC:', arquivos['ifc'])
        print('Auditoria:', arquivos['auditoria'])
    print('Resumo:', arquivos['resumo'])


if __name__ == '__main__':
    main()
