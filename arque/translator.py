"""P40 consumer of ARQUÉ proof artifacts. No automatic promotion or physical equivalence."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
from .core import ConceptError,concept,compare,evaluate,digest,canon,conversion_value,rational,normalize_graph,UNITS
MAX_RECORD=65536
SCHEMA='arque.translation.v1'
def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ConceptError("Chave JSON duplicada")
        out[k]=v
    return out
def _nonfinite(_):raise ConceptError("Numero nao finito")
def parse_json(text):
    import json
    if not isinstance(text,str) or len(text.encode("utf-8"))>MAX_RECORD:raise ConceptError("JSON local de ate 64 KiB")
    try:return json.loads(text,object_pairs_hook=_pairs,parse_constant=_nonfinite)
    except (ValueError,TypeError,RecursionError) as e:raise ConceptError("JSON invalido ou ambiguo") from e
def _bounded(value):
    try:
        if len(canon(value).encode('utf-8'))>MAX_RECORD:raise ConceptError('dados excedem 64 KiB')
    except (TypeError,ValueError,OverflowError) as e:raise ConceptError('JSON inválido') from e
def verify_mapping(obj):
    _bounded(obj)
    if not isinstance(obj,dict) or set(obj)!={'schema','hypothesis_id','hypothesis','concepts','evidence','scope','promotion','sha256'}:raise ConceptError('Contrato de mapa inválido')
    body={k:v for k,v in obj.items() if k!='sha256'}
    if obj['schema']!='arque.mapping.v1' or obj['scope']!='candidate-for-review' or obj['promotion'] is not False or digest(body)!=obj['sha256']:raise ConceptError('Mapa adulterado ou não candidato')
    h=obj['hypothesis'];cs=obj['concepts'];ev=obj['evidence']
    if not isinstance(h,dict) or set(h)!={'left','right','left_sha','right_sha','claim'} or not isinstance(cs,list) or len(cs)!=2 or not isinstance(ev,dict) or set(ev)!={'proof','cases'}:raise ConceptError('Mapa sem contrato/evidência')
    a,b=map(concept,cs)
    for key,c,hashkey in [('left',a,'left_sha'),('right',b,'right_sha')]:
        k=h[key]
        if not isinstance(k,list) or len(k)!=2 or k[0]!=c['id'] or type(k[1])!=int or k[1]<1 or digest(c)!=h[hashkey]:raise ConceptError('Versão/SHA do conceito divergente')
    if obj['hypothesis_id']!=digest(h)[:32]:raise ConceptError('Identidade de hipótese divergente')
    claim=h['claim']
    if not isinstance(claim,dict) or claim!=compare(a,b,claim.get('mapping')) or claim.get('status') not in ('candidate_conversion','candidate_analogy'):raise ConceptError('Hipótese incompatível/ambígua')
    proof=evaluate(a,b,claim,ev['cases'])
    if proof!=ev['proof'] or proof['status']!='supported_on_cases':raise ConceptError('Prova/refutação inválida, não reproduzível')
    return a,b,claim
def _conditions(src,a,b):
    if src.get('conditions')!=a['conditions']:raise ConceptError('Condições de entrada não correspondem à fonte')
    if set(a['conditions'])!=set(b['conditions']):raise ConceptError('Condições semânticas distintas; revisar ontologia, não presumir correspondência')
def _extra(src,required,accepted):
    extras={k:deepcopy(v) for k,v in src.items() if k not in required}
    if extras and accepted is not True:raise ConceptError('Campos sem destino: '+', '.join(sorted(extras))+'; revisão explícita requerida')
    return [{'field':k,'reason':'sem correspondência; preservado no registro de origem, ausente no derivado','source_value':v,'irreversible_from_target':True} for k,v in sorted(extras.items())]
def translate(mapping,source,allow_unmapped=False,structural_only=False):
    _bounded(source);a,b,claim=verify_mapping(mapping)
    if type(allow_unmapped)!=bool or type(structural_only)!=bool or not isinstance(source,dict):raise ConceptError('Parâmetros inválidos')
    required={'concept_id','domain','meaning','conditions'}|({'value','unit'} if a['kind']=='quantity' else {'graph'})
    if not required<=set(source):raise ConceptError('Campos de origem obrigatórios ausentes')
    if source['concept_id']!=a['id'] or source['domain']!=a['domain'] or source['meaning']!=a['meaning']:raise ConceptError('Entidade/domínio/significado não corresponde ao conceito fixado')
    _conditions(source,a,b)
    losses=_extra(source,required,allow_unmapped)
    if a['kind']=='quantity':
        if structural_only or source['unit']!=a['representation']['unit']:raise ConceptError('Unidade ou modo incompatível')
        y=conversion_value(a,b,source['value']);x=rational(source['value'])
        reverse=conversion_value(b,a,str(y))
        if reverse!=x:raise ConceptError('Inversa não preserva valor racional')
        target={'concept_id':b['id'],'domain':b['domain'],'meaning':b['meaning'],'conditions':deepcopy(b['conditions']),'value':str(y),'unit':b['representation']['unit']}
        invariants={'meaning':a['meaning'],'dimension':a['representation']['dimension'],'source_range':claim['valid_source_interval'],'source_unit':source['unit'],'target_unit':target['unit'],'roundtrip_exact':str(reverse)}
        mode='exact_quantity'
    else:
        if structural_only is not True or a['meaning']!=b['meaning']:raise ConceptError('Analogia estrutural requer confirmação explícita; significado físico não transportável')
        g=normalize_graph(source['graph'])
        if g!=a['representation']:raise ConceptError('Grafo fora do mapeamento pinado; registre novo conceito e prova')
        m=claim['mapping'];inv={v:k for k,v in m.items()}
        translated=normalize_graph({'nodes':[{'id':m[n['id']],'role':n['role']} for n in g['nodes']],'edges':[{'source':m[e['source']],'target':m[e['target']],'type':e['type']} for e in g['edges']]})
        reverse=normalize_graph({'nodes':[{'id':inv[n['id']],'role':n['role']} for n in translated['nodes']],'edges':[{'source':inv[e['source']],'target':inv[e['target']],'type':e['type']} for e in translated['edges']]})
        if translated!=b['representation'] or reverse!=g:raise ConceptError('Invariante/inversa não reproduzida')
        target={'concept_id':b['id'],'domain':b['domain'],'meaning':b['meaning'],'conditions':deepcopy(b['conditions']),'graph':translated}
        invariants={'roles':claim['invariants']['roles'],'nodes':claim['invariants']['nodes'],'edges':claim['invariants']['edges'],'ontology_mapping':m,'roundtrip_graph_sha256':digest(reverse),'semantic_scope':'structural only, not physical equivalence'}
        mode='structural_rename'
    result={'schema':SCHEMA,'mode':mode,'mapping':deepcopy(mapping),'mapping_sha256':mapping['sha256'],'source':deepcopy(source),'source_sha256':digest(source),'target':target,'target_sha256':digest(target),'invariants':invariants,'losses':losses,'roundtrip_status':'mapped_fields_exact; full target not reversible' if losses else 'exact_on_declared_representation','allow_unmapped':allow_unmapped,'structural_only':structural_only,'scope':'candidate-for-review; evidence declared, not externally authenticated','promotion':False}
    artifact={**result,'sha256':digest(result)};_bounded(artifact);return artifact
def visual_mapping(event_count,step_px,source_label='abstract event count'):
    # P40's count→pixel fixture is a declared abstract visualization, not a unit conversion,
    # music reconstruction, or a physical relationship.
    if source_label!='abstract event count':raise ConceptError('Somente contagem abstrata sintética')
    n=rational(event_count);step=rational(step_px)
    if n.denominator!=1 or n<0 or n>10000 or not 0<step<=1000:raise ConceptError('Contagem/escala visual fora do contrato')
    target=n*step
    if target>10**7:raise ConceptError('Visualização fora do limite')
    source={'event_count':str(n),'step_px':str(step),'label':source_label}
    out={'position_px':str(target)}
    body={'schema':SCHEMA,'mode':'abstract_visualization','registry_id':'arque.visual.count_to_pixel.v1','source':source,'source_sha256':digest(source),'target':out,'target_sha256':digest(out),'invariants':{'explicit_scale_px_per_event':str(step),'roundtrip_count':str(target/step)},'losses':[],'roundtrip_status':'exact with declared scale; target alone does not encode scale','scope':'visualization only; not unit or physical equivalence; no audio','promotion':False}
    return {**body,'sha256':digest(body)}
def validate_artifact(artifact):
    _bounded(artifact)
    if not isinstance(artifact,dict) or artifact.get('schema')!=SCHEMA:raise ConceptError('Artefato inválido')
    try:
        if artifact.get('mode')=='abstract_visualization':
            s=artifact['source'];want=visual_mapping(s['event_count'],s['step_px'],s['label'])
        else:want=translate(artifact['mapping'],artifact['source'],artifact['allow_unmapped'],artifact['structural_only'])
    except (KeyError,TypeError,AttributeError) as e:raise ConceptError('Campos de artefato inválidos') from e
    if artifact!=want:raise ConceptError('Artefato adulterado ou prova não reproduzível')
    return True
def export_artifact(artifact,path):
    validate_artifact(artifact);p=Path(path)
    if p.suffix.lower()!='.json':raise ConceptError('JSON obrigatório')
    data=canon(artifact).encode('utf-8')
    if len(data)>MAX_RECORD:raise ConceptError('JSON local de ate 64 KiB')
    with p.open('xb') as f:f.write(data)
def read_artifact(path):
    import json
    p=Path(path)
    if not p.is_file() or p.is_symlink() or p.stat().st_size>MAX_RECORD:raise ConceptError('JSON local de até 64 KiB')
    with p.open('rb') as f:data=f.read(MAX_RECORD+1)
    if len(data)>MAX_RECORD:raise ConceptError('JSON local de ate 64 KiB')
    raw=parse_json(data.decode('utf-8-sig'));validate_artifact(raw);return raw
