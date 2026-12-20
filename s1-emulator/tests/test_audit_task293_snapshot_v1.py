import copy,unittest
from task293_snapshot_v1 import Snapshot
from test_task293_snapshot_v1 import fixture,CODE,C
from audit_task293_snapshot_v1 import audit_snapshot
class AuditTests(unittest.TestCase):
    def record(self):
        a,m,read,calls=fixture();j={};Snapshot(CODE,j).capture(a,read)
        j.update(post_cores=copy.deepcopy(a['cores']),post_stop=a['stop'],rows_unchanged=True)
        return j
    def test_raw_recomputation_proves_only_one_pending_observation(self):
        r=audit_snapshot(self.record(),'/offline/case/guest',CODE)
        self.assertEqual(r.get('activity'),'active_command04_pending')
        self.assertEqual(r.get('packet_address'),0x3a63ba0)
        self.assertFalse(r.get('response_or_rootcause_proven',True))
    def test_forged_summary_cannot_turn_pending_into_completed(self):
        j=self.record();j['derived']['status_raw']=0
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/offline/case/guest',CODE)
    def test_changed_raw_sender_cannot_borrow_valid_derived_identity(self):
        j=self.record();row=next(x for x in j['reads'] if x['address']==C and x['size']==56)
        raw=bytearray.fromhex(row['bytes']);raw[24:28]=(292).to_bytes(4,'little');row['bytes']=raw.hex()
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/offline/case/guest',CODE)
    def test_missing_tail_cannot_pass_by_summary(self):
        j=self.record();j['reads']=[x for x in j['reads'] if x['address']!=C+0xc0]
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/offline/case/guest',CODE)
    def test_other_generic_wait_is_an_auditable_unsupported_terminal(self):
        for address,value in ((0x3a63a60+0xec,0x123457),(0x3a63a60+0x104,0x2bcfb7)):
            with self.subTest(address=address):
                a,m,_,_=fixture();m[address,4]=value.to_bytes(4,'little')
                j={};Snapshot(CODE,j).capture(a,lambda cpu,addr,n:m[addr,n])
                j.update(post_cores=copy.deepcopy(a['cores']),post_stop=a['stop'],rows_unchanged=True)
                r=audit_snapshot(j,'/offline/case/guest',CODE)
                self.assertEqual(r.get('activity'),'unsupported')
                self.assertFalse(r.get('response_or_rootcause_proven',True))
    def test_unknown_request_or_higher_caller_can_be_sealed_without_activity_claim(self):
        for address,value in ((0x3a63a60+0xf8,C+8),(0x3a63a60+0x13c,0x48ede3),(C+0x1fc,0x123457)):
            with self.subTest(address=address):
                a,m,_,_=fixture();m[address,4]=value.to_bytes(4,'little')
                j={};Snapshot(CODE,j).capture(a,lambda cpu,addr,n:m[addr,n])
                j.update(post_cores=copy.deepcopy(a['cores']),post_stop=a['stop'],rows_unchanged=True)
                self.assertEqual(audit_snapshot(j,'/offline/case/guest',CODE).get('activity'),'unsupported')
    def test_unsupported_cannot_hide_later_pointer_reads(self):
        a,m,_,_=fixture();m[0x3a63a60+0x104,4]=(0x2bcfb7).to_bytes(4,'little')
        j={};Snapshot(CODE,j).capture(a,lambda cpu,addr,n:m[addr,n])
        j.update(post_cores=copy.deepcopy(a['cores']),post_stop=a['stop'],rows_unchanged=True)
        extra=dict(j['reads'][-1],order=len(j['reads'])+1,address=C,size=4,bytes='00000000',returned_bytes=4,missing_address=C+4,missing_bytes=0)
        j['reads'].append(extra);j['requested_bytes']+=4;j['returned_bytes']+=4
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/offline/case/guest',CODE)
    def test_honest_partial_with_moved_rows_is_retained_without_activity(self):
        a,m,_,_=fixture();m[0x3a63a60,8]=b'\x00\x01'
        j={};Snapshot(CODE,j).capture(a,lambda cpu,addr,n:m[addr,n])
        post=copy.deepcopy(a['cores']);post[3]['r0']=1
        j.update(post_cores=post,post_stop=a['stop'],rows_unchanged=False)
        r=audit_snapshot(j,'/offline/case/guest',CODE)
        self.assertEqual(r.get('activity'),'partial')
        self.assertFalse(r.get('response_or_rootcause_proven',True))
    def test_other_case_and_moving_rows_rejected(self):
        j=self.record()
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/different/case/guest',CODE)
        j['post_cores'][3]['r0']=1
        with self.assertRaises((ValueError,AssertionError)):audit_snapshot(j,'/offline/case/guest',CODE)
if __name__=='__main__':unittest.main()
