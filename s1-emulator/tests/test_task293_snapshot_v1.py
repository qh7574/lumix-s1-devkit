"""Synthetic RAM only: catches stale-frame false binding and lost partial reads."""
import copy
import unittest
from task293_snapshot_v1 import Snapshot

CODE=bytes.fromhex('264a014600201288d20601d441f2000001f13802702a02d840f4801070478039')
SHA='1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06'
T=0x2a5f590; F=0x3a63a60; C=0x3a63ba0

def word(x): return x.to_bytes(4,'little')
def fixture():
    rows=[{**{f'r{i}':0 for i in range(13)},'sp':0x4000000,'lr':0,'pc':0x21eb2a,'cpsr':0x33} for _ in range(4)]
    rows[0]['pc']=0x2e35e4
    anchor=dict(cpu=0,stop='T05thread:01;',cores=rows,program_sha256=SHA,guest_root='/offline/case/guest',label='timezone-confirm-release',readiness_state={'tick':100})
    t=bytearray(324)
    fields={0:0x54485244,8:F,0xc:0x3a5e748,0x10:0x3a63f47,0x14:0x5800,0x30:3,0x34:0,0x38:0,0x6c:0x32fd25,0x98:0x8003,0xc0:293,0xd8:0x21c4b7,0xdc:0x8d,0xe0:0x5800,0xe4:0x3a5e748,0xec:4,0x100:1,0x120:0}
    for off,value in fields.items(): t[off:off+4]=word(value)
    head=bytearray(56)
    for off,value in {0:0x12000,4:0,16:1,24:293,28:0x8d,32:4,40:0xb5285c98,44:0x3a63da0,48:0x4000000,52:0}.items():head[off:off+4]=word(value)
    memory={(0x2e35e4,32):CODE,(0x26d6e2c,4):word(100),(0x2918040,20):word(0)+word(0x100)+bytes(12),(0x2a60074,4):word(T),(0x20040,24):word(1)+word(2)+word(3)+word(4)+word(5)+word(6),(T,324):bytes(t),(F,8):word(0)+word(0x20000113),(F+0xcc,4):word(T),(F+0xec,4):word(0x574a13),(F+0x104,4):word(0x48ec79),(F+0xf8,4):word(C),(F+0x13c,4):word(0x48ee51),(C,56):bytes(head),(C+0xc0,8):word(0xf11e)+word(C+0x10),(C+0x1fc,4):word(0x6b3b77)}
    calls=[]
    def read(cpu,address,size):
        calls.append((cpu,address,size))
        if cpu!=0:raise AssertionError('wrong actual CPU')
        return memory[address,size]
    return anchor,memory,read,calls

class SnapshotTests(unittest.TestCase):
    def observe(self,change=None):
        a,m,read,calls=fixture()
        if change: change(a,m)
        j={}; p=Snapshot(CODE,j); result=p.capture(a,read)
        return result,calls,p,a,read
    def test_active_pending_requires_task_frame_packet_and_known_caller(self):
        r,c,*_=self.observe()
        self.assertEqual(r.get('status'),'captured')
        self.assertEqual(r.get('derived',{}).get('classification'),'active_command04_pending')
        self.assertEqual(r.get('derived',{}).get('higher_caller'),0x6b3b77)
        self.assertEqual(r.get('requested_bytes'),504)
        self.assertEqual(sum(n for cpu,a,n in c),504)
        self.assertTrue(all(cpu==0 for cpu,a,n in c))
    def test_native_other_state_does_not_follow_stale_stack(self):
        def changed(a,m):
            b=bytearray(m[T,324]);b[0x30:0x34]=word(0);m[T,324]=bytes(b)
        r,c,*_=self.observe(changed)
        self.assertEqual(r.get('status'),'unsupported')
        self.assertFalse(any(a==F for cpu,a,n in c))
    def test_current_table_task_rejects_even_when_old_saved_frame_looks_valid(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((0x20040,24),word(T)+bytes(20)))
        self.assertEqual(r.get('status'),'unsupported')
        self.assertFalse(any(a==F for cpu,a,n in c))
    def test_noncooperative_tag_does_not_read_cooperative_registers(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((F,8),word(1)+word(0x13)))
        self.assertEqual(r.get('status'),'unsupported')
        self.assertFalse(any(a==F+0xcc for cpu,a,n in c))
    def test_partial_read_keeps_returned_bytes_and_exact_missing_range(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((F,8),b'\x00\x01'))
        self.assertEqual(r.get('status'),'partial')
        last=r.get('reads',[{}])[-1]
        self.assertEqual(last.get('bytes'),'0001')
        self.assertEqual(last.get('missing_address'),F+2)
        self.assertEqual(last.get('missing_bytes'),6)
        self.assertEqual(c[-1],(0,F,8))
    def test_mismatched_stop_cpu_never_reads_guest(self):
        r,c,*_=self.observe(lambda a,m:a.update(stop='T05thread:03;'))
        self.assertEqual(r.get('status'),'partial');self.assertEqual(c,[])
    def test_bad_code_never_follows_task_slot(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((0x2e35e4,32),bytes(32)))
        self.assertEqual(r.get('status'),'partial');self.assertEqual(len(c),1)
    def test_frame_outside_stack_is_not_followed(self):
        def changed(a,m):
            b=bytearray(m[T,324]);b[8:12]=word(0x3a63f48);m[T,324]=bytes(b)
        r,c,*_=self.observe(changed)
        self.assertEqual(r.get('status'),'unsupported');self.assertEqual(c[-1],(0,T,324))
    def test_wrong_saved_r6_does_not_read_a_different_packet(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((F+0xf8,4),word(C+8)))
        self.assertEqual(r.get('status'),'unsupported');self.assertFalse(any(a==C for cpu,a,n in c))
    def test_request_tail_is_not_replaced_by_old_status_zero(self):
        r,c,*_=self.observe(lambda a,m:m.__setitem__((C+0xc0,8),word(0)+word(C+0x10)))
        self.assertEqual(r.get('status'),'captured')
        self.assertEqual(r.get('derived',{}).get('classification'),'active_command04_wait_status_zero')
        self.assertFalse(r.get('complete_baseline_pass',True))
    def test_second_attempt_does_not_reset_or_read_again(self):
        r,c,p,a,read=self.observe();before=len(c)
        with self.assertRaises(RuntimeError):p.capture(a,read)
        self.assertEqual(len(c),before)
    def test_wrong_sender_cannot_become_task293_activity(self):
        def changed(a,m):
            b=bytearray(m[C,56]);b[24:28]=word(292);m[C,56]=bytes(b)
        r,c,*_=self.observe(changed)
        self.assertEqual(r.get('status'),'unsupported')
        self.assertNotEqual(r.get('derived',{}).get('classification'),'active_command04_pending')

if __name__=='__main__':unittest.main()
