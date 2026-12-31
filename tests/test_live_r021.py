import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QFileDialog
from arque.core import Store,ConceptError
from arque.fixtures import demo,conversion_cases
from arque.translator_ui import TranslatorPanel
class LiveGuard(unittest.TestCase):
    def test_external_then_local_refuted(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=Store(p/"a.db");c,_=demo(a);a.validate(c,conversion_cases());mapping=a.export(c)
            b=Store(p/"b.db");w=TranslatorPanel(b);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True)
            try:
                w.load_map(mapping,None);self.assertIsNone(w.live_key)
                k,_=demo(b);self.assertEqual(k,c);b.validate(k,conversion_cases());b.refute(k,"fixture refutation")
                with self.assertRaises(ConceptError):w.run_translation()
                self.assertIsNone(w.artifact)
            finally:w.close();app.processEvents()
    def test_refutation_during_save_dialog(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);store=Store(p/"a.db");c,_=demo(store);store.validate(c,conversion_cases());mapping=store.export(c)
            w=TranslatorPanel(store);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True)
            try:
                w.load_map(mapping,c);w.run_translation();path=p/"out.json"
                def dialog(*args,**kwargs):
                    store.refute(c,"refutacao durante dialogo");return str(path),"JSON"
                with patch.object(QFileDialog,"getSaveFileName",side_effect=dialog):
                    with self.assertRaises(ConceptError):w.save()
                self.assertFalse(path.exists())
            finally:w.close();app.processEvents()
