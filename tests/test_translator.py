import unittest,copy,tempfile,json
from pathlib import Path
from arque.core import Store,ConceptError,digest
from arque.fixtures import demo,conversion_cases,analogy_cases,quantity,branch
from arque.translator import verify_mapping,translate,visual_mapping,validate_artifact,export_artifact,read_artifact
class TranslatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'fixture.db')
        self.c,self.a=demo(self.store);self.store.validate(self.c,conversion_cases());self.store.validate(self.a,analogy_cases());self.cm=self.store.export(self.c);self.am=self.store.export(self.a)
    def tearDown(self):self.tmp.cleanup()
    def src(self,mapping,val='0'):
        a=mapping['concepts'][0];s={k:a[k] for k in ('domain','meaning','conditions')};s['concept_id']=a['id']
        if a['kind']=='quantity':s.update(value=val,unit=a['representation']['unit'])
        else:s.update(graph=a['representation'])
        return copy.deepcopy(s)
    def resign(self,m):m['sha256']=digest({k:v for k,v in m.items() if k!='sha256'});return m
    def test_replay(self):self.assertEqual(verify_mapping(self.cm)[2]['status'],'candidate_conversion')
    def test_exact_affine(self):
        r=translate(self.cm,self.src(self.cm));self.assertEqual(r['target']['value'],'5463/20');self.assertEqual(r['invariants']['roundtrip_exact'],'0');self.assertTrue(validate_artifact(r))
    def test_signed_temp(self):self.assertEqual(translate(self.cm,self.src(self.cm,'-273.15'))['target']['value'],'0')
    def test_outside(self):
        with self.assertRaises(ConceptError):translate(self.cm,self.src(self.cm,'-274'))
    def test_wrong_unit(self):
        s=self.src(self.cm);s['unit']='K'
        with self.assertRaises(ConceptError):translate(self.cm,s)
    def test_wrong_meaning(self):
        s=self.src(self.cm);s['meaning']='temperature-delta'
        with self.assertRaises(ConceptError):translate(self.cm,s)
    def test_wrong_domain(self):
        s=self.src(self.cm);s['domain']='outro'
        with self.assertRaises(ConceptError):translate(self.cm,s)
    def test_wrong_condition(self):
        s=self.src(self.cm);s['conditions']=['outra condição']
        with self.assertRaises(ConceptError):translate(self.cm,s)
    def test_unmapped_default(self):
        s=self.src(self.cm);s['extra']='sem ontologia'
        with self.assertRaisesRegex(ConceptError,'Campos sem destino'):translate(self.cm,s)
    def test_unmapped_explicit(self):
        s=self.src(self.cm);s['extra']='sem ontologia';r=translate(self.cm,s,True)
        self.assertEqual(r['losses'][0]['field'],'extra');self.assertEqual(r['source']['extra'],'sem ontologia');self.assertNotIn('extra',r['target']);self.assertIn('not reversible',r['roundtrip_status'])
    def test_immutable(self):
        s=self.src(self.cm);before=digest([s,self.cm]);translate(self.cm,s);self.assertEqual(digest([s,self.cm]),before)
    def test_graph_explicit(self):
        with self.assertRaisesRegex(ConceptError,'estrutural'):translate(self.am,self.src(self.am))
        r=translate(self.am,self.src(self.am),structural_only=True);self.assertEqual(r['target']['graph'],self.am['concepts'][1]['representation']);self.assertEqual(r['invariants']['roundtrip_graph_sha256'],digest(self.am['concepts'][0]['representation']))
    def test_graph_outside_pinned(self):
        s=self.src(self.am);s['graph']['nodes'][0]['role']='outra'
        with self.assertRaises(ConceptError):translate(self.am,s,structural_only=True)
    def test_forged_sha(self):
        m=copy.deepcopy(self.cm);m['concepts'][0]['meaning']='outra'
        with self.assertRaises(ConceptError):verify_mapping(m)
    def test_forged_proof_even_rehashed(self):
        m=copy.deepcopy(self.cm);m['evidence']['proof']['positive']=999;self.resign(m)
        with self.assertRaisesRegex(ConceptError,'Prova'):verify_mapping(m)
    def test_forged_hypothesis_id(self):
        m=copy.deepcopy(self.cm);m['hypothesis_id']='wrong';self.resign(m)
        with self.assertRaises(ConceptError):verify_mapping(m)
    def test_forged_claim(self):
        m=copy.deepcopy(self.cm);m['hypothesis']['claim']['offset']='0';m['hypothesis_id']=digest(m['hypothesis'])[:32];self.resign(m)
        with self.assertRaises(ConceptError):verify_mapping(m)
    def test_artifact_replay(self):
        r=translate(self.cm,self.src(self.cm,'10'));validate_artifact(r);p=Path(self.tmp.name)/'out.json';export_artifact(r,p);self.assertEqual(read_artifact(p),r)
        with self.assertRaises(FileExistsError):export_artifact(r,p)
    def test_artifact_tamper(self):
        r=translate(self.cm,self.src(self.cm));r['target']['value']='100';r['sha256']=digest({k:v for k,v in r.items() if k!='sha256'})
        with self.assertRaises(ConceptError):validate_artifact(r)
    def test_visual(self):
        r=visual_mapping(4,12);self.assertEqual(r['target']['position_px'],'48');self.assertEqual(r['invariants']['roundtrip_count'],'4');self.assertTrue(validate_artifact(r))
    def test_visual_invalid(self):
        for x,y in [('1/2',12),(4,0),(4,-1)]:
            with self.assertRaises(ConceptError):visual_mapping(x,y)
    def test_semantic_conditions_differ(self):
        a=quantity('a','length','m',0,10);b=quantity('b','length','cm',0,1000);b['conditions']=['outro contexto']
        k=self.store.propose(self.store.add(a),self.store.add(b));self.store.validate(k,[{'value':'1','expected':'100'},{'value':'2','expected':'200'},{'value':'11','expected':'reject'}]);m=self.store.export(k)
        with self.assertRaisesRegex(ConceptError,'Condições semânticas'):translate(m,self.src(m,'1'))
    def test_no_edits_store(self):
        before=self.store.path.read_bytes();translate(self.cm,self.src(self.cm));self.assertEqual(self.store.path.read_bytes(),before)
    def test_local_refutation(self):
        self.store.refute(self.c,'contraexemplo posterior')
        with self.assertRaises(ConceptError):self.store.export(self.c)
    def test_no_promotion(self):self.assertFalse(translate(self.cm,self.src(self.cm))['promotion'])
