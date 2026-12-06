"""Synthetic fixtures test evidence handling, not live vocabulary truth."""
import copy, hashlib, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from bss import compile_spec
from emtree import audit_emtree, audit_execution


class EmtreeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        p=self.root/'fixture.txt'; p.write_text('Synthetic preferred heading fixture',encoding='utf-8')
        self.record=dict(label='heat stroke',record_label='heat stroke',authority='Emtree',status='VERIFIED',
            evidence_kind='official-export',source='https://www.embase.com/',edition='fixture edition',location='fixture record',
            preferred=True,verified_at='2026-01-01T00:00:00+00:00',capture_file='fixture.txt',
            capture_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
            review=dict(reviewer='test fixture',concept_fit=True,explosion_rationale='fixture children reviewed'))
        self.spec=dict(_evidence_root=str(self.root),terms=[dict(id='a',text='heat stroke',category='D',decision='INCLUDE',sources=['fixture'])],
            concepts=[dict(id='d',expression='a',emtree=[self.record])])
    def tearDown(self): self.temp.cleanup()
    def test_reviewed_record_compiles_both_platforms(self):
        q,_=compile_spec(self.spec)
        self.assertIn("'heat stroke'/exp",q['Embase.com'])
        self.assertIn('exp heat stroke/',q['Ovid Embase'])
        self.assertIn('.ti,ab,kf.',q['Ovid Embase']);self.assertNotIn('.ti,ab,kw.',q['Ovid Embase'])
        self.record['explode']=False
        q,_=compile_spec(self.spec);self.assertIn("'heat stroke'/de",q['Embase.com']);self.assertNotIn('exp heat stroke/',q['Ovid Embase'])
    def test_forged_or_incomplete_evidence_is_not_eligible(self):
        for key,value in [('authority','MeSH'),('record_label','heat exhaustion'),('preferred',False),
                          ('evidence_kind','published-strategy'),('capture_sha256','bad'),('verified_at','2099-01-01T00:00:00Z'),
                          ('source','https://embase.com.example.org/'),('review',{}),('capture_file','missing.txt')]:
            with self.subTest(key=key):
                r=copy.deepcopy(self.record);r[key]=value
                self.assertFalse(audit_emtree(r,self.root)['eligible'])
    def test_changed_artifact_invalidates_review(self):
        self.assertTrue(audit_emtree(self.record,self.root)['eligible'])
        (self.root/'fixture.txt').write_text('changed')
        self.assertFalse(audit_emtree(self.record,self.root)['eligible'])
    def test_corroboration_is_not_current_verification(self):
        self.record.update(status='CORROBORATED',evidence_kind='published-strategy')
        q,notes=compile_spec(self.spec)
        self.assertNotIn('/exp',q['Embase.com']); self.assertTrue(notes)
    def test_receipt_bound_to_query_platform_and_artifact(self):
        q='test query'
        r=dict(self.record,status='EXECUTED',platform='Embase.com',query=q,
               query_sha256=hashlib.sha256(q.encode()).hexdigest(),count=12,
               executed_at='2026-01-01T00:00:00Z',collection='articles',observer='fixture')
        self.assertTrue(audit_execution(r,q,'Embase.com',self.root)['accepted'])
        self.assertFalse(audit_execution(r,q+' extra','Embase.com',self.root)['accepted'])
        self.assertFalse(audit_execution(r,q,'Ovid Embase',self.root)['accepted'])
        r['count']=True;self.assertIsNone(audit_execution(r,q,'Embase.com',self.root)['count'])
    def test_apostrophe_heading_requires_manual_escaping(self):
        self.record['label']=self.record['record_label']="Crohn's disease"
        with self.assertRaises(ValueError):compile_spec(self.spec)
    def test_database_specific_term_decisions_preserve_other_queries(self):
        self.spec['terms'].append(dict(id='b',text='related expression',category='B',decision='OPTIONAL',
            decision_by_platform={'Embase.com':'INCLUDE'},sources=['fixture']))
        self.spec['concepts'][0]['platform_expressions']={'Embase.com':{'OR':['a','b']}}
        q,_=compile_spec(self.spec)
        self.assertIn('related expression',q['Embase.com']);self.assertNotIn('related expression',q['PubMed'])
        self.spec['terms'][1]['sources']=[]
        with self.assertRaises(ValueError):compile_spec(self.spec)


if __name__=='__main__': unittest.main()
