from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sqlite3,tempfile,unittest,random
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from arque.core import *
from arque.fixtures import *
from arque.bridge import diagnostic,ROOT as FOTRIZ_ROOT
class Core(unittest.TestCase):
    def setUp(self):
        self.a=quantity('c','temperature-absolute','degC','-273.15','100')
        self.b=quantity('k','temperature-absolute','K','0','373.15')
    def test_celsius(self):
        claim=compare(self.a,self.b);self.assertEqual(claim['status'],'candidate_conversion');self.assertEqual(conversion_value(self.a,self.b,'0'),Fraction('273.15'))
    def test_absolute_vs_delta(self):
        delta=quantity('d','temperature-delta','deltaK','-100','100')
        self.assertEqual(compare(self.b,delta)['status'],'reject')
    def test_energy_vs_torque(self):
        e=quantity('e','energy','J','0','100');t=quantity('t','torque','N*m','0','100')
        self.assertEqual(compare(e,t)['status'],'reject')
    def test_dimension_conflict(self):
        self.b['representation']['dimension'][0]=1
        self.assertEqual(compare(self.a,self.b)['status'],'reject')
    def test_wrong_unit(self):
        self.b['representation']['unit']='cm';self.assertEqual(compare(self.a,self.b)['status'],'reject')
    def test_unknown_unit(self):
        self.b['representation']['unit']='unknown';self.assertEqual(compare(self.a,self.b)['status'],'unknown')
    def test_missing_source(self):
        self.a['source']=None;self.assertEqual(compare(self.a,self.b)['status'],'unknown')
    def test_missing_conditions(self):
        self.a['conditions']=[];self.assertEqual(compare(self.a,self.b)['status'],'unknown')
    def test_bad_hash(self):
        self.a['source']['sha256']='bad'
        with self.assertRaises(ConceptError):concept(self.a)
    def test_below_zero(self):
        with self.assertRaises(ConceptError):conversion_value(self.a,self.b,'-274')
    def test_output_interval(self):
        self.b['representation']['maximum']='300'
        with self.assertRaises(ConceptError):conversion_value(self.a,self.b,'100')
    def test_disjoint_ranges(self):
        self.b['representation']['minimum']='400';self.b['representation']['maximum']='500'
        self.assertEqual(compare(self.a,self.b)['status'],'reject')
    def test_claim_tamper(self):
        c=compare(self.a,self.b);c['offset']='0'
        with self.assertRaises(ConceptError):evaluate(self.a,self.b,c,conversion_cases())
    def test_proof(self):
        proof=evaluate(self.a,self.b,compare(self.a,self.b),conversion_cases())
        self.assertEqual(proof['status'],'supported_on_cases');self.assertEqual(proof['negative'],1)
    def test_wrong_expected(self):
        cases=conversion_cases();cases[0]['expected']='999'
        self.assertEqual(evaluate(self.a,self.b,compare(self.a,self.b),cases)['status'],'refuted')
    def test_duplicate_proof(self):
        cases=conversion_cases();cases[1]['value']='0.0'
        with self.assertRaises(ConceptError):evaluate(self.a,self.b,compare(self.a,self.b),cases)
    def test_missing_negative(self):
        cases=conversion_cases();cases[2]={'value':'1','expected':'274.15'}
        with self.assertRaises(ConceptError):evaluate(self.a,self.b,compare(self.a,self.b),cases)
    def test_wrong_graph_direction(self):
        a=graph('a');b=graph('b');b['edges'][0]['source'],b['edges'][0]['target']=b['edges'][0]['target'],b['edges'][0]['source']
        self.assertEqual(graph_compare(a,b)['status'],'reject')
    def test_wrong_relation(self):
        self.assertEqual(graph_compare(graph('a'),graph('b',changed=True))['status'],'reject')
    def test_ambiguous_roles(self):
        a=graph('a');b=graph('b')
        a['nodes'][1]['role']=a['nodes'][2]['role']='same';b['nodes'][1]['role']=b['nodes'][2]['role']='same'
        self.assertEqual(graph_compare(a,b)['status'],'unknown')
        self.assertEqual(graph_compare(a,b,{'a0':'b0','a1':'b1','a2':'b2'})['status'],'candidate_analogy')
    def test_wrong_bijection(self):
        self.assertEqual(graph_compare(graph('a'),graph('b'),{'a0':'b0','a1':'b0','a2':'b2'})['status'],'reject')
    def test_bad_ids(self):
        a=graph();a['nodes'][1]['id']='a0'
        with self.assertRaises(ConceptError):normalize_graph(a)
    def test_dangling(self):
        a=graph();a['edges'][0]['target']='x'
        with self.assertRaises(ConceptError):normalize_graph(a)
    def test_self_loop(self):
        a=graph();a['edges'][0]['target']='a0'
        with self.assertRaises(ConceptError):normalize_graph(a)
    def test_graph_proof(self):
        a=branch('a','A','a',4);b=branch('b','B','b',4)
        p=evaluate(a,b,compare(a,b),analogy_cases())
        self.assertEqual(p['status'],'supported_on_cases')
        self.assertEqual(p['claim_status'],'candidate_analogy')
    def test_original_pair_not_holdout(self):
        a=branch('a','A','a',4);b=branch('b','B','b',4);cases=analogy_cases()
        cases[0]={'left':a['representation'],'right':b['representation'],'expected':'candidate_analogy'}
        with self.assertRaises(ConceptError):evaluate(a,b,compare(a,b),cases)
    def test_metron_real(self):
        if not (FOTRIZ_ROOT/'bindings.json').exists():self.skipTest('ponte FOTRIZ opcional ausente')
        receipt=diagnostic(graph('a',4))
        self.assertEqual(receipt['status'],'diagnostic_only');self.assertTrue(receipt['not_equivalence']);self.assertEqual(receipt['receipt']['output']['medidas']['nos'],4)
class Persistence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'test.db');self.conv,self.analogy=demo(self.store)
    def tearDown(self):self.tmp.cleanup()
    def test_export_needs_proof(self):
        with self.assertRaises(ConceptError):self.store.export(self.conv)
    def test_export_exact(self):
        self.store.validate(self.conv,conversion_cases())
        e=self.store.export(self.conv);self.assertFalse(e['promotion']);self.assertEqual(e['scope'],'candidate-for-review')
        self.assertEqual(e['sha256'],digest({k:v for k,v in e.items() if k!='sha256'}))
    def test_conflict_preserved(self):
        self.store.validate(self.conv,conversion_cases());self.store.refute(self.conv,'fixture contraposta')
        self.store.validate(self.conv,conversion_cases())
        self.assertEqual(self.store.status(self.conv),'conflicting_evidence');self.assertEqual(len(self.store.history(self.conv)),3)
        with self.assertRaises(ConceptError):self.store.export(self.conv)
    def test_version(self):
        h=self.store.hypothesis(self.conv);a=self.store.get(h['left']);a['definition']='nova versão'
        self.assertEqual(self.store.add(a)[1],2);self.assertNotEqual(self.store.get(h['left'])['definition'],a['definition'])
    def test_idempotent(self):
        h=self.store.hypothesis(self.conv)
        self.assertEqual(self.store.propose(h['left'],h['right']),self.conv)
    def test_no_update(self):
        with closing(sqlite3.connect(self.store.path)) as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM concepts')
    def test_concurrent_version(self):
        h=self.store.hypothesis(self.conv);a=self.store.get(h['left']);a['definition']='v2'
        with ThreadPoolExecutor(2) as pool:rows=list(pool.map(lambda _:self.store.add(a),range(2)))
        self.assertEqual(rows,[('temperatura-C',2),('temperatura-C',2)])
class Synthetic(unittest.TestCase):pass
# Exact arithmetic checks, permuted identifiers, and independently varied edge mutations.
def length_case(i):
    def test(self):
        v=Fraction(i*137+1,100)
        a=quantity('a','length','m','0','1000');b=quantity('b','length','cm','0','100000')
        self.assertEqual(conversion_value(a,b,str(v)),v*100)
        self.assertEqual(conversion_value(b,a,str(v*100)),v)
    return test
def duration_case(i):
    def test(self):
        v=Fraction(i*13+1,10)
        a=quantity('a','duration','min','0','1000');b=quantity('b','duration','s','0','60000')
        self.assertEqual(conversion_value(a,b,str(v)),v*60)
    return test
def graph_case(i):
    def test(self):
        size=3+i%16;a=graph('a',size);b=graph('b',size)
        rng=random.Random(i);rng.shuffle(b['nodes']);rng.shuffle(b['edges'])
        self.assertEqual(graph_compare(a,b)['status'],'candidate_analogy')
        b['edges'][i%(size-1)]['type']='contra'
        self.assertEqual(graph_compare(a,b)['status'],'reject')
    return test
for i in range(35):setattr(Synthetic,f'test_length_{i:02}',length_case(i))
for i in range(30):setattr(Synthetic,f'test_duration_{i:02}',duration_case(i))
for i in range(35):setattr(Synthetic,f'test_graph_{i:02}',graph_case(i))
if __name__=='__main__':unittest.main()
