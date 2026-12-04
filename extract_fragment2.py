#!/usr/bin/env python3
"""Extractor v2: jerarquia is-a + ATRIBUTOS DE DEFINICION (zona afectada, sitio de procedimiento, metodo...)
de un OWL de SNOMED CT en OWL Functional Syntax (un axioma por linea).

Uso:
  python3 extract_fragment2.py ontology-20261001.owl log_1000_6_20.nq fragmento2.nq [--graph IRI] [--extra 1,2]

Salida (.nq, en el grafo indicado):
  <C> rdfs:subClassOf <P>                    padres declarados (cierre completo de ancestros)
  <C> <http://snomed.info/id/ROL> <VALOR>    atributos de definicion (el grupo de roles 609096000 se aplana)
  <R> rdfs:subPropertyOf <R2>                jerarquia de roles
  etiquetas rdfs:label de conceptos, valores y roles
El fragmento v2 incluye todo lo del v1; se puede cargar encima en un store que ya tenga el v1.
"""
import re, sys, argparse, collections
ap = argparse.ArgumentParser()
ap.add_argument('owl'); ap.add_argument('nq'); ap.add_argument('out')
ap.add_argument('--graph', default='http://example.org/SnomedOntology')
ap.add_argument('--extra', default='')
a = ap.parse_args()
SNO = 'http://snomed.info/id/'
GROUP = '609096000'
IDRE = re.compile(r'^(?::|<http://snomed\.info/id/)(\d+)>?$')
TOK = re.compile(r'\(|\)|[^\s()]+')

def cid(t):
    if isinstance(t, str):
        m = IDRE.match(t)
        if m: return m.group(1)
    return None

def parse(line):
    stack = [[]]
    for t in TOK.findall(line):
        if t == '(':
            fn = stack[-1].pop(); stack.append([fn])
        elif t == ')':
            node = stack.pop(); stack[-1].append(node)
        else:
            stack[-1].append(t)
    return stack[0][0] if stack[0] else None

def attrs_in(expr, out):
    """atributos (rol, valor) dentro de una expresion; aplana el grupo de roles."""
    if not isinstance(expr, list): return
    if expr[0] == 'ObjectIntersectionOf':
        for ch in expr[1:]: attrs_in(ch, out)
    elif expr[0] == 'ObjectSomeValuesFrom' and len(expr) == 3:
        r, v = cid(expr[1]), expr[2]
        if r == GROUP: attrs_in(v, out)
        elif r and cid(v): out.append((r, cid(v)))

def walk(expr, parents, attrs):
    if cid(expr): parents.add(cid(expr)); return
    if not isinstance(expr, list): return
    if expr[0] == 'ObjectIntersectionOf':
        for ch in expr[1:]: walk(ch, parents, attrs)
    elif expr[0] == 'ObjectSomeValuesFrom':
        attrs_in(expr, attrs)

targets = set(a.extra.split(',')) - {''}
for line in open(a.nq, encoding='utf-8'):
    for m in re.finditer(r'<http://snomed\.info/id/(\d+)>', line): targets.add(m.group(1))
targets.discard('0')
print(f'codigos SNOMED en el log: {len(targets)}', file=sys.stderr)

parents = collections.defaultdict(set); attrs = collections.defaultdict(list); subprop = collections.defaultdict(set)
heads = collections.Counter()
with open(a.owl, encoding='utf-8') as f:
    for line in f:
        h = line.split('(', 1)[0]
        if h in ('SubClassOf', 'EquivalentClasses'):
            node = parse(line.strip())
            if not node or len(node) != 3: continue
            x = cid(node[1])
            if not x: continue          # GCI: el sujeto no es una clase nombrada
            p, at = set(), []
            walk(node[2], p, at)
            parents[x] |= p; attrs[x].extend(at); heads[h] += 1
        elif h == 'SubObjectPropertyOf':
            node = parse(line.strip())
            if node and len(node) == 3 and cid(node[1]) and cid(node[2]): subprop[cid(node[1])].add(cid(node[2]))
print('axiomas procesados:', dict(heads), '| con atributos:', sum(1 for v in attrs.values() if v), '| subroles:', len(subprop), file=sys.stderr)

anc = {}
def ancestors(c):
    if c in anc: return anc[c]
    anc[c] = set(); r = set()
    for p in parents.get(c, ()): r |= {p} | ancestors(p)
    anc[c] = r; return r
sys.setrecursionlimit(100000)
keep = set(targets)
for t in targets: keep |= ancestors(t)
# atributos de los conceptos conservados; los valores y sus ancestros tambien entran
vals, roles = set(), set()
for c in keep:
    for r, v in attrs.get(c, ()): vals.add(v); roles.add(r)
valkeep = set(vals)
for v in vals: valkeep |= ancestors(v)
allc = keep | valkeep
rk = set(roles); frontier = set(roles)
while frontier:
    nxt = set()
    for r in frontier:
        for p in subprop.get(r, ()):
            if p not in rk: rk.add(p); nxt.add(p)
    frontier = nxt
print(f'conceptos: {len(keep)} del log+ancestros, {len(valkeep)} valores+ancestros, {len(rk)} roles', file=sys.stderr)

ANN = re.compile(r'AnnotationAssertion\(\s*rdfs:label\s+(?::|<http://snomed\.info/id/)(\d+)>?\s+"((?:[^"\\]|\\.)*)"')
labels = {}
need = allc | rk
with open(a.owl, encoding='utf-8') as f:
    for line in f:
        if not line.startswith('AnnotationAssertion('): continue
        m = ANN.match(line)
        if m and m.group(1) in need and m.group(1) not in labels: labels[m.group(1)] = m.group(2)

G = f'<{a.graph}>'
SUB = '<http://www.w3.org/2000/01/rdf-schema#subClassOf>'
SPR = '<http://www.w3.org/2000/01/rdf-schema#subPropertyOf>'
LAB = '<http://www.w3.org/2000/01/rdf-schema#label>'
n = 0
with open(a.out, 'w', encoding='utf-8') as o:
    for c in sorted(allc):
        for p in sorted(parents.get(c, ())):
            if p in allc: o.write(f'<{SNO}{c}> {SUB} <{SNO}{p}> {G} .\n'); n += 1
    for c in sorted(keep):
        for r, v in sorted(set(attrs.get(c, ()))):
            o.write(f'<{SNO}{c}> <{SNO}{r}> <{SNO}{v}> {G} .\n'); n += 1
    for r in sorted(rk):
        for p in sorted(subprop.get(r, ())):
            if p in rk: o.write(f'<{SNO}{r}> {SPR} <{SNO}{p}> {G} .\n'); n += 1
    for c in sorted(need):
        if c in labels: o.write(f'<{SNO}{c}> {LAB} "{labels[c]}" {G} .\n'); n += 1
print(f'{n} triples escritos en {a.out}', file=sys.stderr)
print('CODIGO\tETIQUETA\tATRIBUTOS (propios+heredados)')
for t in sorted(targets):
    own = [(r, v) for c in {t} | ancestors(t) for r, v in attrs.get(c, ())]
    s = '; '.join(sorted({f'{labels.get(r, r)} = {labels.get(v, v)}' for r, v in own}))
    print(f'{t}\t{labels.get(t, "?")}\t{s}')
