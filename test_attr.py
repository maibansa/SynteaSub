import os
os.environ.setdefault("SEMDLTL_DB", "/media/ezpeleta/data_1T/shared/owlreasoner/SynteaSub/store_1000_6_20_h")
import my_propositions_new as p

def graph_with(code):
    rows = list(p.store.query(f"SELECT ?g WHERE {{ GRAPH ?g {{ ?x <http://example.org/ontology/clinicalCode> <http://snomed.info/id/{code}> }} }} LIMIT 1"))
    return "<" + rows[0][0].value + ">" if rows else None

G = {c: graph_with(c) for c in ("195967001", "426990007", "73761001", "68496003", "274031008", "24623002", "122548005")}
print("eventos de prueba:", G)
FS, PS, MET, INT = 363698007, 363704007, 260686004, 363703001
casos = [
 ("asma: zona afectada <= aparato respiratorio (20139000)", p.HasAttribute(G["195967001"], FS, 20139000), True),
 ("asma: zona afectada <= piel (39937001)",                  p.HasAttribute(G["195967001"], FS, 39937001), False),
 ("mamografia de cribado: intencion cribado",                p.HasAttribute(G["24623002"], INT, 360156006), True),
 ("biopsia de mama: metodo biopsia",                         p.HasAttribute(G["122548005"], MET, 129314006), True),
 ("SiteMatches asma ~ oxigenoterapia domiciliaria",          p.SiteMatches(G["195967001"], G["426990007"]), True),
 ("SiteMatches asma ~ colonoscopia",                         p.SiteMatches(G["195967001"], G["73761001"]), False),
 ("SiteMatches polipo de colon ~ colonoscopia",              p.SiteMatches(G["68496003"], G["73761001"]), True),
 ("SiteMatches polipo de colon ~ polipectomia rectal (colon y recto no se contienen)", p.SiteMatches(G["68496003"], G["274031008"]), False),
]
for n, o, e in casos: print("OK   " if o == e else "FALLO", n, "->", o)
