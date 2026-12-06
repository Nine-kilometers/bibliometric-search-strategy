import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from bss import Client, compile_spec, lint, mine, atom, save, without_term, render

def spec():
    return dict(terms=[dict(id='a',text='heat stroke',category='D',decision='INCLUDE',sources=['https://pubmed.ncbi.nlm.nih.gov/33167534/']),dict(id='b',text='exertion',category='E',decision='INCLUDE',sources=['test'])],concepts=[dict(id='d',expression={'AND':['a','b']},mesh=[dict(label='Heat Stroke')])])

class FunctionalTests(unittest.TestCase):
    def test_logic_across_databases(self):
        q,_=compile_spec(spec())
        for db,s in q.items():
            self.assertIn(' AND ',s); self.assertFalse(lint(s,db))
        self.assertTrue(q['WoS'].startswith('TS=')); self.assertTrue(q['Scopus'].startswith('TITLE-ABS-KEY('))
    def test_only_official_canonical_mesh(self):
        s=spec(); q,_=compile_spec(s,{'Heat Stroke':dict(status='VERIFIED',label='Heat Stroke')})
        self.assertLess(q['PubMed'].index('[Mesh]'),q['PubMed'].index('[tiab]'))
        q,notes=compile_spec(s,{'Heat Stroke':dict(status='VERIFIED',label='Heat Exhaustion')})
        self.assertNotIn('[Mesh]',q['PubMed']); self.assertTrue(notes)
    def test_no_mesh_to_emtree_mapping(self):
        q,_=compile_spec(spec(),{'Heat Stroke':dict(status='VERIFIED',label='Heat Stroke')})
        self.assertNotIn('/exp',q['Embase.com'])
    def test_emtree_evidence_gate(self):
        s=spec(); s['concepts'][0]['emtree']=[dict(label='heat stroke',status='UNVERIFIED')]
        q,_=compile_spec(s); self.assertNotIn('/exp',q['Embase.com'])
        s['concepts'][0]['emtree'][0].update(status='VERIFIED',source='official-export',verified_at='2026-11-08')
        q,notes=compile_spec(s); self.assertNotIn('/exp',q['Embase.com']); self.assertTrue(notes)
    def test_unverified_and_ai_terms_rejected(self):
        for key,val in [('decision','UNVERIFIED'),('category','F'),('sources',[])]:
            s=spec(); s['terms'][0][key]=val
            with self.assertRaises(ValueError): compile_spec(s)
    def test_unsafe_syntax(self):
        for t in ['x[tiab]','x OR y','foo)','a*','x\nbar','x?']:
            with self.assertRaises(ValueError): atom(t)
    def test_mining_provenance_not_frequency_inclusion(self):
        r=mine([dict(pmid='123',title='Fluid resuscitation fluid resuscitation')])
        row=next(x for x in r if x['text']=='fluid resuscitation')
        self.assertEqual(row['document_frequency'],1); self.assertEqual(row['decision'],'UNVERIFIED'); self.assertIn('/123/',row['sources'][0])
    def test_offline_miss_is_not_zero(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError): Client(d,offline=True).search('heatstroke')
    def test_cache_preserves_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            import hashlib
            url='https://example.org/a'; key=hashlib.sha256((url+'?').encode()).hexdigest()
            save(Path(d)/(key+'.json'),dict(epoch=0,retrieved_at='2000-01-01',body='{}'))
            c=Client(d,True); self.assertEqual(c.json(url),{}); self.assertTrue(c.log[0]['stale']); self.assertEqual(c.log[0]['retrieved_at'],'2000-01-01')
    def test_lint_bad_brackets(self): self.assertTrue(lint('("x"[tiab]','PubMed'))
    def test_true_marginal_preserves_headings(self):
        s=spec(); s['concepts'][0]['expression']={'OR':['a','b']}
        authority={'Heat Stroke':dict(status='VERIFIED',label='Heat Stroke')}
        q,_=compile_spec(without_term(s,'b'),authority)
        self.assertIn('[Mesh]',q['PubMed']); self.assertNotIn('exertion',q['PubMed'])
        self.assertEqual(s['concepts'][0]['expression'],{'OR':['a','b']})
    def test_drop_incomplete_conjunctive_alternative(self):
        s=spec(); s['concepts'][0]['expression']={'OR':[{'AND':['a','b']},'a']}
        r=without_term(s,'b'); self.assertEqual(r['concepts'][0]['expression'],{'OR':['a']})
    def test_failed_response_never_becomes_zero_count(self):
        with tempfile.TemporaryDirectory() as d:
            c=Client(d); c.json=lambda *a,**k: {'error':'backend failure'}
            with self.assertRaises(RuntimeError): c.search('asthma')
    def test_failed_run_does_not_repeat_successful_methods(self):
        s=spec();s.update(topic='test',scope='test',references=[],methods='PubMed was searched successfully.')
        for t in s['terms']: t['reason']='test fixture'
        r=dict(created_at='2026-11-08',recall=[],versions={},conversion_notes=[],databases={'PubMed':dict(count=None,execution='UNVERIFIED',static_errors=[])})
        with tempfile.TemporaryDirectory() as d:
            render(s,{'PubMed':'test'},{'Heat Stroke':dict(status='UNVERIFIED')},r,Path(d))
            text=(Path(d)/'strategy-report.md').read_text(encoding='utf-8')
            self.assertNotIn('searched successfully',text);self.assertIn('unvalidated search-strategy draft',text)
    def test_transport_retry_and_pacing(self):
        import io,urllib.error
        from transport import Transport,Policy
        calls=[]; sleeps=[]; ticks=[0.0]
        def sleep(x): sleeps.append(x); ticks[0]+=x
        def opener(*a,**k):
            calls.append(1)
            if len(calls)==1: raise urllib.error.HTTPError('https://test',503,'busy',{},None)
            return io.BytesIO(b'OK')
        t=Transport(opener=opener,clock=lambda:ticks[0],sleep=sleep)
        p=Policy(retries=1,per_second=2)
        self.assertEqual(t.request('https://test',{},policy=p),b'OK')
        self.assertEqual(t.request('https://test',{},policy=p),b'OK')
        self.assertEqual(len(calls),3); self.assertIn(0.5,sleeps)

if __name__=='__main__': unittest.main()
