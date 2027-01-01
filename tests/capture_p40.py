from pathlib import Path
from tempfile import TemporaryDirectory
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from arque.core import Store
from arque.ui import App
from arque.fixtures import demo,conversion_cases,analogy_cases
app=QApplication([])
with TemporaryDirectory() as d:
    store=Store(Path(d)/'fixture.db');c,a=demo(store);store.validate(c,conversion_cases());store.validate(a,analogy_cases())
    w=App(store,True);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();w.show_view(3);app.processEvents()
    t=w.translator;t.maps.setCurrentIndex(next(i for i in range(t.maps.count()) if t.maps.itemData(i)==c))
    t.choose_live();t.tabs.setCurrentIndex(0);app.processEvents();assert w.grab().save('provas/P40-T01-SMOKE.png')
    t.run_translation();t.tabs.setCurrentIndex(1);app.processEvents();assert w.grab().save('provas/P40-T02-SMOKE.png')
    t.tabs.setCurrentIndex(2);app.processEvents();assert w.grab().save('provas/P40-T03-SMOKE.png')
    w.close();app.processEvents()
print('3 capturas Qt próprias P40 WA_DontShowOnScreen')
