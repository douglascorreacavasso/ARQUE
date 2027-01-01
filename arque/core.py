from __future__ import annotations
from contextlib import closing,contextmanager
from fractions import Fraction
from pathlib import Path
import hashlib,json,re,sqlite3,uuid
MAX_NODES=32
MAX_EDGES=128
MAX_EXAMPLES=64
DIMENSIONS={'length':(1,0,0,0,0,0,0),'duration':(0,0,1,0,0,0,0),'temperature-absolute':(0,0,0,0,1,0,0),'temperature-delta':(0,0,0,0,1,0,0),'energy':(2,1,-2,0,0,0,0),'torque':(2,1,-2,0,0,0,0)}
# Exact affine transformation table limited to explicitly declared concepts.
# canonical = value*scale + offset; no generic conversion engine or physical inference.
UNITS={'m':('length',Fraction(1),Fraction(0)),'cm':('length',Fraction(1,100),Fraction(0)),'km':('length',Fraction(1000),Fraction(0)),
       's':('duration',Fraction(1),Fraction(0)),'min':('duration',Fraction(60),Fraction(0)),'h':('duration',Fraction(3600),Fraction(0)),
       'K':('temperature-absolute',Fraction(1),Fraction(0)),'degC':('temperature-absolute',Fraction(1),Fraction('273.15')),
       'deltaK':('temperature-delta',Fraction(1),Fraction(0)),'deltaC':('temperature-delta',Fraction(1),Fraction(0)),
       'J':('energy',Fraction(1),Fraction(0)),'N*m':('torque',Fraction(1),Fraction(0))}
class ConceptError(ValueError):pass
class HypothesisNotFound(ConceptError):pass
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode('utf-8')).hexdigest()
def str_field(x,label,limit=200):
    if type(x) is not str or not 1<=len(x.strip())<=limit or any(ord(c)<32 for c in x):raise ConceptError(f'{label}: texto inválido')
    return x.strip()
def rational(value):
    if type(value) not in (str,int) or len(str(value))>48 or not re.fullmatch(r'[-+]?\d+(?:\.\d+|/\d+)?',str(value)):raise ConceptError('número racional explícito requerido')
    try:v=Fraction(value)
    except (ZeroDivisionError,ValueError) as e:raise ConceptError('fração inválida') from e
    if abs(v)>10**12 or v.denominator>10**12:raise ConceptError('número excede limites')
    return v
def normalize_graph(g):
    if not isinstance(g,dict) or set(g)!={'nodes','edges'}:raise ConceptError('grafo exige nodes e edges')
    nodes=g['nodes'];edges=g['edges']
    if not isinstance(nodes,list) or not 1<=len(nodes)<=MAX_NODES or not isinstance(edges,list) or len(edges)>MAX_EDGES:raise ConceptError('grafo excede limites')
    nn=[];ids=set()
    for n in nodes:
        if not isinstance(n,dict) or set(n)!={'id','role'}:raise ConceptError('nó inválido')
        i=str_field(n['id'],'ID nó',40);r=str_field(n['role'],'Papel',60)
        if i in ids:raise ConceptError('ID duplicado')
        ids.add(i);nn.append({'id':i,'role':r})
    ee=[];seen=set()
    for e in edges:
        if not isinstance(e,dict) or set(e)!={'source','target','type'}:raise ConceptError('aresta inválida')
        a,b,t=e['source'],e['target'],str_field(e['type'],'Relação',60)
        if type(a) is not str or type(b) is not str or a not in ids or b not in ids:raise ConceptError('Aresta órfã')
        if a==b:raise ConceptError('Laço fora do contrato deste laboratório')
        if (a,b,t) in seen:raise ConceptError('Aresta duplicada')
        seen.add((a,b,t));ee.append({'source':a,'target':b,'type':t})
    return {'nodes':sorted(nn,key=lambda n:n['id']),'edges':sorted(ee,key=lambda e:(e['source'],e['target'],e['type']))}
def graph_structure_signature(raw):
    """Conservative label-invariant signature: equality means not distinct enough.
    This is WL-style typed directional refinement, not a complete isomorphism
    solver. Graphs that cannot be distinguished are withheld as new evidence.
    """
    g=normalize_graph(raw);roles={n["id"]:n["role"] for n in g["nodes"]}
    incoming={k:[] for k in roles};outgoing={k:[] for k in roles}
    for e in g["edges"]:
        outgoing[e["source"]].append((e["type"],e["target"]))
        incoming[e["target"]].append((e["type"],e["source"]))
    colors={k:digest(["role",r]) for k,r in roles.items()}
    for _ in roles:
        colors={k:digest([colors[k],sorted((t,colors[v]) for t,v in incoming[k]),sorted((t,colors[v]) for t,v in outgoing[k])]) for k in roles}
    edge_colors=sorted((colors[e["source"]],colors[e["target"]],e["type"]) for e in g["edges"])
    return digest([sorted(colors.values()),edge_colors])
def graph_pair_signature(a,b):
    return digest(sorted([graph_structure_signature(a),graph_structure_signature(b)]))
def concept(raw):
    required={'id','domain','definition','kind','meaning','conditions','source','representation'}
    if not isinstance(raw,dict) or set(raw)!=required:raise ConceptError('campos do conceito incompatíveis')
    c={k:str_field(raw[k],k,300 if k=='definition' else 80) for k in ('id','domain','definition','kind','meaning')}
    conditions=raw['conditions']
    if not isinstance(conditions,list) or len(conditions)>12:raise ConceptError('condições inválidas')
    c['conditions']=[str_field(v,'Condição',160) for v in conditions]
    source=raw['source']
    if source is None:c['source']=None
    elif isinstance(source,dict) and set(source)=={'ref','sha256'} and type(source['sha256']) is str and re.fullmatch('[0-9a-f]{64}',source['sha256']):
        c['source']={'ref':str_field(source['ref'],'Fonte',300),'sha256':source['sha256']}
    else:raise ConceptError('origem deve conter referência e SHA256')
    r=raw['representation']
    if c['kind']=='quantity':
        if not isinstance(r,dict) or set(r)!={'unit','dimension','minimum','maximum'}:raise ConceptError('representação de quantidade inválida')
        dim=r['dimension']
        if not isinstance(dim,list) or len(dim)!=7 or any(type(x) is not int or abs(x)>8 for x in dim):raise ConceptError('dimensão deve conter 7 expoentes')
        unit=str_field(r['unit'],'Unidade',20)
        lo=rational(r['minimum']);hi=rational(r['maximum'])
        if lo>hi:raise ConceptError('intervalo invertido')
        c['representation']={'unit':unit,'dimension':dim,'minimum':str(lo),'maximum':str(hi)}
    elif c['kind']=='graph':c['representation']=normalize_graph(r)
    else:raise ConceptError('tipo quantity ou graph')
    return c
def conversion_value(left,right,value):
    a,b=left['representation'],right['representation']
    if a['unit'] not in UNITS or b['unit'] not in UNITS:raise ConceptError('Unidade não registrada')
    ma,sa,oa=UNITS[a['unit']];mb,sb,ob=UNITS[b['unit']]
    if ma!=mb or left['meaning']!=right['meaning'] or left['meaning']!=ma or a['dimension']!=b['dimension'] or tuple(a['dimension'])!=DIMENSIONS[ma]:raise ConceptError('semântica/dimensão incompatível')
    x=rational(value)
    if not rational(a['minimum'])<=x<=rational(a['maximum']):raise ConceptError('fora do intervalo fonte')
    y=(x*sa+oa-ob)/sb
    if ma=='temperature-absolute' and x*sa+oa<0:raise ConceptError('temperatura absoluta negativa')
    if not rational(b['minimum'])<=y<=rational(b['maximum']):raise ConceptError('fora do intervalo destino')
    return y
def graph_compare(a,b,mapping=None):
    a=normalize_graph(a);b=normalize_graph(b)
    ra={n['id']:n['role'] for n in a['nodes']}; rb={n['id']:n['role'] for n in b['nodes']}
    if len(ra)!=len(rb):return {'status':'reject','reason':'quantidade de nós diferente','mapping':{}}
    if mapping is None:
        if len(set(ra.values()))!=len(ra) or len(set(rb.values()))!=len(rb):
            return {'status':'unknown','reason':'papéis ambíguos; forneça mapeamento explícito','mapping':{}}
        inv={v:k for k,v in rb.items()}
        if set(ra.values())!=set(inv):return {'status':'reject','reason':'papéis distintos','mapping':{}}
        mapping={k:inv[v] for k,v in ra.items()}
    if not isinstance(mapping,dict) or any(type(v) is not str for v in mapping.values()) or set(mapping)!=set(ra) or set(mapping.values())!=set(rb) or len(mapping)!=len(set(mapping.values())):
        return {'status':'reject','reason':'mapeamento não bijetivo','mapping':{}}
    if any(ra[k]!=rb[v] for k,v in mapping.items()):return {'status':'reject','reason':'papel não preservado','mapping':mapping}
    translated={(mapping[e['source']],mapping[e['target']],e['type']) for e in a['edges']}
    expected={(e['source'],e['target'],e['type']) for e in b['edges']}
    if translated!=expected:return {'status':'reject','reason':'relações dirigidas/tipadas não preservadas','mapping':mapping}
    return {'status':'candidate_analogy','reason':'isomorfismo estrutural no mapeamento declarado, não equivalência semântica/física','mapping':mapping,'invariants':{'nodes':len(ra),'edges':len(translated),'roles':sorted(ra.values())}}
def compare(left,right,mapping=None):
    a=concept(left);b=concept(right)
    if not a['source'] or not b['source'] or not a['conditions'] or not b['conditions']:
        return {'status':'unknown','reason':'fonte e condições explícitas necessárias'}
    if a['kind']!=b['kind']:return {'status':'reject','reason':'tipos diferentes'}
    if a['kind']=='graph':return graph_compare(a['representation'],b['representation'],mapping)
    ar,br=a['representation'],b['representation']
    if ar['dimension']!=br['dimension']:return {'status':'reject','reason':'dimensões distintas'}
    if a['meaning']!=b['meaning']:return {'status':'reject','reason':'mesma dimensão não implica mesma semântica'}
    if ar['unit'] not in UNITS or br['unit'] not in UNITS:return {'status':'unknown','reason':'unidade fora do catálogo'}
    ma,sa,oa=UNITS[ar['unit']];mb,sb,ob=UNITS[br['unit']]
    if ma!=mb or ma!=a['meaning'] or tuple(ar['dimension'])!=DIMENSIONS[ma]:
        return {'status':'reject','reason':'unidade, dimensão ou semântica incompatível'}
    lo=max(rational(ar['minimum']),(rational(br['minimum'])*sb+ob-oa)/sa)
    hi=min(rational(ar['maximum']),(rational(br['maximum'])*sb+ob-oa)/sa)
    if ma=='temperature-absolute':lo=max(lo,-oa/sa)
    if lo>hi:return {'status':'reject','reason':'intervalos sem interseção'}
    return {'status':'candidate_conversion','reason':'conversão de unidade da mesma grandeza declarada; não equivalência entre domínios','scale':str(sa/sb),'offset':str((oa-ob)/sb),'valid_source_interval':[str(lo),str(hi)],'condition_scope':'declared-not-empirically-verified'}
def evaluate(left,right,claim,cases):
    a=concept(left);b=concept(right)
    expected=compare(a,b,claim.get('mapping'))
    if claim!=expected or claim['status'] not in ('candidate_conversion','candidate_analogy'):raise ConceptError('hipótese não admissível ou adulterada')
    if not isinstance(cases,list) or not 3<=len(cases)<=MAX_EXAMPLES:raise ConceptError('3–64 exemplos independentes necessários')
    seen=set();out=[];pos=neg=0
    original_pair=graph_pair_signature(a["representation"],b["representation"]) if claim["status"]=="candidate_analogy" else None
    for row in cases:
        if not isinstance(row,dict) or type(row.get('expected')) is not str:raise ConceptError('contraexemplo inválido')
        row_sha=digest(row)
        if row_sha in seen:raise ConceptError('exemplo duplicado')
        seen.add(row_sha)
        if claim['status']=='candidate_conversion':
            if set(row)!={'value','expected'}:raise ConceptError('caso exige value/expected')
            # Distinct values cannot be counted twice by alternate string representation.
            key=('value',str(rational(row['value'])))
            if key in seen:raise ConceptError('valor repetido')
            seen.add(key)
            if row['expected']=='reject':neg+=1
            else:pos+=1
            try:
                y=conversion_value(a,b,row['value'])
                passed=row['expected']!='reject' and y==rational(row['expected']) and conversion_value(b,a,str(y))==rational(row['value'])
                result=str(y)
            except ConceptError:
                passed=row['expected']=='reject';result='reject'
        else:
            if set(row) not in ({'left','right','expected'},{'left','right','mapping','expected'}) or row['expected'] not in ('candidate_analogy','reject','unknown'):raise ConceptError('exemplo de grafo inválido')
            if row['expected']=='candidate_analogy':pos+=1
            elif row['expected']=='reject':neg+=1
            # Source/target topology and roles must vary from original claim for independent analogue.
            ga=normalize_graph(row['left']);gb=normalize_graph(row['right'])
            identity=graph_pair_signature(ga,gb)
            if identity==original_pair:raise ConceptError("Não repetir a estrutura da proposta, mesmo renomeada ou invertida")
            if identity in seen:raise ConceptError("Estrutura de par de grafos repetida ou indistinguível")
            seen.add(identity)
            result=graph_compare(ga,gb,row.get('mapping'))['status'];passed=result==row['expected']
        out.append({'case_sha256':row_sha,'expected':row['expected'],'actual':result,'pass':passed})
    if pos<2 or neg<1:raise ConceptError('mínimo 2 positivos + 1 contraexemplo')
    ok=all(r['pass'] for r in out)
    result='supported_on_cases' if ok else 'refuted'
    proof={'status':result,'claim_status':claim['status'],'scope':'declared_examples_only','positive':pos,'negative':neg,'cases':out,'claim_sha256':digest(claim),'independent_origin':'caller-declared; no external truth authentication'}
    return {**proof,'proof_sha256':digest(proof)}
SCHEMA="""
CREATE TABLE IF NOT EXISTS concepts(id TEXT,version INTEGER,body TEXT NOT NULL,sha TEXT NOT NULL,PRIMARY KEY(id,version));
CREATE TABLE IF NOT EXISTS hypotheses(id TEXT PRIMARY KEY,left_id TEXT,left_version INTEGER,right_id TEXT,right_version INTEGER,claim TEXT NOT NULL,sha TEXT NOT NULL,FOREIGN KEY(left_id,left_version) REFERENCES concepts(id,version),FOREIGN KEY(right_id,right_version) REFERENCES concepts(id,version));
CREATE TABLE IF NOT EXISTS evidence(seq INTEGER PRIMARY KEY AUTOINCREMENT,hypothesis_id TEXT NOT NULL REFERENCES hypotheses(id),body TEXT NOT NULL,sha TEXT NOT NULL);
"""
class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(self._db()) as db, db:
            db.executescript(SCHEMA)
            for table in ('concepts','hypotheses','evidence'):
                for action in ('UPDATE','DELETE'):db.execute(f"CREATE TRIGGER IF NOT EXISTS no_{table}_{action} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'histórico imutável'); END")
    def _db(self):
        db=sqlite3.connect(self.path,timeout=5);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON');return db
    def add(self,raw):
        c=concept(raw);h=digest(c)
        with closing(self._db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            last=db.execute('SELECT version,sha FROM concepts WHERE id=? ORDER BY version DESC LIMIT 1',(c['id'],)).fetchone()
            if last and last['sha']==h:return c['id'],last['version']
            v=1 if not last else last['version']+1
            db.execute('INSERT INTO concepts VALUES(?,?,?,?)',(c['id'],v,canon(c),h))
        return c['id'],v
    @staticmethod
    def _read_concept(db,key):
        r=db.execute('SELECT * FROM concepts WHERE id=? AND version=?',key).fetchone()
        if not r:raise ConceptError('conceito versão não encontrado')
        c=json.loads(r['body'])
        if digest(c)!=r['sha'] or c.get("id")!=r["id"] or concept(c)!=c:raise ConceptError('conceito adulterado')
        return c
    def get(self,key):
        with closing(self._db()) as db:return self._read_concept(db,key)
    def all(self):
        with closing(self._db()) as db:return [{'id':r['id'],'version':r['version'],'sha':r['sha'],'body':json.loads(r['body'])} for r in db.execute('SELECT * FROM concepts ORDER BY id,version')]
    def propose(self,left,right,mapping=None):
        a,b=self.get(left),self.get(right);claim=compare(a,b,mapping)
        body={'left':list(left),'right':list(right),'left_sha':digest(a),'right_sha':digest(b),'claim':claim}
        key=digest(body)[:32]
        with closing(self._db()) as db,db:
            db.execute('INSERT OR IGNORE INTO hypotheses VALUES(?,?,?,?,?,?,?)',(key,*left,*right,canon(body),digest(body)))
        return key
    @staticmethod
    def _read_hypothesis(db,key):
        r=db.execute('SELECT * FROM hypotheses WHERE id=?',(key,)).fetchone()
        if not r:raise HypothesisNotFound('hipótese não encontrada')
        body=json.loads(r['claim'])
        if digest(body)!=r['sha'] or digest(body)[:32]!=key or body.get("left")!=[r["left_id"],r["left_version"]] or body.get("right")!=[r["right_id"],r["right_version"]]:raise ConceptError('hipótese adulterada')
        return body
    def hypothesis(self,key):
        with closing(self._db()) as db:return self._read_hypothesis(db,key)
    def validate(self,key,cases):
        h=self.hypothesis(key);proof=evaluate(self.get(h['left']),self.get(h['right']),h['claim'],cases)
        record={'proof':proof,'cases':cases}
        with closing(self._db()) as db,db:db.execute('INSERT INTO evidence(hypothesis_id,body,sha) VALUES(?,?,?)',(key,canon(record),digest(record)))
        return proof
    def refute(self,key,reason):
        self.hypothesis(key);record={'proof':{'status':'refuted','scope':'manual-objection','reason':str_field(reason,'Motivo',300)},'cases':[]}
        with closing(self._db()) as db,db:db.execute('INSERT INTO evidence(hypothesis_id,body,sha) VALUES(?,?,?)',(key,canon(record),digest(record)))
    def list_hypotheses(self):
        with closing(self._db()) as db:
            keys=[r[0] for r in db.execute('SELECT id FROM hypotheses ORDER BY id')]
        return [(k,self.hypothesis(k),self.latest(k)) for k in keys]
    def latest(self,key):
        with closing(self._db()) as db:r=db.execute('SELECT body,sha FROM evidence WHERE hypothesis_id=? ORDER BY seq DESC LIMIT 1',(key,)).fetchone()
        if not r:return None
        obj=json.loads(r['body'])
        if digest(obj)!=r['sha']:raise ConceptError('evidência adulterada')
        return obj
    @staticmethod
    def _read_history(db,key):
        rows=list(db.execute('SELECT body,sha FROM evidence WHERE hypothesis_id=? ORDER BY seq',(key,)))
        out=[]
        for r in rows:
            obj=json.loads(r['body'])
            if digest(obj)!=r['sha']:raise ConceptError('evidência adulterada')
            out.append(obj)
        return out
    def history(self,key):
        with closing(self._db()) as db:return self._read_history(db,key)
    @staticmethod
    def _history_status(h):
        states={r['proof']['status'] for r in h}
        if 'refuted' in states and 'supported_on_cases' in states:return 'conflicting_evidence'
        return h[-1]['proof']['status'] if h else 'pending'
    def status(self,key):return self._history_status(self.history(key))
    def export(self,key):
        # One consistent read snapshot for concepts, hypothesis and all proofs.
        # No promise that a later refutation cannot arrive; export is a candidate.
        with closing(self._db()) as db,db:
            db.execute("BEGIN")
            h=self._read_hypothesis(db,key);history=self._read_history(db,key)
            if self._history_status(history)!='supported_on_cases':raise ConceptError('prova ausente ou refutação preservada; revisar em nova versão')
            proof=history[-1]
            a,b=self._read_concept(db,h['left']),self._read_concept(db,h['right'])
            if digest(a)!=h["left_sha"] or digest(b)!=h["right_sha"]:raise ConceptError("Conceitos divergem da hipótese")
            if evaluate(a,b,h['claim'],proof['cases'])!=proof['proof']:raise ConceptError('prova não reproduzível')
            obj={'schema':'arque.mapping.v1','hypothesis_id':key,'hypothesis':h,'concepts':[a,b],'evidence':proof,'scope':'candidate-for-review','promotion':False}
            return {**obj,'sha256':digest(obj)}
