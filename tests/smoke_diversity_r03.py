import os,tempfile
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QInputDialog
from arque.core import Store,ConceptError,digest,canon
from arque.fixtures import demo,graph,analogy_cases
from arque.ui import App
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    store=Store(Path(d)/"fixture.db");_,key=demo(store);w=App(store,False)
    w.show_view(1);w.table.selectRow(w.rows.index(key))
    bad=analogy_cases();bad[1]={"left":graph("x",3),"right":graph("y",3),"expected":"candidate_analogy"}
    with patch.object(QInputDialog,"getMultiLineText",return_value=(canon(bad),True)):
        try:w.validate();raise AssertionError("accepted")
        except ConceptError:pass
    assert store.history(key)==[]
    with patch.object(QInputDialog,"getMultiLineText",return_value=(canon(analogy_cases()),True)):w.validate()
    assert store.status(key)=="supported_on_cases"
    w.show_view(2);assert key in w.rows
    # A historical pre-R03 proof with renamed duplicate must not appear reusable.
    p=store.latest(key)["proof"];p["cases"][1]["case_sha256"]=digest(bad[1]);p["proof_sha256"]=digest({k:v for k,v in p.items() if k!="proof_sha256"})
    record={"proof":p,"cases":bad}
    with closing(store._db()) as db,db:db.execute("INSERT INTO evidence(hypothesis_id,body,sha) VALUES(?,?,?)",(key,canon(record),digest(record)))
    w.refresh_reusable();assert key not in w.rows and len(store.history(key))==2
    w.close()
print("GUI 5/5: rejeita repetição renomeada, preserva histórico, aceita diversidade, retém candidato antigo incompatível")
