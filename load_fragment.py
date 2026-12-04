#!/usr/bin/env python3
"""Carga fragmento.nq (grafo de la ontologia) en un store de Oxigraph ya existente.
Uso: python3 load_fragment.py RUTA_STORE fragmento.nq
Cierre antes cualquier proceso que tenga abierto el store (Oxigraph lo bloquea)."""
import sys
from pyoxigraph import Store, RdfFormat
store = Store(sys.argv[1])
with open(sys.argv[2], "rb") as f:
    store.bulk_load(f, format=RdfFormat.N_QUADS)
store.flush()
print("cargado; quads en el store:", len(store))
