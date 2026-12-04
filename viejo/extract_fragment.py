#!/usr/bin/env python3
"""Extrae de un OWL de SNOMED CT (OWL Functional Syntax, un axioma por linea) el fragmento
de jerarquia necesario para un log: etiquetas y TODOS los ancestros (IS-A declarado) de los
codigos SNOMED que aparecen en el .nq del log. Salida: .nq con el grafo de la ontologia.

Uso:
  python3 extract_fragment.py ontology-20261001.owl log_1000_6_20.nq fragmento.nq [--graph IRI] [--extra 1234,5678]
Lee el OWL en streaming (2 pasadas), memoria moderada. No necesita librerias externas.
"""
import re, sys, argparse, collections

ap = argparse.ArgumentParser()
ap.add_argument('owl'); ap.add_argument('nq'); ap.add_argument('out')
ap.add_argument('--graph', default='http://example.org/SnomedOntology',
                help='IRI del grafo de salida (ponga el mismo que usan las proposiciones)')
ap.add_argument('--extra', default='', help='codigos SNOMED adicionales, separados por comas')
a = ap.parse_args()

ID = re.compile(r'(?::|<http://snomed\.info/id/)(\d+)>?')
SNO = 'http://snomed.info/id/'

# 1) codigos del log
targets = set(a.extra.split(',')) - {''}
with open(a.nq, encoding='utf-8') as f:
    for line in f:
        for m in re.finditer(r'<http://snomed\.info/id/(\d+)>', line):
            targets.add(m.group(1))
targets.discard('0')
print(f'codigos SNOMED en el log: {len(targets)}', file=sys.stderr)

def operands(s):
    """operandos nombrados (:id) a profundidad 1 dentro de 'ObjectIntersectionOf( ... )'."""
    i = s.index('ObjectIntersectionOf(') + len('ObjectIntersectionOf(')
    depth, out, tok = 1, [], ''
    while i < len(s) and depth > 0:
        c = s[i]
        if c == '(':
            depth += 1; tok = ''
        elif c == ')':
            depth -= 1; tok = ''
        elif depth == 1:
            if c in ' \t':
                m = ID.fullmatch(tok)
                if m: out.append(m.group(1))
                tok = ''
            else:
                tok += c
        i += 1
    m = ID.fullmatch(tok)
    if m: out.append(m.group(1))
    return out

# 2) pasada 1: aristas hijo -> padres declarados
parents = collections.defaultdict(set)
heads = collections.Counter()
with open(a.owl, encoding='utf-8') as f:
    for line in f:
        h = line.split('(', 1)[0]
        heads[h] += 1
        if h not in ('SubClassOf', 'EquivalentClasses'):
            continue
        body = line[len(h) + 1:].strip()
        m = re.match(r'(?::|<http://snomed\.info/id/)(\d+)>?\s+(.*)\)\s*$', body)
        if not m:          # GCI u otra forma: el sujeto no es una clase nombrada
            continue
        child, rest = m.group(1), m.group(2)
        if rest.startswith('ObjectIntersectionOf('):
            for p in operands(rest): parents[child].add(p)
        else:
            m2 = ID.fullmatch(rest.strip())
            if m2: parents[child].add(m2.group(1))
print('axiomas por tipo (top):', heads.most_common(8), file=sys.stderr)
print(f'clases con padres declarados: {len(parents)}', file=sys.stderr)

# 3) cierre de ancestros
anc = {}
def ancestors(c):
    if c in anc: return anc[c]
    anc[c] = set()               # evita ciclos
    res = set()
    for p in parents.get(c, ()):
        res.add(p); res |= ancestors(p)
    anc[c] = res
    return res
sys.setrecursionlimit(100000)
keep = set(targets)
missing = []
for t in targets:
    if t not in parents: missing.append(t)
    keep |= ancestors(t)
print(f'conceptos en el fragmento: {len(keep)}; codigos del log sin padres en el OWL: {missing}', file=sys.stderr)

# 4) pasada 2: etiquetas de los conceptos conservados
labels = {}
ANN = re.compile(r'AnnotationAssertion\(\s*(\S+)\s+(?::|<http://snomed\.info/id/)(\d+)>?\s+"((?:[^"\\]|\\.)*)"')
annprops = collections.Counter()
with open(a.owl, encoding='utf-8') as f:
    for line in f:
        if not line.startswith('AnnotationAssertion('): continue
        m = ANN.match(line)
        if m:
            annprops[m.group(1)] += 1
            if m.group(2) in keep and m.group(2) not in labels:
                labels[m.group(2)] = m.group(3)
print('propiedades de anotacion vistas:', annprops.most_common(5), file=sys.stderr)

# 5) salida
G = f'<{a.graph}>'
SUB = '<http://www.w3.org/2000/01/rdf-schema#subClassOf>'
LAB = '<http://www.w3.org/2000/01/rdf-schema#label>'
n = 0
with open(a.out, 'w', encoding='utf-8') as o:
    for c in sorted(keep):
        for p in sorted(parents.get(c, ())):
            if p in keep:
                o.write(f'<{SNO}{c}> {SUB} <{SNO}{p}> {G} .\n'); n += 1
        if c in labels:
            o.write(f'<{SNO}{c}> {LAB} "{labels[c]}" {G} .\n'); n += 1
print(f'{n} triples escritos en {a.out}', file=sys.stderr)
# informe por codigo del log
for t in sorted(targets):
    print(f'{t}\t{labels.get(t,"?")}\tancestros={len(ancestors(t))}')
