# ARQUÉ 0.1.0 — laboratório de conceitos (P21)

Programa/módulo local independente de investigação de analogias e conversões declaradas. Implementa a identidade do caderno P21: três vistas, azul/petróleo/verde, ícone original BR21 PNG SHA256 dc6030bf79d9e0ff4e01ea5919fcc7f8b75b47476b8f3d0319624170e79f6570, ICO derivado, controles de desktop integrados. Não é descobridor universal, não prova equivalência física e não altera programas existentes.

## Abrir
ABRIR-ARQUE.bat (Python 3.10+, PyQt6). Demo isolada: python -B -m arque --demo. Banco normal em ~/.arque/concepts.sqlite3; demonstração separada, nunca incluída no pacote. Código do núcleo depende só de stdlib; interface PyQt6.

## Fluxo nativo
1. Domínios e conceitos: importar JSON tipado, escolher duas versões, visualizar grafos/intervalos, comparar invariantes e registrar hipótese. Papel ambíguo exige mapeamento bijetivo explícito. Perfil MÉTRON opcional é diagnóstico estatístico real, não evidência de equivalência.
2. Hipóteses & evidências: resultado inicial candidato, incompatível ou indeterminado; fontes, limites, conversão declarada, prova por exemplos positivos e contraexemplo. Importa casos JSON declarados; modo demo fornece fixtures sintéticas. Refutação é anexada como evidência, não apagada. Se coexistem aprovação nos casos e refutação, estado conflitante bloqueia exportação até nova versão/hipótese revisada.
3. Conceitos reutilizáveis: só candidatos que passaram os casos sem refutação, busca e fonte, exportação JSON com SHA e replay da prova, promoção false. A mesa Tradutor P40 agora consome e revalida o contrato arque.mapping.v1 dentro do ARQUÉ, sem um segundo aplicativo.

## Contrato de representação
Conceito: id, domain, definition, kind (quantity|graph), meaning, conditions[], source {ref,sha256} ou null, representation. A origem é declarada e não autenticada remotamente; ausência de fonte/condições retorna indeterminado.
Quantity: unit, dimension[7] (L, M, T, I, temperatura, quantidade de matéria, intensidade luminosa), minimum, maximum como racionais explícitos. Unidades fechadas m/cm/km, s/min/h, K/degC, deltaK/deltaC, J/N*m. Não transformar duas grandezas de mesma dimensão mas semântica diferente. Temperatura nível absoluto e diferença têm contratos separados; limite absoluto e intervalo explícito aplicados; cálculo Fraction exato, sem arredondamento escondido. Fontes conceituais: BIPM unidades SI, kelvin e constantes definidoras, documentadas na pesquisa R11.
Graph: nodes [{id,role}], edges [{source,target,type}]; 1–32 nós, até 128 arestas, grafo simples dirigido/tipado, não permite laço, duplicata, órfã. Mapeamento bijetivo preserva papéis e arestas; pelo papel único ou declaração explícita, não por nome. Igualdade estrutural significa analogia candidata, mesmo se os domínios não são iguais.
Exemplos: 3–64 casos, mínimo 2 positivos + 1 contraexemplo, sem repetições nem par de proposta em holdout de grafo. Quantidade usa value/expected (texto racional ou reject), grafo usa left/right/expected (candidate_analogy/reject/unknown) e mapping opcional. Prova cobre valores/casos fornecidos, não autentica independência real dos dados nem generalização fora dos limites. Refutação manual e resultado de testes ficam preservados.

## Reuso comprovado
MÉTRON 0.1.0 via FOTRIZ sibling (binding/runtime SHA pinados, executor nativo e recibo) calcula perfil de grafo; a prova real detectou 4 nós na fixture. Não copia motor, não modifica o FOTRIZ. Bridge é opcional: sem sibling pinado, botão retorna indisponível e teste específico é pulado; nenhuma carga de código arbitrário ou caminho fornecido pelo usuário. O código pinado é verificado antes de execução; FOTRIZ confere o snapshot interno. HEUREKA/CAIN/MNEMOS/MRC/Fábricas: integrações futuras por registro nativo, não alegadas presentes. Conversão precisa e isomorfismo restrito são domínio deste módulo, não motor genérico duplicado. Nenhuma simulação de sistemas de risco, dados privados ou intervenção.

## QA
135/135 testes Windows na máquina autorizada, 1,072s. 35 conversões comprimento com round-trip exato, 30 duração, 35 grafos com nomes/ordem permutados e perturbação negativa. Outros casos: dimensão, semântica, temperatura absoluta/delta, fonte ausente, unidade desconhecida, intervalo, mapeamento ambíguo, rejeição de prova falsificada, persistência e concorrência, conflito e exportação bloqueada. Smoke Qt com WA_DontShowOnScreen: três telas próprias, perfil MÉTRON real, duas provas, fonte, exportação. Capturas reais próprias, não captura da área de trabalho. Sem teste de descoberta universal, sem validação física ou instalação/promoção.

## Pendências
Ampliar catálogo mediante revisão de fonte, equivalência de condições semânticas, busca de mapeamentos ambíguos mais complexos e provas de transferência fora das fixtures; integrar consumidores via contratos. O banco é local e não criptografado; não incluir conteúdo privado/protegido sem autorização. Não publicar código automático.


## P40 consolidado — Tradutor Universal de Domínios
A quarta entrada de navegação abre as três vistas P40 (origem/destino, prévia/validação, artefato/histórico) no mesmo ARQUÉ. Selecionar hipótese local apoiada nos casos ou arquivo JSON do mapa candidato; revalidar hash, versão, conceitos, relação, exemplos e prova antes de transformar. A seleção local é conferida contra refutações posteriores antes de cálculo e exportação. Mapas históricos externos não autenticam verdade nem refutações futuras.

Quantidade: mesma semântica/unidade/condições fixadas por ARQUÉ, Fraction exato, intervalo e inversa. Grafo: somente renomeação bijetiva da representação fixada com papéis/arestas preservados, confirmação de analogia estrutural e significado compatível; não equivalência física. Campos sem destino exigem confirmação e são preservados na fonte, mas marcados perda irreversível a partir do derivado. O modo visual sintético contagem × escala declarada em px é transformação de representação (4×12=48 px), não conversão física ou música. Reabrir artefato reproduz exatamente a transformação e valida SHA. Exporta arquivo novo; sem sobrescrever fonte, auto-promoção ou publicar código.

QA: 161/161 completos (135 P21 anteriores +26 P40), três capturas Qt WA_DontShowOnScreen do próprio widget em provas/P40-T01/T02/T03-SMOKE.png. Manifesto anterior P21 intacto em provas/MANIFESTO-P21-HISTORICO.json. Consulte TRADUTOR-P40.md.
