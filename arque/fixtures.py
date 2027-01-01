from .core import digest,DIMENSIONS
def source(label):return {'ref':'fixture:'+label,'sha256':digest(['synthetic',label])}
def graph(prefix='a',size=3,changed=False):
    roles=['raiz']+[f'ramo-{i}' for i in range(1,size)]
    nodes=[{'id':prefix+str(i),'role':r} for i,r in enumerate(roles)]
    edges=[{'source':prefix+'0','target':prefix+str(i),'type':'liga'} for i in range(1,size)]
    if changed:edges[0]['type']='diferente'
    return {'nodes':nodes,'edges':edges}
def quantity(cid,meaning,unit,lo,hi,domain='fixture-medidas',dim=None):
    return {'id':cid,'domain':domain,'definition':'Conceito sintético: '+meaning,'kind':'quantity','meaning':meaning,'conditions':['intervalo declarado; exemplo sintético'],'source':source(cid),'representation':{'unit':unit,'dimension':list(dim if dim is not None else DIMENSIONS[meaning]),'minimum':str(lo),'maximum':str(hi)}}
def branch(cid,domain,prefix='a',size=3):
    return {'id':cid,'domain':domain,'definition':'Ramificação abstrata sintética','kind':'graph','meaning':'branch-structure','conditions':['grafo simples dirigido, papéis e relações preservados'],'source':source(cid),'representation':graph(prefix,size)}
def demo(store):
    c=store.add(quantity('temperatura-C','temperature-absolute','degC','-273.15','100'))
    k=store.add(quantity('temperatura-K','temperature-absolute','K','0','373.15'))
    a=store.add(branch('árvore-abstrata','biblioteca fictícia','a',4))
    b=store.add(branch('estrutura-ramificada','catálogo fictício','b',4))
    conv=store.propose(c,k);analog=store.propose(a,b)
    return conv,analog
def conversion_cases():
    return [{'value':'0','expected':'273.15'},{'value':'100','expected':'373.15'},{'value':'-274','expected':'reject'}]
def analogy_cases():
    return [{'left':graph('p',3),'right':graph('q',3),'expected':'candidate_analogy'},
            {'left':graph('x',5),'right':graph('y',5),'expected':'candidate_analogy'},
            {'left':graph('c',3),'right':graph('d',3,True),'expected':'reject'}]
