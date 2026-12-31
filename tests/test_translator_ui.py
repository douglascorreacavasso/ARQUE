import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QFileDialog
from arque.core import Store,ConceptError
from arque.fixtures import demo,conversion_cases,analogy_cases
from arque.ui import App
class TranslatorDesktop(unittest.TestCase):
    def test_p40_native_panel(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);store=Store(p/'demo.db');c,a=demo(store);store.validate(c,conversion_cases());store.validate(a,analogy_cases())
            w=App(store,True);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();app.processEvents()
            try:
                w.show_view(3);t=w.translator;self.assertEqual(t.tabs.count(),3);self.assertEqual(w.stack.count(),4)
                t.maps.setCurrentIndex(next(i for i in range(t.maps.count()) if t.maps.itemData(i)==c));t.choose_live()
                src=json.loads(t.input.toPlainText());src['value']='10';t.input.setPlainText(json.dumps(src));t.run_translation()
                self.assertEqual(t.artifact['target']['value'],'5663/20')
                out=p/'artifact.json'
                with patch.object(QFileDialog,'getSaveFileName',return_value=(str(out),'JSON')):t.save()
                self.assertTrue(out.exists());store.refute(c,'novo contraexemplo')
                with self.assertRaises(ConceptError):t.save()
                t.visual();self.assertEqual(t.artifact['target']['position_px'],'48');self.assertEqual(t.history_table.rowCount(),2)
                with patch.object(QFileDialog,'getOpenFileName',return_value=(str(out),'JSON')):t.reopen()
                self.assertIn('reproduzido',t.status.text());self.assertEqual(t.history_table.rowCount(),3)
                w.show_view(2);self.assertEqual(w.index,2)
            finally:w.close();app.processEvents()
