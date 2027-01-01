import unittest,tempfile,copy
from pathlib import Path
from contextlib import closing
from arque.core import Store,digest,canon,evaluate,compare,ConceptError,graph_structure_signature,graph_pair_signature
from arque.fixtures import demo,graph,branch,analogy_cases
class DiversityR03(unittest.TestCase):
    def setUp(self):
        self.a=branch("left","A","a",4);self.b=branch("right","B","b",4);self.claim=compare(self.a,self.b)
    def test_signature_renamed_and_order(self):
        a=graph("a",4);b=graph("b",4);b["nodes"].reverse();b["edges"].reverse()
        self.assertEqual(graph_structure_signature(a),graph_structure_signature(b))
        self.assertEqual(graph_pair_signature(a,graph("x",3)),graph_pair_signature(graph("y",3),b))
    def test_direction_and_types(self):
        a=graph("a",4);b=copy.deepcopy(a);b["edges"][0]["source"],b["edges"][0]["target"]=b["edges"][0]["target"],b["edges"][0]["source"]
        self.assertNotEqual(graph_structure_signature(a),graph_structure_signature(b))
        self.assertNotEqual(graph_structure_signature(a),graph_structure_signature(graph("a",4,True)))
    def test_claim_relabel_rejected(self):
        cases=analogy_cases();cases[0]={"left":graph("new",4),"right":graph("other",4),"expected":"candidate_analogy"}
        with self.assertRaisesRegex(ConceptError,"proposta"):evaluate(self.a,self.b,self.claim,cases)
    def test_duplicate_renamed_rejected(self):
        cases=analogy_cases();cases[1]={"left":graph("x",3),"right":graph("y",3),"expected":"candidate_analogy"}
        with self.assertRaisesRegex(ConceptError,"repetida"):evaluate(self.a,self.b,self.claim,cases)
    def test_repeated_roles_identifiers_do_not_count(self):
        cases=analogy_cases()
        for i,prefix in enumerate(("p","x")):
            a=graph(prefix,3);b=graph(prefix+"b",3)
            for g in (a,b):
                g["nodes"][1]["role"]=g["nodes"][2]["role"]="ramo"
            cases[i]={"left":a,"right":b,"mapping":{prefix+str(j):prefix+"b"+str(j) for j in range(3)},"expected":"candidate_analogy"}
        with self.assertRaisesRegex(ConceptError,"repetida"):evaluate(self.a,self.b,self.claim,cases)
    def test_distinct_cases_pass_same_receipt(self):
        proof=evaluate(self.a,self.b,self.claim,analogy_cases())
        self.assertEqual(proof["status"],"supported_on_cases")
        self.assertEqual(proof["proof_sha256"],digest({k:v for k,v in proof.items() if k!="proof_sha256"}))
    def test_old_relabel_case_withheld(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/"fixture.db");_,key=demo(store)
            p=store.validate(key,analogy_cases())
            cases=analogy_cases();cases[1]={"left":graph("x",3),"right":graph("y",3),"expected":"candidate_analogy"}
            p["cases"][1]["case_sha256"]=digest(cases[1])
            p["proof_sha256"]=digest({k:v for k,v in p.items() if k!="proof_sha256"})
            old={"proof":p,"cases":cases}
            with closing(store._db()) as db,db:db.execute("INSERT INTO evidence(hypothesis_id,body,sha) VALUES(?,?,?)",(key,canon(old),digest(old)))
            self.assertEqual(store.status(key),"supported_on_cases")
            with self.assertRaises(ConceptError):store.export(key)
            self.assertEqual(len(store.history(key)),2)
if __name__=="__main__":unittest.main()
