from pathlib import Path
from tempfile import TemporaryDirectory
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from arque.core import Store
from arque.ui import App
from arque.fixtures import demo
app=QApplication([])
with TemporaryDirectory() as d:
 store=Store(Path(d)/'fixture.db');c,a=demo(store);w=App(store,True);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();app.processEvents()
 out=Path('provas')
 w.left.setCurrentIndex(next(i for i in range(w.left.count()) if tuple(w.left.itemData(i))==('árvore-abstrata',1)));w.right.setCurrentIndex(next(i for i in range(w.right.count()) if tuple(w.right.itemData(i))==('estrutura-ramificada',1)));w.propose();w.metron();app.processEvents()
 assert w.grab().save(str(out/'P21-T01-SMOKE.png'))
 w.show_view(1);w.table.selectRow(w.rows.index(a));w.validate();w.table.selectRow(w.rows.index(c));w.validate();app.processEvents()
 assert w.grab().save(str(out/'P21-T02-SMOKE.png'))
 w.show_view(2);w.table.selectRow(0);w.show_source();app.processEvents()
 assert w.grab().save(str(out/'P21-T03-SMOKE.png'))
 w.close();app.processEvents()
print('3 capturas próprias Qt WA_DontShowOnScreen; provas sintéticas reais.')
