"""Evidence-linked bibliometric searches. Python 3.10+, standard library only."""
from __future__ import annotations
import argparse, collections, copy, datetime as dt, hashlib, json, re, sys, time
from pathlib import Path
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from transport import Transport, Policy, TransportError
from emtree import audit_emtree

VERSION = '1.1.0'
EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
def norm(s): return ' '.join(s.casefold().split())
def seq(x): return x if isinstance(x, list) else [x] if x else []
def value(x): return x.get('@value', '') if isinstance(x, dict) else x

class Client:
    def __init__(self, cache, offline=False, ttl=86400):
        self.cache = Path(cache); self.cache.mkdir(parents=True, exist_ok=True)
        self.offline, self.ttl, self.transport = offline, ttl, Transport()
        self.log = []
    def get(self, url, params=None):
        params = params or {}
        key = hashlib.sha256((url + '?' + urlencode(sorted(params.items()))).encode()).hexdigest()
        target = self.cache / (key + '.json')
        cached = load(target) if target.exists() else None
        fresh = cached and time.time() - cached['epoch'] <= self.ttl
        if cached and (fresh or self.offline):
            self.log.append(dict(url=url, params=params, retrieved_at=cached['retrieved_at'], cache=True, stale=not fresh))
            return cached['body'].encode()
        if self.offline: raise RuntimeError('Offline cache miss: ' + url)
        body = self.transport.request(url, params, headers={'User-Agent':'bibliometric-search-strategy/1.0','Accept':'application/json, application/xml;q=0.9'}, policy=Policy(retries=2, timeout_seconds=25, per_second=2))
        row = dict(epoch=time.time(), retrieved_at=now(), body=body.decode('utf-8'))
        save(target, row); self.log.append(dict(url=url, params=params, retrieved_at=row['retrieved_at'], cache=False))
        return body
    def json(self, url, params=None): return json.loads(self.get(url, params))
    def search(self, query, retmax=10):
        d = self.json(EUTILS+'esearch.fcgi', dict(db='pubmed',term=query,retmode='json',retmax=str(retmax),tool='bibliometric_search_strategy'))
        if 'esearchresult' not in d: raise RuntimeError('Invalid ESearch response')
        r = d['esearchresult']
        if r.get('ERROR'): raise RuntimeError(str(r['ERROR']))
        return dict(query=query, count=int(r['count']), ids=r.get('idlist',[]), translation=r.get('querytranslation'), warnings=r.get('warninglist',{}), errors=r.get('errorlist',{}), observed_at=self.log[-1]['retrieved_at'], cached=self.log[-1]['cache'])
    def fetch(self, ids):
        if not ids: return []
        raw = self.get(EUTILS+'efetch.fcgi',dict(db='pubmed',id=','.join(ids),retmode='xml',tool='bibliometric_search_strategy'))
        root = ET.fromstring(raw); rows=[]
        for a in root.findall('.//PubmedArticle'):
            txt=lambda p: ' '.join(''.join(e.itertext()) for e in a.findall(p))
            rows.append(dict(pmid=txt('.//MedlineCitation/PMID'),title=txt('.//ArticleTitle'),abstract=txt('.//AbstractText'),journal=txt('.//Journal/Title'),year=txt('.//JournalIssue/PubDate/Year') or txt('.//JournalIssue/PubDate/MedlineDate'),doi=txt('.//ArticleId[@IdType="doi"]'),keywords=[ ''.join(e.itertext()) for e in a.findall('.//Keyword')],mesh=[ ''.join(e.itertext()) for e in a.findall('.//DescriptorName')]))
        return rows
    def mesh(self, label):
        base='https://id.nlm.nih.gov/mesh/'
        matches=self.json(base+'lookup/descriptor',dict(label=label,match='exact',limit='50'))
        exact=[m for m in matches if norm(m['label'])==norm(label)]
        if len(exact)!=1: return dict(requested=label,status='UNVERIFIED',reason='No unique canonical descriptor match',candidates=matches)
        uid=exact[0]['resource'].rsplit('/',1)[-1]
        if not re.fullmatch(r'D\d+',uid): raise ValueError('Not a descriptor')
        d=self.json(base+uid+'.json'); details=self.json(base+'lookup/details',dict(descriptor=uid,includes='terms,seealso'))
        concepts=seq(d.get('concept'))+seq(d.get('preferredConcept'))
        notes=[]
        for c in dict.fromkeys(concepts):
            obj=self.json(c.replace('http:','https:')+'.json')
            if obj.get('scopeNote'): notes.append(value(obj['scopeNote']))
        versions=self.json(base+'lookup/years')
        return dict(requested=label,status='VERIFIED',uid=uid,label=value(d['label']),entry_terms=details.get('terms',[]),scope_notes=notes,trees=seq(d.get('treeNumber')),broader=seq(d.get('broaderDescriptor')),seealso=details.get('seealso',[]),previous_indexing=value(d.get('previousIndexing','')),introduced=d.get('dateIntroduced'),record_updated=d.get('lastUpdated'),vocabulary_version='NLM current live RDF; available years: '+str(versions),queried_at=self.log[-1]['retrieved_at'],source=base+uid)

def atom(text):
    if not isinstance(text,str) or not text.strip() or re.search(r'[\[\]{}()"\n\r:;/]',text): raise ValueError('Unsafe term: '+repr(text))
    if re.search(r'\b(AND|OR|NOT)\b',text): raise ValueError('Use structured Boolean nodes')
    if '*' in text and any(len(t.split('*')[0])<4 for t in text.split() if '*' in t): raise ValueError('Truncation stem too short')
    if '?' in text or '$' in text: raise ValueError('Only * truncation supported')
    return '"'+text.strip()+'"'

def compile_spec(spec, authorities=None):
    """Compile an explicit concept tree; never translate controlled vocabularies."""
    terms={t['id']:t for t in spec['terms']}
    if len(terms)!=len(spec['terms']): raise ValueError('Duplicate term IDs')
    for t in terms.values():
        atom(t['text'])
        if t['decision'] not in {'INCLUDE','OPTIONAL','EXCLUDE','UNVERIFIED'}: raise ValueError('Invalid decision')
        decisions=[t['decision']]+list(t.get('decision_by_platform',{}).values())
        if any(d not in {'INCLUDE','OPTIONAL','EXCLUDE','UNVERIFIED'} for d in decisions): raise ValueError('Invalid platform decision')
        if 'INCLUDE' in decisions and (not t.get('sources') or t.get('category')=='F'): raise ValueError('Included term lacks external evidence')
    def free(node, db):
        if isinstance(node,str):
            t=terms[node]
            if t.get('decision_by_platform',{}).get(db,t['decision'])!='INCLUDE': raise ValueError('Expression references non-included term '+node)
            s=atom(t['text'])
            if db=='Ovid Embase': return '('+s+').ti,ab,kf.'
            return s+{'PubMed':'[tiab]','Embase.com':':ti,ab,kw','Cochrane':':ti,ab,kw'}.get(db,'')
        if len(node)!=1 or next(iter(node)) not in {'AND','OR'}: raise ValueError('Unsupported Boolean node')
        op=next(iter(node)); children=node[op]
        if not children: raise ValueError('Empty Boolean node')
        return '('+(' '+op+' ').join(free(c,db) for c in children)+')'
    out={}; notes=[]
    for db in ['PubMed','WoS','Scopus','Embase.com','Ovid Embase','Cochrane']:
        blocks=[]
        for c in spec['concepts']:
            if c.get('role','core')!='core': continue
            f=free(c.get('platform_expressions',{}).get(db,c['expression']),db); headings=[]
            if db in {'PubMed','Cochrane'}:
                for m in c.get('mesh',[]):
                    record=(authorities or {}).get(m['label'],{})
                    if record.get('status')!='VERIFIED' or norm(record.get('label',''))!=norm(m['label']):
                        notes.append(db+': omitted unverified MeSH '+m['label']); continue
                    if db=='PubMed': headings.append(atom(m['label'])+('[Mesh]' if m.get('explode',True) else '[Mesh:noexp]'))
                    else: headings.append('[mh '+('^' if not m.get('explode',True) else '')+atom(m['label'])+']')
            if db in {'Embase.com','Ovid Embase'}:
                for e in c.get('emtree',[]):
                    audit=audit_emtree(e,spec.get('_evidence_root','.'))
                    if not audit['eligible']:
                        notes.append(db+': omitted Emtree '+e['label']+'; '+'; '.join(audit['errors'])); continue
                    label=atom(e['label'])[1:-1]
                    if "'" in label: raise ValueError('Emtree heading apostrophe needs manual platform escaping')
                    headings.append(("'"+label+"'/"+('exp' if e.get('explode',True) else 'de')) if db=='Embase.com' else ('exp ' if e.get('explode',True) else '')+label+'/')
            block='('+' OR '.join(headings+[f])+')'
            if db=='WoS': block='TS='+block
            if db=='Scopus': block='TITLE-ABS-KEY'+block
            blocks.append(block)
        if not blocks: raise ValueError('No core concepts')
        out[db]=' AND '.join(blocks)
    return out,sorted(set(notes))

def lint(query,db):
    stack=[]; quoted=False; errors=[]
    for ch in query:
        if ch=='"': quoted=not quoted
        elif not quoted:
            if ch in '([': stack.append(ch)
            elif ch in ')]':
                if not stack or stack.pop()!=dict(zip(')]','(['))[ch]: errors.append('Unbalanced brackets')
    if stack or quoted: errors.append('Unclosed bracket or quote')
    if '\n' in query or '\r' in query: errors.append('Not horizontal')
    if re.search(r'\bNOT\b',query): errors.append('NOT requires explicit rationale and manual review')
    if db!='PubMed' and re.search(r'\[(tiab|Mesh)',query,re.I): errors.append('PubMed field leakage')
    return errors

def mine(records):
    found=collections.defaultdict(set)
    stops=set('the a an of in and or to for with on by from is are was were study patients treatment'.split())
    for r in records:
        words=re.findall(r"[a-z][a-z-]+",(r.get('title','')+' '+r.get('abstract','')).lower())
        for n in (1,2,3):
            for i in range(len(words)-n+1):
                w=words[i:i+n]
                if w[0] in stops or w[-1] in stops: continue
                found[' '.join(w)].add(r['pmid'])
        for k in r.get('keywords',[]): found[k.lower()].add(r['pmid'])
    return [dict(text=t,category='D',decision='UNVERIFIED',document_frequency=len(ids),sources=['https://pubmed.ncbi.nlm.nih.gov/'+i+'/' for i in sorted(ids)]) for t,ids in sorted(found.items(),key=lambda x:(-len(x[1]),x[0]))]

def validate(client,spec,queries):
    report={'created_at':now(),'tool_version':VERSION,'mode':'offline-cache-only' if client.offline else 'online-with-cache','databases':{},'versions':{},'recall':[],'modules':{},'contributions':[]}
    for db,q in queries.items(): report['databases'][db]={'static_errors':lint(q,db),'execution':'未实际验证','count':None}
    q=queries['PubMed']
    def attempt(fn):
        try: return fn()
        except (RuntimeError,TransportError,ValueError,ET.ParseError) as e: return {'status':'UNVERIFIED','error':str(e)}
    result=attempt(lambda:client.search(q,20))
    report['databases']['PubMed'].update(result)
    report['databases']['PubMed']['execution']=('已取得缓存的历史实际查询结果（非本次联网）' if result.get('cached') else '实际查询完成（须检查 warnings/errors）') if 'count' in result else '未实际验证'
    report['databases']['PubMed']['review_status']='NEEDS_REVIEW' if result.get('warnings') or result.get('errors') else 'EXECUTED' if 'count' in result else 'UNVERIFIED'
    report['sample_records']=attempt(lambda:client.fetch(result.get('ids',[])))
    for seed in spec.get('seeds',[]):
        pmid=seed['pmid']; hit=attempt(lambda:client.search('('+q+') AND '+pmid+'[uid]',1))
        indexed=attempt(lambda:client.search(pmid+'[uid]',1))
        report['recall'].append(dict(seed,hit=hit.get('count'),indexed=indexed.get('count'),evidence=hit))
    for c in spec['concepts']:
        if c.get('role','core')!='core': continue
        single=dict(spec,concepts=[c]); sq,_=compile_spec(single,spec.get('_authorities',{}))
        report['modules'][c['id']]=attempt(lambda:client.search(sq['PubMed'],0))
    for v in spec.get('comparators',[]):
        if v.get('query'):
            report['versions'][v['id']]=dict(source=v.get('source'),scope=v.get('scope'),result=attempt(lambda:client.search(v['query'],0)),added_by_main=attempt(lambda:client.search('('+q+') NOT ('+v['query']+')',0)),added_by_comparator=attempt(lambda:client.search('('+v['query']+') NOT ('+q+')',0)))
            seeds=[s['pmid'] for s in spec.get('seeds',[])]
            if seeds:
                probe=attempt(lambda:client.search('('+v['query']+') AND ('+' OR '.join(i+'[uid]' for i in seeds)+')',len(seeds)))
                report['versions'][v['id']]['development_seed_test']=dict(evidence=probe,retrieved=probe.get('ids'),missed=[i for i in seeds if i not in probe['ids']] if 'ids' in probe else None,denominator=len(seeds))
    # Marginal term contribution is observational; never delete solely for zero hits.
    for t in spec['terms']:
        if t['decision']=='INCLUDE' and t.get('test_contribution'):
            reduced=without_term(spec,t['id'])
            if reduced is not None:
                rq,_=compile_spec(reduced,spec.get('_authorities',{}))
                report['contributions'].append(dict(term=t['text'],method='Full query minus query rebuilt without this free-text term; controlled headings retained',result=attempt(lambda:client.search('('+q+') NOT ('+rq['PubMed']+')',0))))
    return report

def without_term(spec,term_id):
    """Remove an OR alternative; if an AND branch loses a required leaf drop that branch."""
    def prune(node):
        if isinstance(node,str): return None if node==term_id else node
        op=next(iter(node)); children=[prune(c) for c in node[op]]
        if op=='AND' and any(c is None for c in children): return None
        children=[c for c in children if c is not None]
        return {op:children} if children else None
    result=copy.deepcopy(spec)
    for c in result['concepts']:
        c['expression']=prune(c['expression'])
        if c.get('role','core')=='core' and c['expression'] is None: return None
        for db,node in c.get('platform_expressions',{}).items():
            c['platform_expressions'][db]=prune(node)
            if c.get('role','core')=='core' and c['platform_expressions'][db] is None: return None
    return result

def run(specpath,out,client):
    spec=load(specpath); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    spec['_evidence_root']=str(Path(specpath).resolve().parent)
    save(out/'emtree-evidence-audit.json',[dict(concept=c['id'],**audit_emtree(e,spec['_evidence_root'])) for c in spec['concepts'] for e in c.get('emtree',[])])
    authorities={}
    for c in spec['concepts']:
        for m in c.get('mesh',[]):
            if m['label'] in authorities: continue
            try: authorities[m['label']]=client.mesh(m['label'])
            except (RuntimeError,TransportError,ValueError) as e: authorities[m['label']]=dict(status='UNVERIFIED',error=str(e))
    save(out/'mesh-evidence.json',authorities)
    queries,notes=compile_spec(spec,authorities)
    spec['_authorities']=authorities
    save(out/'queries.json',queries)
    for db,q in queries.items(): (out/(db.replace(' ','_')+'.txt')).write_text(q+'\n',encoding='utf-8')
    report=validate(client,spec,queries); report['conversion_notes']=notes
    save(out/'validation.json',report); save(out/'request-log.json',client.log)
    records=report.get('sample_records',[])
    if isinstance(records,list): save(out/'mined-candidates.json',mine(records))
    render(spec,queries,authorities,report,out)
    return report

def render(spec,queries,authority,report,out):
    lines=['# '+spec['topic'],'','## A. 主题和边界',spec['scope'],'','## B. 主题词与自由词','','|概念|词|类型/来源|处理|理由|','|---|---|---|---|---|']
    for c in spec['concepts']:
        for m in c.get('mesh',[]):
            a=authority[m['label']]; lines.append('|'+ '|'.join([c['id'],m['label'],'MeSH / '+a.get('source','NLM unavailable'),a['status'],m.get('rationale','')])+'|')
        for e in c.get('emtree',[]):
            a=audit_emtree(e,spec.get('_evidence_root','.'))
            lines.append('|'+ '|'.join([c['id'],e['label'],'Emtree / '+e.get('source','unavailable'),'VERIFIED evidence supplied' if a['eligible'] else e.get('status','UNVERIFIED')+' / omitted',e.get('rationale','')])+'|')
    for t in spec['terms']: lines.append('|'+ '|'.join([t.get('concept',''),t['text'],t['category']+' / '+'; '.join(t.get('sources',[])),t['decision'],t['reason']])+'|')
    lines+=['','## C. 文献证据']
    for r in spec['references']: lines+=['- '+r['title']+' ('+str(r['year'])+'), '+r['journal']+'. '+r['url']+' — 查阅位置：'+r['location']+'；用途：'+r['use']]
    lines+=['','## D. 完整横向检索式']
    for db,q in queries.items(): lines+=['','### '+db,'```text',q,'```']
    accepted=[e['label'] for c in spec['concepts'] for e in c.get('emtree',[]) if audit_emtree(e,spec.get('_evidence_root','.'))['eligible']]
    lines+=['','Embase Emtree 已接受的证据记录：'+(', '.join(accepted) if accepted else '无；当前编译结果为自由词草案')+'。词表证据与平台实际执行分别报告。Ovid 使用 ti,ab,kf；kw 为完整关键词字段，不能当作 kf。Cochrane 使用 Search Manager 的紧凑 [mh] 语法；需在目标库实际测试。','','## E. 验证报告',f"生成时间（UTC）：{report['created_at']}",'']
    for db,r in report['databases'].items(): lines+=['- '+db+'：'+r['execution']+'；数量='+str(r.get('count'))+'；静态问题='+str(r['static_errors'])]
    lines+=['','关键文献召回（开发样本，不能解释为独立总体敏感度）：']
    for r in report['recall']: lines+=['- PMID '+r['pmid']+'：命中='+str(r['hit'])+'；在库='+str(r['indexed'])+'；'+r.get('reason','')]
    lines+=['','模块、版本差集、词贡献、API 翻译和警告见 validation.json。主题相关性须阅读 sample_records 并保存人工 relevance-review.json；脚本不自动把结果判为相关。','未实际运行的平台不报告命中数。缓存响应保留原获取时间。','']
    for v,r in report['versions'].items(): lines+=['- 对照 '+v+'：'+str(r)]
    lines+=['','转换记录：']+['- '+n for n in report['conversion_notes']]
    methods=spec.get('methods','A concept-based search strategy was developed for the bibliometric study. Candidate terms were identified from the NLM MeSH vocabulary and relevant published literature, then assessed for conceptual relevance. Database-specific strategies combined synonyms with OR and essential concepts with AND. No study-design, language, or publication-year filters were applied. Execution dates, platforms, complete queries, and validation results are reported separately; platforms without access remain untested.')
    if report['databases']['PubMed'].get('count') is None:
        methods='This report is an unvalidated search-strategy draft. Candidate terminology and literature sources were retained from the supplied specification. Vocabulary checks and database searches could not be completed in this run. The proposed strategies require live validation before they can be reported as executed searches.'
    elif report.get('mode')=='offline-cache-only':
        methods+=' This run replayed cached evidence; observation dates refer to the original retrievals, and no new live database execution was performed.'
    lines+=['','## F. Methods (draft; adapt to actual execution)',methods]
    (out/'strategy-report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--cache',default='.bss-cache'); p.add_argument('--offline',action='store_true')
    s=p.add_subparsers(dest='cmd',required=True)
    m=s.add_parser('mesh'); m.add_argument('label'); m.add_argument('--out',required=True)
    d=s.add_parser('discover'); d.add_argument('query'); d.add_argument('--out',required=True); d.add_argument('--limit',type=int,default=15)
    r=s.add_parser('run'); r.add_argument('spec'); r.add_argument('--out',required=True)
    e=s.add_parser('audit-emtree'); e.add_argument('spec'); e.add_argument('--out',required=True)
    a=p.parse_args(); c=Client(a.cache,a.offline)
    if a.cmd=='mesh': save(a.out,c.mesh(a.label))
    elif a.cmd=='discover':
        result=c.search(a.query,a.limit); records=c.fetch(result['ids']); save(a.out,dict(search=result,records=records,candidates=mine(records),requests=c.log))
    elif a.cmd=='audit-emtree':
        spec=load(a.spec); root=Path(a.spec).resolve().parent
        save(a.out,[dict(concept=c['id'],**audit_emtree(e,root)) for c in spec['concepts'] for e in c.get('emtree',[])])
    else:
        result=run(a.spec,a.out,c); print(json.dumps({'out':str(Path(a.out).resolve()),'PubMed':result['databases']['PubMed']},ensure_ascii=False))
if __name__=='__main__': main()
