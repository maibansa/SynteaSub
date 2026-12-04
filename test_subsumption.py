import os
os.environ.setdefault("SEMDLTL_DB", "/media/ezpeleta/data_1T/shared/owlreasoner/SynteaSub/store_1000_6_20_h")
import my_propositions_new as p

ONT = p.ONTOLOGY_GRAPH
print("quads en el store:", len(p.store))
print("fragmento cargado (609328004 subClassOf 420134006):", p.ask_query(f"""
  ASK {{ GRAPH {ONT} {{ <http://snomed.info/id/609328004>
        <http://www.w3.org/2000/01/rdf-schema#subClassOf> <http://snomed.info/id/420134006> }} }}"""))

# Busca en el propio store un evento con codigo 609328004 (no depende de que el store coincida con el .nq)
rows = list(p.store.query("""
  SELECT ?g WHERE { GRAPH ?g { ?proc <http://example.org/ontology/clinicalCode> <http://snomed.info/id/609328004> } } LIMIT 1"""))
if not rows:
    print("FALLO: el store no tiene ningun evento con el codigo 609328004"); raise SystemExit
g = "<" + rows[0][0].value + ">"
print("evento de prueba:", g)
casos = [
    ("IsSubsumedBy 420134006 (Propensity to adverse reaction)", p.IsSubsumedBy(g, 420134006), True),
    ("IsSubsumedBy 404684003 (Clinical finding)",              p.IsSubsumedBy(g, 404684003), True),
    ("IsSubsumedBy 64572001  (Disease)",                       p.IsSubsumedBy(g, 64572001),  False),
    ("IsSubsumedBy 71388002  (Procedure)",                     p.IsSubsumedBy(g, 71388002),  False),
    ("HasAnySnomedCode 609328004|195967001",                   p.HasAnySnomedCode(g, "609328004|195967001"), True),
]
for nombre, obtenido, esperado in casos:
    print("OK  " if obtenido == esperado else "FALLO", nombre, "->", obtenido)