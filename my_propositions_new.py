import sys
import time
from pyoxigraph import Store

import os
# Ruta del store: variable de entorno SEMDLTL_DB (permite lanzar varias configuraciones) o la ruta por defecto
DB_PATH = os.environ.get("SEMDLTL_DB", "/media/ezpeleta/data_1T/shared/owlreasoner/SynteaSub/store_1000_6_20_h")
# Grafo donde esta cargado el fragmento de SNOMED CT (ver load_fragment.py); debe coincidir con --graph de extract_fragment.py
ONTOLOGY_GRAPH = "<http://example.org/SnomedOntology>"
# Inicializamos el store una sola vez para todas las consultas
store = Store(DB_PATH)

def ask_query(q):
    t0 = time.perf_counter()
    result = bool(store.query(q))
    t1 = time.perf_counter()
   # print(f"  ask_query: {t1-t0:.4f}s -> {result}")
    return result


def IsDiagnosis(g1):
    q = f"""
    PREFIX snomed: <http://snomed.info/snomed#>
    PREFIX sct: <http://snomed.info/id/>

    ASK WHERE {{
        GRAPH {g1} {{
            ?s <http://example.org/ontology/hasStateType> "Encounter"
        }}
    }}"""
    return ask_query(q)


def IsMedication(g1):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?s ont:hasStateType "MedicationOrder" .
        }}
    }}"""
    return ask_query(q)


def IsCarePlanActivity(g1):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?s ont:hasStateType "CarePlanStart" .
        }}
    }}"""
    return ask_query(q)


def IsProcedure(g1):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?s ont:hasStateType "Procedure" .
        }}
    }}"""
    return ask_query(q)


def HasSnomedCode(g1, code):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?event ont:executes ?proc .
            ?proc ont:clinicalCode <http://snomed.info/id/{code}> .
        }}
    }}"""
    return ask_query(q)


def RequiresAttribute(g1, attr_name):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?event ont:executes ?proc .
            ?proc ont:managesAttribute "{attr_name}" .
        }}
    }}"""
    return ask_query(q)


def AuditTrail(g1, g2):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
        }}
    }}"""
    return ask_query(q)


def SameSnomedCode(g1, g2):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?event1 ont:executes ?proc1 .
            ?proc1 ont:clinicalCode ?snomedCode .
        }}
        GRAPH {g2} {{
            ?event2 ont:executes ?proc2 .
            ?proc2 ont:clinicalCode ?snomedCode .
            FILTER(CONTAINS(STR(?snomedCode), "snomed.info"))
        }}
    }}"""
    return ask_query(q)


def IsSnomedFollowup(g1, g2):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?e1 ont:executes ?p1 .
            ?p1 ont:clinicalCode ?c1 .
        }}
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
            ?e2 ont:executes ?p2 .
            ?p2 ont:clinicalCode ?c2 .
        }}
        FILTER(CONTAINS(STR(?c1), "snomed.info") && CONTAINS(STR(?c2), "snomed.info"))
    }}"""
    return ask_query(q)


def DiagnosisMatchesTreatment(g1, g2):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?e1 ont:hasStateType "Encounter" .
            ?e1 ont:executes ?p1 .
            ?p1 ont:clinicalCode ?diagCode .
        }}
        GRAPH {g2} {{
            ?e2 ont:hasStateType "MedicationOrder" .
            ?e2 ont:executes ?p2 .
            ?p2 ont:clinicalCode ?treatCode .
            FILTER(CONTAINS(STR(?diagCode), "snomed.info"))
        }}
    }}"""
    return ask_query(q)


def FollowsWithDiagnosis(g1, g2):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
            ?event ont:hasStateType "Encounter" .
        }}
    }}"""
    return ask_query(q)


def SnomedChain3(g1, g2, g3):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?e1 ont:executes ?p1 .
            ?p1 ont:clinicalCode ?snomed .
        }}
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
            ?e2 ont:executes ?p2 .
            ?p2 ont:clinicalCode ?snomed .
        }}
        GRAPH {g3} {{
            {g3} ont:follows {g2} .
            ?e3 ont:executes ?p3 .
            ?p3 ont:clinicalCode ?snomed .
        }}
        FILTER(CONTAINS(STR(?snomed), "snomed.info"))
    }}"""
    return ask_query(q)


def DiagnosisTreatmentSnomed(g1, g2, g3):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?e1 ont:hasStateType "Encounter" .
            ?e1 ont:executes ?p1 .
            ?p1 ont:clinicalCode ?code1 .
        }}
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
            ?e2 ont:hasStateType "MedicationOrder" .
        }}
        GRAPH {g3} {{
            {g3} ont:follows {g2} .
            ?e3 ont:executes ?p3 .
            ?p3 ont:clinicalCode ?code1 .
        }}
        FILTER(CONTAINS(STR(?code1), "snomed.info"))
    }}"""
    return ask_query(q)


def SnomedEvolution(g1, g2, g3):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{
            ?e1 ont:executes ?p1 .
            ?p1 ont:clinicalCode ?c1 .
        }}
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
        }}
        GRAPH {g3} {{
            {g3} ont:follows {g2} .
            ?e3 ont:executes ?p3 .
            ?p3 ont:clinicalCode ?c3 .
        }}
        FILTER(CONTAINS(STR(?c1), "snomed.info") && CONTAINS(STR(?c3), "snomed.info"))
    }}"""
    return ask_query(q)


def MultiSnomedValidation(g1, g2, g3):
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        GRAPH {g1} {{ ?e1 ont:executes ?p1 . ?p1 ont:clinicalCode ?c1 . }}
        GRAPH {g2} {{
            {g2} ont:follows {g1} .
            ?e2 ont:executes ?p2 . ?p2 ont:clinicalCode ?c2 .
        }}
        GRAPH {g3} {{ {g3} ont:follows {g2} . }}
        FILTER(CONTAINS(STR(?c1), "snomed.info") && CONTAINS(STR(?c2), "snomed.info") && ?c1 != ?c2)
    }}"""
    return ask_query(q)


# ---------------------------------------------------------------------------
# Proposiciones con jerarquia de SNOMED CT (nuevo)
# ---------------------------------------------------------------------------
def _code(c):
    """Acepta 123, '123' o "'123'" y devuelve el codigo como cadena de digitos."""
    return str(c).strip().strip("'\"")


def IsSubsumedBy(g1, code):
    """El evento ejecuta un procedimiento cuyo codigo SNOMED CT es 'code' o un descendiente
    suyo en el fragmento de la ontologia (rdfs:subClassOf*)."""
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    ASK WHERE {{
        GRAPH {g1} {{
            ?event ont:executes ?proc .
            ?proc ont:clinicalCode ?c .
        }}
        GRAPH {ONTOLOGY_GRAPH} {{
            ?c rdfs:subClassOf* <http://snomed.info/id/{_code(code)}> .
        }}
    }}"""
    return ask_query(q)


def HasAnySnomedCode(g1, codes):
    """Linea base plana de IsSubsumedBy: disyuncion de codigos exactos, sin ontologia.
    'codes' es una cadena con codigos separados por '|' o ',' (p. ej. '64572001|195967001')."""
    lst = [_code(c) for c in str(codes).replace(",", "|").split("|") if _code(c)]
    values = " ".join(f"<http://snomed.info/id/{c}>" for c in lst)
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    ASK WHERE {{
        VALUES ?c {{ {values} }}
        GRAPH {g1} {{
            ?event ont:executes ?proc .
            ?proc ont:clinicalCode ?c .
        }}
    }}"""
    return ask_query(q)


def HasAttribute(g1, role, value):
    """El evento ejecuta un procedimiento cuyo concepto SNOMED CT (o alguno de sus ancestros, por herencia de
    definicion) tiene el atributo 'role' (o un subrol) con un valor que es 'value' o un descendiente suyo.
    Ej.: HasAttribute(x[Snomed], 363698007, 89187006)  -> zona afectada = estructura de via aerea (o descendiente)."""
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    ASK WHERE {{
        GRAPH {g1} {{
            ?event ont:executes ?proc .
            ?proc ont:clinicalCode ?c .
        }}
        GRAPH {ONTOLOGY_GRAPH} {{
            ?r rdfs:subPropertyOf* <http://snomed.info/id/{_code(role)}> .
            ?c rdfs:subClassOf* ?a .
            ?a ?r ?v .
            ?v rdfs:subClassOf* <http://snomed.info/id/{_code(value)}> .
        }}
    }}"""
    return ask_query(q)


def SiteMatches(g1, g2):
    """La zona afectada (Finding site, 363698007) del concepto del primer evento coincide con el sitio de
    procedimiento (Procedure site, 363704007, y sus subroles) del concepto del segundo, o una es parte/subtipo
    de la otra (subsuncion en cualquier sentido). Usa atributos de definicion heredados por is-a."""
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    ASK WHERE {{
        GRAPH {g1} {{ ?e1 ont:executes ?p1 . ?p1 ont:clinicalCode ?c1 . }}
        GRAPH {g2} {{ ?e2 ont:executes ?p2 . ?p2 ont:clinicalCode ?c2 . }}
        GRAPH {ONTOLOGY_GRAPH} {{
            ?r1 rdfs:subPropertyOf* <http://snomed.info/id/363698007> .
            ?c1 rdfs:subClassOf* ?a1 .
            ?a1 ?r1 ?v .
            ?r2 rdfs:subPropertyOf* <http://snomed.info/id/363704007> .
            ?c2 rdfs:subClassOf* ?a2 .
            ?a2 ?r2 ?w .
            {{ ?v rdfs:subClassOf* ?w }} UNION {{ ?w rdfs:subClassOf* ?v }}
        }}
    }}"""
    return ask_query(q)

def AttributeMatch(g1, role1, g2, role2):
    """Generaliza SiteMatches: algun valor del atributo role1 del concepto del primer evento coincide con algun
    valor del atributo role2 del concepto del segundo (iguales, o uno subsume al otro). Ambos con herencia is-a
    y jerarquia de roles. SiteMatches(g1,g2) == AttributeMatch(g1, 363698007, g2, 363704007)."""
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    ASK WHERE {{
        GRAPH {g1} {{ ?e1 ont:executes ?p1 . ?p1 ont:clinicalCode ?c1 . }}
        GRAPH {g2} {{ ?e2 ont:executes ?p2 . ?p2 ont:clinicalCode ?c2 . }}
        GRAPH {ONTOLOGY_GRAPH} {{
            ?r1 rdfs:subPropertyOf* <http://snomed.info/id/{_code(role1)}> .
            ?c1 rdfs:subClassOf* ?a1 .
            ?a1 ?r1 ?v .
            ?r2 rdfs:subPropertyOf* <http://snomed.info/id/{_code(role2)}> .
            ?c2 rdfs:subClassOf* ?a2 .
            ?a2 ?r2 ?w .
            {{ ?v rdfs:subClassOf* ?w }} UNION {{ ?w rdfs:subClassOf* ?v }}
        }}
    }}"""
    return ask_query(q)


def ConceptMatchesAttribute(g1, g2, role):
    """El concepto del primer evento coincide (igual, o uno subsume al otro) con algun valor del atributo 'role'
    del concepto del segundo evento. Ej.: role=363702006 (Has focus): un cribado cuyo foco es ese trastorno."""
    q = f"""
    PREFIX ont: <http://example.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    ASK WHERE {{
        GRAPH {g1} {{ ?e1 ont:executes ?p1 . ?p1 ont:clinicalCode ?c1 . }}
        GRAPH {g2} {{ ?e2 ont:executes ?p2 . ?p2 ont:clinicalCode ?c2 . }}
        GRAPH {ONTOLOGY_GRAPH} {{
            ?r rdfs:subPropertyOf* <http://snomed.info/id/{_code(role)}> .
            ?c2 rdfs:subClassOf* ?a .
            ?a ?r ?v .
            {{ ?c1 rdfs:subClassOf* ?v }} UNION {{ ?v rdfs:subClassOf* ?c1 }}
        }}
    }}"""
    return ask_query(q)