from pathlib import Path
import json,math
from PyQt6.QtCore import Qt,QPointF
from PyQt6.QtGui import QIcon,QPen,QBrush,QColor,QPolygonF
from PyQt6.QtWidgets import (QApplication,QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QStackedWidget,QComboBox,QPlainTextEdit,QTableWidget,QTableWidgetItem,QFileDialog,QMessageBox,QInputDialog,QLineEdit,QGraphicsView,QGraphicsScene,QHeaderView)
from .core import Store,ConceptError
from .fixtures import demo,conversion_cases,analogy_cases
from .bridge import diagnostic
from .translator_ui import TranslatorPanel
from .translator import parse_json
ROOT=Path(__file__).resolve().parents[1]
STATUS={'candidate_analogy':'Analogia candidata','candidate_conversion':'Conv. candidata','supported_on_cases':'Prova nos casos','conflicting_evidence':'Evidência conflitante','pending':'Pendente','refuted':'Refutado','reject':'Incompatível','unknown':'Indeterminado'}
def localized(value):return STATUS.get(value,value)
STYLE="""
QWidget { background:#0b1924; color:#e1f2f6; font-family:Segoe UI; font-size:13px; }
QFrame#panel { background:#122b37; border:1px solid #345463; border-radius:12px; }
QLabel {background:transparent;}
QLabel#heading {font-size:26px;font-weight:700;}
QLabel#accent {color:#9fdf75;font-size:15px;font-weight:700;}
QPushButton {background:#162f3d;color:#e1f2f6;border:1px solid #345463;border-radius:8px;padding:9px;font-weight:600;}
QPushButton:hover {border-color:#9fdf75;}
QPushButton#primary {background:#9fdf75;color:#0b1924;}
QPushButton:disabled {color:#789095;background:#152632;}
QComboBox,QLineEdit,QPlainTextEdit,QTableWidget,QGraphicsView {background:#111f2b;border:1px solid #345463;border-radius:6px;color:#e1f2f6;padding:4px;}
QHeaderView::section {background:#122b37;color:#e1f2f6;font-weight:bold;padding:6px;border:1px solid #345463;}
QTableWidget::item {padding:5px;}
QTableWidget::item:selected {background:#306d57;color:#ffffff;}
"""
def label(text,n=None):
    a=QLabel(text);a.setWordWrap(True)
    if n:a.setObjectName(n)
    return a
class App(QWidget):
    def __init__(self,store,demo_mode=False):
        super().__init__();self.store=store;self.demo_mode=demo_mode;self.index=0;self.selected=None
        self.setWindowTitle('ARQUÉ · Laboratório de conceitos');self.setWindowIcon(QIcon(str(ROOT/'assets/arque.png')));self.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.Window)
        self.resize(1240,710);self.setMinimumSize(1100,650);self.setStyleSheet(STYLE)
        layout=QVBoxLayout(self);layout.setContentsMargins(20,16,20,12);layout.setSpacing(12)
        header=QHBoxLayout();brand=label('ARQUÉ','accent');brand.setStyleSheet('font-size:23px; font-weight:700; color:#9fdf75');header.addWidget(brand);header.addStretch();self.header=label('P21-T01  |  LOCAL');header.addWidget(self.header)
        header.addWidget(self.btn('—',self.showMinimized));header.addWidget(self.btn('×',self.close));layout.addLayout(header)
        self.heading=label('Domínios e conceitos','heading');layout.addWidget(self.heading)
        nav=QHBoxLayout()
        for i,title in enumerate(('Domínios e conceitos','Hipóteses e evidências','Conceitos reutilizáveis')):nav.addWidget(self.btn(title,lambda x=i:self.show_view(x)))
        nav.addWidget(self.btn('Tradutor P40',lambda:self.show_view(3)));nav.addStretch();nav.addWidget(label('MODELO SINTÉTICO' if demo_mode else 'REGISTRO LOCAL'));layout.addLayout(nav)
        self.stack=QStackedWidget();layout.addWidget(self.stack,1)
        for _ in range(3):self.stack.addWidget(QWidget())
        self.translator=TranslatorPanel(store);self.stack.addWidget(self.translator)
        footer=QHBoxLayout();self.back=self.btn('← Voltar',lambda:self.show_view(max(0,self.index-1)));footer.addWidget(self.back);footer.addStretch()
        self.forward=self.btn('Avançar →',lambda:self.show_view(2 if self.index==3 else (self.index+1)%3),True);footer.addWidget(self.forward);layout.addLayout(footer)
        self.show_view(0)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and event.position().y()<60:self._drag=event.globalPosition().toPoint()-self.frameGeometry().topLeft()
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if event.buttons()&Qt.MouseButton.LeftButton and hasattr(self,'_drag'):self.move(event.globalPosition().toPoint()-self._drag)
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if hasattr(self,'_drag'):del self._drag
        super().mouseReleaseEvent(event)
    def btn(self,text,fn,primary=False):
        b=QPushButton(text)
        if primary:b.setObjectName('primary')
        b.clicked.connect(lambda checked=False:self.safe(fn))
        # Navigation lambdas can all take zero arguments by default, handled separately below.
        return b
    def safe(self,fn):
        try:fn()
        except Exception as e:
            self.status.setText(str(e)[:450]) if hasattr(self,'status') else None
            QMessageBox.warning(self,'Revisão necessária',str(e))
    def panel(self,title,width=None):
        frame=QFrame();frame.setObjectName('panel')
        if width:frame.setFixedWidth(width)
        l=QVBoxLayout(frame);l.setContentsMargins(14,12,14,12);l.setSpacing(11);l.addWidget(label(title,'accent'));return frame,l
    def show_view(self,index):
        if index==3:
            self.index=3;self.heading.setText('Tradutor Universal de Domínios');self.header.setText('P40  |  ARQUÉ');self.back.setEnabled(True);self.forward.setText('Voltar → conceitos');self.stack.setCurrentIndex(3);self.translator.refresh_maps();return
        self.index=index;self.heading.setText(('Domínios e conceitos','Hipóteses & evidências','Conceitos reutilizáveis')[index]);self.header.setText(f'P21-T0{index+1}  |  LOCAL');self.back.setEnabled(index>0);self.forward.setText('Voltar → início' if index==2 else 'Avançar →')
        old=self.stack.widget(index);self.stack.removeWidget(old);old.deleteLater()
        page=QWidget();self.stack.insertWidget(index,page);self.stack.setCurrentIndex(index)
        h=QHBoxLayout(page);h.setContentsMargins(0,0,0,0);h.setSpacing(12)
        left,l=self.panel('CONTROLES',230);mid,m=self.panel('ÁREA DE TRABALHO');right,r=self.panel('ESTADO / PROVA',215);h.addWidget(left);h.addWidget(mid,1);h.addWidget(right)
        self.status=label('Pronto. Nenhuma equivalência universal presumida.');r.addWidget(self.status);r.addWidget(label('Fontes declaradas\nCondições explícitas\nHipóteses versionadas'));r.addStretch()
        r.addWidget(label('Provas limitadas aos exemplos.\nSem promoção automática.'))
        if index==0:
            for text,fn,primary in [('Adicionar domínio',self.add_concept,True),('Comparar estrutura',self.propose,False),('Marcar invariantes',self.invariants,False),('Perfil MÉTRON',self.metron,False)]:
                l.addWidget(self.btn(text,fn,primary))
            l.addStretch();self.left=QComboBox();self.right=QComboBox()
            for row in self.store.all():
                c=row['body'];name=f"{c['id']} v{row['version']} · {c['domain']}"
                self.left.addItem(name,(row['id'],row['version']));self.right.addItem(name,(row['id'],row['version']))
            if self.right.count()>1:self.right.setCurrentIndex(1)
            m.addWidget(label('Domínio fonte'));m.addWidget(self.left);m.addWidget(label('Domínio destino'));m.addWidget(self.right)
            self.illustration=QGraphicsView();self.illustration.setScene(QGraphicsScene());m.addWidget(self.illustration,1)
            self.details=QPlainTextEdit();self.details.setReadOnly(True);self.details.setMaximumHeight(95);m.addWidget(self.details)
            self.left.currentIndexChanged.connect(self.draw);self.right.currentIndexChanged.connect(self.draw);self.draw()
        elif index==1:
            for text,fn,primary in [('Analogia / hipótese',self.show_claim,True),('Limites e condições',self.show_claim,False),('Validar exemplos',self.validate,False),('Refutar',self.refute,False)]:
                l.addWidget(self.btn(text,fn,primary))
            l.addStretch()
            self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(['Conceito fonte → destino','Relação','Estado','Prova']);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents);self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            m.addWidget(self.table,1);self.detail=QPlainTextEdit();self.detail.setReadOnly(True);self.detail.setMaximumHeight(145);m.addWidget(self.detail);self.populate_hypotheses();self.table.itemSelectionChanged.connect(self.display_claim)
        else:
            l.addWidget(self.btn('Buscar conceito',self.refresh_reusable,True));l.addWidget(self.btn('Ver fonte',self.show_source));l.addWidget(self.btn('Exportar para Tradutor',self.export));l.addStretch()
            self.search=QLineEdit();self.search.setPlaceholderText('Filtrar conceitos validados');m.addWidget(self.search)
            self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(['Conceito fonte → destino','Relação','Prova','Escopo']);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents);self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            m.addWidget(self.table,1);self.detail=QPlainTextEdit();self.detail.setReadOnly(True);self.detail.setMaximumHeight(145);m.addWidget(self.detail);self.refresh_reusable();self.search.textChanged.connect(self.refresh_reusable)
    def draw(self,*_):
        sc=self.illustration.scene();sc.clear();sc.setSceneRect(0,0,640,190)
        if self.left.currentData() is None or self.right.currentData() is None:return
        a,b=self.store.get(self.left.currentData()),self.store.get(self.right.currentData())
        for x,c in [(15,a),(335,b)]:
            title=sc.addText(c['domain']);title.setDefaultTextColor(QColor('#9fdf75'));title.setPos(x,4)
            if c['kind']=='graph':
                ns=c['representation']['nodes'];es=c['representation']['edges']
                if len(ns)>8:
                    t=sc.addText(f'{len(ns)} nós; use invariantes');t.setDefaultTextColor(QColor('#e1f2f6'));t.setPos(x,45);continue
                indegree={n['id']:0 for n in ns}
                for e in es:indegree[e['target']]+=1
                roots=[n for n in ns if indegree[n['id']]==0]
                # Branching layouts separate the root and children; other graphs use a bounded circle.
                if len(roots)==1 and len(es)==len(ns)-1 and all(e['source']==roots[0]['id'] for e in es):
                    children=[n for n in ns if n!=roots[0]]
                    p={roots[0]['id']:(x+40,105)}
                    p.update({n['id']:(x+180,48+i*min(55,120/max(1,len(children)-1))) for i,n in enumerate(children)})
                else:p={n['id']:(x+135+88*math.cos(i*2*math.pi/len(ns)),105+52*math.sin(i*2*math.pi/len(ns))) for i,n in enumerate(ns)}
                for e in es:
                    (ax,ay),(bx,by)=p[e['source']],p[e['target']]
                    length=math.hypot(bx-ax,by-ay)
                    if length==0:continue
                    ux,uy=(bx-ax)/length,(by-ay)/length
                    tip=(bx-10*ux,by-10*uy)
                    sc.addLine(ax+9*ux,ay+9*uy,*tip,QPen(QColor('#9fdf75'),2))
                    arrow=QPolygonF([QPointF(*tip),QPointF(tip[0]-8*ux+4*uy,tip[1]-8*uy-4*ux),QPointF(tip[0]-8*ux-4*uy,tip[1]-8*uy+4*ux)])
                    sc.addPolygon(arrow,QPen(QColor('#9fdf75')),QBrush(QColor('#9fdf75')))
                for n in ns:
                    px,py=p[n['id']];sc.addEllipse(px-8,py-8,16,16,QPen(QColor('#9fdf75'),2),QBrush(QColor('#122b37')))
                    t=sc.addText(n['role']);t.setDefaultTextColor(QColor('#e1f2f6'));t.setPos(px-18,py-31) if n in roots else t.setPos(px+11,py-13)
            else:
                r=c['representation'];t=sc.addText(f"{c['meaning']}\nUnidade: {r['unit']}\nIntervalo: {r['minimum']} .. {r['maximum']}");t.setDefaultTextColor(QColor('#e1f2f6'));t.setPos(x,50)
        sc.addLine(310,40,310,175,QPen(QColor('#345463'),1))
        self.details.setPlainText('Selecione conceitos e compare os invariantes; sem equivalência deduzida da semelhança visual.')
    def add_concept(self):
        path,_=QFileDialog.getOpenFileName(self,'Conceito JSON','','JSON (*.json)')
        if path:
            p=Path(path)
            if p.stat().st_size>65536:raise ConceptError('Arquivo excede 64 KiB')
            key=self.store.add(parse_json(p.read_text(encoding='utf-8-sig')));self.show_view(0);self.status.setText(f'Conceito {key[0]} v{key[1]} registrado')
    def propose(self):
        if not self.left.currentData() or not self.right.currentData():raise ConceptError('Selecione dois conceitos')
        key=self.store.propose(self.left.currentData(),self.right.currentData());claim=self.store.hypothesis(key)['claim']
        if claim['status']=='unknown' and 'ambíguos' in claim['reason']:
            raw,ok=QInputDialog.getMultiLineText(self,'Mapeamento explícito','JSON: nó fonte → nó destino')
            if ok:key=self.store.propose(self.left.currentData(),self.right.currentData(),parse_json(raw));claim=self.store.hypothesis(key)['claim']
        self.selected=key;self.details.setPlainText(json.dumps(claim,ensure_ascii=False,indent=2));self.status.setText(claim['status']+': '+claim['reason'])
    def invariants(self):
        self.propose();self.details.setPlainText(json.dumps(self.store.hypothesis(self.selected),ensure_ascii=False,indent=2))
    def metron(self):
        if self.left.currentData() is None:raise ConceptError('Selecione um conceito')
        c=self.store.get(self.left.currentData())
        if c['kind']!='graph':raise ConceptError('Perfil diagnóstico somente para grafo')
        out=diagnostic(c['representation']);self.details.setPlainText(json.dumps(out,ensure_ascii=False,indent=2));self.status.setText('MÉTRON real · diagnóstico, não equivalência')
    def populate_hypotheses(self):
        rows=self.store.list_hypotheses();self.rows=[]
        for key,h,proof in rows:
            status=self.store.status(key)
            self.rows.append(key);self.append_row([h['left'][0]+' → '+h['right'][0],localized(h['claim']['status']),localized(status),(proof or {}).get('proof',{}).get('proof_sha256','')[:12]])
        if self.rows:self.table.selectRow(self.rows.index(self.selected) if self.selected in self.rows else 0)
    def append_row(self,values):
        i=self.table.rowCount();self.table.insertRow(i)
        for j,x in enumerate(values):self.table.setItem(i,j,QTableWidgetItem(str(x)))
    def selected_key(self):
        row=self.table.currentRow()
        if not 0<=row<len(self.rows):raise ConceptError('Selecione uma hipótese')
        return self.rows[row]
    def display_claim(self):
        if self.table.currentRow()>=0:
            self.selected=self.selected_key();self.detail.setPlainText(json.dumps({'claim':self.store.hypothesis(self.selected),'evidence':self.store.latest(self.selected)},ensure_ascii=False,indent=2))
    def show_claim(self):self.display_claim()
    def validate(self):
        key=self.selected_key();claim=self.store.hypothesis(key)['claim']
        if self.demo_mode and self.store.hypothesis(key)['left'][0] in ('temperatura-C','árvore-abstrata'):
            cases=conversion_cases() if claim['status']=='candidate_conversion' else analogy_cases()
        else:
            raw,ok=QInputDialog.getMultiLineText(self,'Exemplos independentes','JSON: lista de casos e valores esperados')
            if not ok:return
            cases=parse_json(raw)
        receipt=self.store.validate(key,cases);self.selected=key;self.show_view(1);self.display_claim();self.status.setText(localized(receipt['status'])+' · '+str(len(receipt['cases']))+' exemplos')
    def refute(self):
        key=self.selected_key();reason,ok=QInputDialog.getText(self,'Refutação manual','Motivo / contraexemplo')
        if ok:self.store.refute(key,reason);self.show_view(1);self.display_claim()
    def refresh_reusable(self,*_):
        self.table.setRowCount(0);self.rows=[];q=self.search.text().casefold()
        for key,h,ev in self.store.list_hypotheses():
            name=h['left'][0]+' → '+h['right'][0]
            if ev and self.store.status(key)=='supported_on_cases' and q in name.casefold():
                try:self.store.export(key)
                except ConceptError:continue
                self.rows.append(key);self.append_row([name,localized(h['claim']['status']),'Prova nos casos','candidato revisável'])
        if self.rows:self.table.selectRow(0)
    def show_source(self):
        key=self.selected_key();h=self.store.hypothesis(key);self.detail.setPlainText(json.dumps([self.store.get(h['left']),self.store.get(h['right'])],ensure_ascii=False,indent=2))
    def export(self):
        key=self.selected_key();path,_=QFileDialog.getSaveFileName(self,'Exportar candidato ARQUÉ','arque-mapping.json','JSON (*.json)')
        if path:
            obj=self.store.export(key)
            with Path(path).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
            self.status.setText('Exportado para revisão · '+obj['sha256'][:16])
def launch(path,demo_mode=False):
    app=QApplication([]);store=Store(path)
    if demo_mode:demo(store)
    w=App(store,demo_mode);w.show();app.exec()
