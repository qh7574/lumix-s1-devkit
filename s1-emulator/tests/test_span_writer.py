import contextlib, importlib.util, json, os, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'s1-emulator/runner/span_writer.py'
spec=importlib.util.spec_from_file_location('writer_under_test',source);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class WriterTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'_scratch');self.addCleanup(self.tmp.cleanup)
  self.out=Path(self.tmp.name)
  self.record={'transport_stops':[{'order':1,'cores':[{'r0':7}]}], 'runs':[{'order':1}], 'inherited_watch_v12':{'raw_attempts':[{'order':1}]},'timeline':[]}
  self.save,self.verify=mod.span_writer(SimpleNamespace(policy=SimpleNamespace(record=self.record)),SimpleNamespace(measure=lambda _:contextlib.nullcontext()),self.out,json,os)
 def test_complete_snapshots_match_standard_while_tail_changes(self):
  for i in range(5):
   for rows in (self.record['runs'],self.record['transport_stops'],self.record['inherited_watch_v12']['raw_attempts']):
    rows.append({'order':i+2,'data':['é',None,7.0]})
    for state in ('pending','complete'):
     rows[-1]['state']=state;self.save();self.verify()
     self.assertEqual((self.out/'response-span-v12.json').read_bytes(),(json.dumps(self.record,separators=(',',':'))+'\n').encode('ascii'))
 def test_sealed_history_detaches_retained_references(self):
  rows=self.record['transport_stops'];rows.append({'order':2});self.save()
  retained={'order':3,'cores':[{'r0':9}]};rows.append(retained);self.save();rows.append({'order':4});self.save()
  retained["cores"][0]["r0"]=999
  self.save();self.verify()
  self.assertEqual(self.record['transport_stops'][2]['cores'][0]['r0'],9)
  rows[-1:]=[{'order':5}]
  self.save();self.verify()
 def test_empty_slice_cannot_insert_before_sealed_prefix(self):
  rows=self.record["transport_stops"];rows.append({"order":2});self.save()
  rows.append({"order":3});self.save()
  with self.assertRaisesRegex(TypeError,"completed span history is immutable"):
   rows[0:0]=[{"order":99}]
  self.save();self.verify()
  self.assertEqual([row["order"] for row in rows],[1,2,3])
 def test_deleting_mutable_tail_keeps_empty_tail_json_valid(self):
  rows=self.record["transport_stops"];rows.append({"order":2});self.save()
  rows[-1:]=[]
  self.save();self.verify()
  self.assertEqual((self.out/"response-span-v12.json").read_bytes(),(json.dumps(self.record,separators=(",",":"))+chr(10)).encode("ascii"))
 def test_cached_history_not_walked_on_each_save(self):
  class CountJSON:
   calls=0
   def dumps(s,obj,**kw):
    if isinstance(obj,list) and len(obj)>10:s.calls+=1
    return json.dumps(obj,**kw)
   loads=staticmethod(json.loads)
  cj=CountJSON()
  r={'transport_stops':[{'order':i} for i in range(100)],'runs':[],'inherited_watch_v12':{'raw_attempts':[]}}
  save,verify=mod.span_writer(SimpleNamespace(policy=SimpleNamespace(record=r)),SimpleNamespace(measure=lambda _:contextlib.nullcontext()),self.out,cj,os)
  before=cj.calls
  for i in range(15):r['transport_stops'].append({'order':100+i});save()
  self.assertLessEqual(cj.calls-before,1)
 def test_existing_temporary_file_is_preserved(self):
  self.save();target=self.out/'response-span-v12.json';before=target.read_bytes();tmp=Path(str(target)+'.tmp');tmp.write_bytes(b'busy')
  with self.assertRaises(FileExistsError):self.save()
  self.assertEqual(tmp.read_bytes(),b'busy');self.assertEqual(target.read_bytes(),before)
 def test_short_write_and_failure_propagate(self):
  class BadOS:
   def __getattr__(s,n):return getattr(os,n)
   def write(s,fd,payload):raise OSError('injected write failure')
  save,_=mod.span_writer(SimpleNamespace(policy=SimpleNamespace(record=self.record)),SimpleNamespace(measure=lambda _:contextlib.nullcontext()),self.out,json,BadOS())
  with self.assertRaisesRegex(OSError,'injected'):save()
if __name__=='__main__':unittest.main()
