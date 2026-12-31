import unittest,json,tempfile
from pathlib import Path
from arque.core import Store,ConceptError,canon
from arque.fixtures import demo,conversion_cases
from arque.translator import translate,read_artifact,export_artifact,parse_json,MAX_RECORD
class ArtifactSize(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.store=Store(self.p/"fixture.db");c,_=demo(self.store);self.store.validate(c,conversion_cases());self.cm=self.store.export(c)
        a=self.cm["concepts"][0];self.src={k:a[k] for k in ("domain","meaning","conditions")};self.src.update(concept_id=a["id"],value="10",unit=a["representation"]["unit"])
    def tearDown(self):self.t.cleanup()
    def test_real_file_limit_roundtrip(self):
        source=dict(self.src,extra="");base=translate(self.cm,source,True)
        n=(MAX_RECORD-len(canon(base).encode())-12)//2
        source["extra"]="x"*n;art=translate(self.cm,source,True)
        self.assertLessEqual(len(canon(art).encode()),MAX_RECORD)
        self.assertGreater(len(json.dumps(art,ensure_ascii=False,indent=2).encode()),MAX_RECORD)
        path=self.p/"large.json";export_artifact(art,path)
        self.assertLessEqual(path.stat().st_size,MAX_RECORD);self.assertEqual(read_artifact(path),art)
    def test_duplicate_and_nonfinite(self):
        for txt in ('{"a":1,"a":2}','{"value":NaN}','{"value":Infinity}'):
            with self.assertRaises(ConceptError):parse_json(txt)
    def test_duplicate_artifact_rejected(self):
        art=translate(self.cm,self.src);path=self.p/"bad.json";raw=canon(art)
        path.write_text(raw[:-1]+',"promotion":false}',encoding="utf8")
        with self.assertRaises(ConceptError):read_artifact(path)
