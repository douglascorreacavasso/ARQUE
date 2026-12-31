"""P40 mesa integrated into P21 App; source selection uses existing Store.export."""
import json
from pathlib import Path
from PyQt6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QTabWidget,QLabel,QPushButton,QComboBox,QPlainTextEdit,QCheckBox,QFileDialog,QLineEdit,QTableWidget,QTableWidgetItem,QHeaderView
from .core import ConceptError,HypothesisNotFound,rational
from .translator import verify_mapping,translate,visual_mapping,validate_artifact,export_artifact,read_artifact,parse_json
class TranslatorPanel(QWidget):
    def __init__(self,store):
        super().__init__();self.store=store;self.mapping=None;self.live_key=None;self.artifact=None;self.history=[]
        l=QVBoxLayout(self);l.addWidget(QLabel('P40 · Tradutor Universal de Domínios (extensão ARQUÉ)'))
        self.tabs=QTabWidget();self.tabs.setStyleSheet('QTabWidget::pane {border:1px solid #345463;} QTabBar::tab {background:#162f3d;color:#e1f2f6;border:1px solid #345463;padding:9px 14px;} QTabBar::tab:selected {background:#9fdf75;color:#0b1924;} QTabBar::tab:hover {border-color:#9fdf75;}');l.addWidget(self.tabs,1);self.status=QLabel('Mapas validados em ARQUÉ; tradução candidata, nenhuma equivalência presumida.');self.status.setWordWrap(True);l.addWidget(self.status)
        self.setup_origin();self.setup_validation();self.setup_history();self.refresh_maps()
    def btn(self,label,fn):
        b=QPushButton(label);b.clicked.connect(lambda _:self.safe(fn));return b
    def safe(self,fn):
        try:fn()
        except (ConceptError,ValueError,OSError,KeyError,TypeError) as e:self.status.setText(str(e)[:500])
    def readonly(self):
        w=QPlainTextEdit();w.setReadOnly(True);return w
    def setup_origin(self):
        page=QWidget();l=QVBoxLayout(page);self.tabs.addTab(page,'01  Origem e destino')
        row=QHBoxLayout();self.maps=QComboBox();row.addWidget(self.maps,1);row.addWidget(self.btn('Atualizar mapas',self.refresh_maps));row.addWidget(self.btn('Usar prova ARQUÉ',self.choose_live));row.addWidget(self.btn('Abrir mapa JSON',self.open_mapping));l.addLayout(row)
        self.mapping_view=self.readonly();l.addWidget(self.mapping_view,1)
        l.addWidget(QLabel('Representação visual explícita (contagem abstrata → posição de tela; não equivalência física):'))
        row=QHBoxLayout();self.event_count=QLineEdit('4');self.step_px=QLineEdit('12');row.addWidget(QLabel('Eventos'));row.addWidget(self.event_count);row.addWidget(QLabel('px/evento'));row.addWidget(self.step_px);row.addWidget(self.btn('Transformação visual',self.visual));l.addLayout(row)
        l.addWidget(self.btn('Avançar para validar',lambda:self.tabs.setCurrentIndex(1)))
    def setup_validation(self):
        page=QWidget();l=QVBoxLayout(page);self.tabs.addTab(page,'02  Prévia e validação')
        row=QHBoxLayout();left=QVBoxLayout();right=QVBoxLayout();left.addWidget(QLabel('Origem imutável (JSON)'));self.input=QPlainTextEdit();left.addWidget(self.input,1)
        self.unmapped=QCheckBox('Aceitar campos sem destino, preservados e marcados');left.addWidget(self.unmapped)
        self.structural=QCheckBox('Confirmar analogia estrutural somente, sem equivalência');left.addWidget(self.structural)
        left.addWidget(self.btn('Validar e transformar',self.run_translation));right.addWidget(QLabel('Derivado / inversa / perdas'));self.output=self.readonly();right.addWidget(self.output,1)
        row.addLayout(left,1);row.addLayout(right,1);l.addLayout(row,1);l.addWidget(self.btn('Artefato e histórico →',lambda:self.tabs.setCurrentIndex(2)))
    def setup_history(self):
        page=QWidget();l=QVBoxLayout(page);self.tabs.addTab(page,'03  Artefato e histórico')
        self.history_table=QTableWidget(0,4);self.history_table.setHorizontalHeaderLabels(['Modo','Origem SHA','Derivado SHA','Perdas']);self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);l.addWidget(self.history_table)
        self.manifest=self.readonly();l.addWidget(self.manifest,1);row=QHBoxLayout();row.addWidget(self.btn('Exportar artefato JSON',self.save));row.addWidget(self.btn('Reabrir/reproduzir artefato',self.reopen));l.addLayout(row)
    def refresh_maps(self):
        self.maps.clear()
        for k,h,ev in self.store.list_hypotheses():
            if self.store.status(k)=='supported_on_cases':self.maps.addItem(h['left'][0]+' → '+h['right'][0],k)
        self.status.setText(f'{self.maps.count()} mapas com prova nos casos')
    def choose_live(self):
        key=self.maps.currentData()
        if not key:raise ConceptError('Nenhum mapa apoiado nos casos')
        self.load_map(self.store.export(key),key)
    def open_mapping(self):
        path,_=QFileDialog.getOpenFileName(self,'Mapa ARQUÉ JSON','','JSON (*.json)')
        if path:
            p=Path(path)
            if p.is_symlink() or p.stat().st_size>65536:raise ConceptError('Arquivo local de até 64 KiB')
            self.load_map(parse_json(p.read_text(encoding='utf-8-sig')),None)
    def load_map(self,mapping,key):
        a,b,claim=verify_mapping(mapping)
        # A local hypothesis, if present, overrides a stale exported receipt.
        if key is None:
            try:self.store.hypothesis(mapping['hypothesis_id'])
            except HypothesisNotFound:pass
            else:key=mapping['hypothesis_id']
        if key is not None and self.store.export(key)!=mapping:raise ConceptError('Mapa local não corresponde ao recibo vigente')
        self.mapping=mapping;self.live_key=key
        self.mapping_view.setPlainText(json.dumps({'left':a,'right':b,'claim':claim,'scope':'candidate only; no external truth authentication'},ensure_ascii=False,indent=2))
        src={'concept_id':a['id'],'domain':a['domain'],'meaning':a['meaning'],'conditions':a['conditions']}
        if a['kind']=='quantity':
            lo,hi=map(rational,claim['valid_source_interval']);value='0' if lo<=0<=hi else str(lo);src.update(value=value,unit=a['representation']['unit'])
        else:src.update(graph=a['representation'])
        self.input.setPlainText(json.dumps(src,ensure_ascii=False,indent=2));self.structural.setChecked(False);self.unmapped.setChecked(False);self.tabs.setCurrentIndex(1)
        self.status.setText('Mapa reproduzido. Confirme representação e limites antes de transformar.')
    def check_mapping_live(self,mapping,key=None):
        if key is None:
            try:self.store.hypothesis(mapping['hypothesis_id'])
            except HypothesisNotFound:return
            key=mapping['hypothesis_id']
        if self.store.export(key)!=mapping:raise ConceptError('Mapa local mudou/refutado; reabra uma revisão')
    def check_live(self):
        self.check_mapping_live(self.mapping,self.live_key)
    def run_translation(self):
        if not self.mapping:raise ConceptError('Selecione mapa validado')
        self.check_live();source=parse_json(self.input.toPlainText());result=translate(self.mapping,source,self.unmapped.isChecked(),self.structural.isChecked());self.accept(result)
    def visual(self):
        result=visual_mapping(self.event_count.text(),self.step_px.text());self.accept(result);self.tabs.setCurrentIndex(1)
    def accept(self,result):
        validate_artifact(result);self.artifact=result;self.history.append(result)
        self.output.setPlainText(json.dumps({k:result[k] for k in ('target','invariants','losses','roundtrip_status','scope')},ensure_ascii=False,indent=2));self.manifest.setPlainText(json.dumps({k:result[k] for k in ('schema','mode','source_sha256','target_sha256','sha256','promotion')},ensure_ascii=False,indent=2))
        i=self.history_table.rowCount();self.history_table.insertRow(i)
        for j,v in enumerate((result['mode'],result['source_sha256'][:12],result['target_sha256'][:12],len(result['losses']))):self.history_table.setItem(i,j,QTableWidgetItem(str(v)))
        self.status.setText('Transformação candidata reproduzida. Fonte preservada. Sem promoção automática.')
    def save(self):
        if self.artifact is None:raise ConceptError('Nenhum artefato validado')
        # Recheck current local hypothesis for the artefact itself, independently of current selection.
        if 'mapping' in self.artifact:
            self.check_mapping_live(self.artifact['mapping'])
        validate_artifact(self.artifact)
        path,_=QFileDialog.getSaveFileName(self,'Exportar artefato','arque-translation.json','JSON (*.json)')
        if path:
            if 'mapping' in self.artifact:self.check_mapping_live(self.artifact['mapping'])
            export_artifact(self.artifact,path);self.status.setText('Artefato novo exportado, sem sobrescrever origem.')
    def reopen(self):
        path,_=QFileDialog.getOpenFileName(self,'Reabrir artefato','','JSON (*.json)')
        if path:
            result=read_artifact(path);self.accept(result);self.status.setText('Artefato reproduzido (histórico não autentica fonte externa nem refutações futuras).')
