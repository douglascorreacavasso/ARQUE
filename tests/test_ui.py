import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QFileDialog
from arque.core import Store
from arque.ui import App
from arque.fixtures import demo
from arque.bridge import ROOT as FOTRIZ_ROOT
class Desktop(unittest.TestCase):
    def test_native_three_views(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);store=Store(root/'fixture.db');c,a=demo(store);win=App(store,True)
            win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);win.show();app.processEvents()
            try:
                win.left.setCurrentIndex(next(i for i in range(win.left.count()) if tuple(win.left.itemData(i))==('árvore-abstrata',1)));win.right.setCurrentIndex(next(i for i in range(win.right.count()) if tuple(win.right.itemData(i))==('estrutura-ramificada',1)));win.propose();self.assertEqual(win.selected,a)
                if (FOTRIZ_ROOT/'bindings.json').exists():
                    win.metron();self.assertIn('diagnóstico',win.status.text())
                win.show_view(1);win.table.selectRow(win.rows.index(a));win.validate();self.assertEqual(store.status(a),'supported_on_cases')
                win.table.selectRow(win.rows.index(c));win.validate();self.assertEqual(store.status(c),'supported_on_cases')
                win.show_view(2);self.assertEqual(win.table.rowCount(),2);win.table.selectRow(0);win.show_source();self.assertIn('source',win.detail.toPlainText())
                out=root/'export.json'
                with patch.object(QFileDialog,'getSaveFileName',return_value=(str(out),'JSON')):win.export()
                self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['scope'],'candidate-for-review')
                self.assertFalse(json.loads(out.read_text(encoding='utf-8'))['promotion'])
                self.assertTrue(win.testAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen))
            finally:win.close();app.processEvents()
if __name__=='__main__':unittest.main()
