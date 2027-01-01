"""Optional, pinned reuse of MÉTRON through sibling FOTRIZ's proven adapter."""
from pathlib import Path
import hashlib,types
from .core import normalize_graph,ConceptError
ROOT=Path(__file__).resolve().parents[2]/'FOTRIZ'
RUNTIME_SHA='03c48e2e9ce4268618d2f066993dd05df0da68788aed9c91451257ea8248a3e2'
BINDINGS_SHA='72f1edac9d7e031e6cef6fe486c351112550d6e5915dd66e31831e30d736eda5'
def diagnostic(graph):
    g=normalize_graph(graph)
    runtime=ROOT/'fotriz'/'runtime.py';binding=ROOT/'bindings.json'
    if not runtime.is_file() or not binding.is_file():raise ConceptError('FOTRIZ/MÉTRON indisponível; diagnóstico opcional')
    data=runtime.read_bytes()
    if hashlib.sha256(data).hexdigest()!=RUNTIME_SHA or hashlib.sha256(binding.read_bytes()).hexdigest()!=BINDINGS_SHA:
        raise ConceptError('Versão FOTRIZ não revisada para este adaptador')
    # The exact, previously tested application snapshot is pinned, not a dynamic plugin or caller-supplied path.
    m=types.ModuleType('_fotriz_pinned_runtime');m.__file__=str(runtime)
    exec(compile(data,str(runtime),'exec'),m.__dict__)
    receipt=m.run_motor('metron',{'tipo':'grafo','dado':g},ROOT)
    return {'status':'diagnostic_only','not_equivalence':True,'receipt':receipt}
