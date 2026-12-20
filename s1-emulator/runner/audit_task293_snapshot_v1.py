"""Independent raw-byte audit for v1 task293 snapshot; no guest I/O or replay."""
import re

class _Terminal(Exception):
    def __init__(self,result):self.result=result

def audit_snapshot(j,expected_guest_root,stock_code):
    a=j['anchor'];d=j['derived'];reads=j['reads']
    assert a['guest_root']==expected_guest_root
    assert a['program_sha256']=='1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06'
    assert j['complete_baseline_pass'] is False and j['extra_steps']==j['extra_breakpoints']==0
    assert j['terminal_after_snapshot'] is True
    if j['status']=='partial' and any(j.get(k) for k in ('anchor_read_error','post_read_error')):
        assert j.get('error') and j.get('terminal_reason')
        assert sum(x['size'] for x in reads)==j['requested_bytes']
        assert sum(len(bytes.fromhex(x['bytes'])) for x in reads)==j['returned_bytes']
        return dict(activity='partial',anchor_read_error=j.get('anchor_read_error'),post_read_error=j.get('post_read_error'),response_or_rootcause_proven=False)
    match=re.fullmatch(r'T05(?:[^;]*;)*?thread:([0-9a-fA-F]+);(?:[^;]*;)*',a['stop'])
    assert match and int(match[1],16)-1==a['cpu'] and a['cpu'] in (0,1,2)
    same=j['post_cores']==a['cores'] and j['post_stop']==a['stop']
    assert j['rows_unchanged']==same
    regs={*(f'r{i}' for i in range(13)),'sp','lr','pc','cpsr'}
    assert len(a['cores'])==4 and all(set(r)==regs for r in a['cores'])
    assert a['cores'][a['cpu']]['pc']==0x2e35e4 and a['cores'][a['cpu']]['cpsr']&0x3f==0x33
    assert sum(x['size'] for x in reads)==j['requested_bytes']
    assert sum(len(bytes.fromhex(x['bytes'])) for x in reads)==j['returned_bytes']
    for i,x in enumerate(reads,1):
        raw=bytes.fromhex(x['bytes']);assert x['order']==i and x['cpu']==a['cpu']
        assert x['returned_bytes']==len(raw) and x['missing_bytes']==max(0,x['size']-len(raw))
        assert x['missing_address']==x['address']+min(len(raw),x['size'])
    if j['status']=='partial':
        assert j.get('error') and reads and (reads[-1].get('error') or j.get('terminal_reason'))
        # Partial never yields an active/wait claim, including honest moved rows.
        return dict(activity='partial',bytes_returned=j['returned_bytes'],rows_unchanged=same,response_or_rootcause_proven=False)
    assert same
    cursor=0
    def unsupported(reason):
        assert j['status']=='unsupported' and j.get('error') and cursor==len(reads)
        assert 'classification' not in d
        raise _Terminal(dict(activity='unsupported',reason=reason,bytes_returned=j['returned_bytes'],response_or_rootcause_proven=False))
    def gate(condition,reason):
        if not condition:unsupported(reason)
    def get(address,size):
        nonlocal cursor
        assert cursor<len(reads),'missing required raw extent'
        x=reads[cursor];cursor+=1
        assert (x['address'],x['size'])==(address,size) and not x.get('error')
        raw=bytes.fromhex(x['bytes']);assert len(raw)==size
        return raw
    def word(raw,off=0):return int.from_bytes(raw[off:off+4],'little')
    try:
        assert get(0x2e35e4,32)==stock_code==bytes.fromhex('264a014600201288d20601d441f2000001f13802702a02d840f4801070478039')
        tick=word(get(0x26d6e2c,4));assert tick==a['readiness_state']['tick']==d['tick']
        mask=get(0x2918040,20);assert [word(mask,i) for i in range(0,20,4)]==d['mask_words']
        assert word(get(0x2a60074,4))==0x2a5f590
        tables=get(0x20040,24);current=[word(tables,i) for i in (0,4,8)]
        assert current==d['current_tasks'] and [word(tables,i) for i in (12,16,20)]==d['selected_tasks']
        tb=get(0x2a5f590,324);w=lambda off:word(tb,off)
        assert all(w(o)==v for o,v in {0:0x54485244,0xc0:293,0xd8:0x21c4b7,0xdc:141,0xe0:0x5800,0xe4:0x3a5e748}.items())
        f=w(8);start=w(0xc);end=w(0x10)
        assert d['saved_sp']==f and d['native_state']==w(0x30) and d['wrapper_state']==w(0xec) and d['wait_reason']==w(0x100)
        gate(0x2a5f590 not in current,'task currently running; saved context stale')
        gate(all(w(o)==v for o,v in {0x30:3,0x34:0,0x38:0,0xec:4,0x100:1,0x6c:0x32fd25,0x120:0}.items()) and bool(w(0x98)&0x8000),'other native/wrapper wait')
        gate(start==0x3a5e748 and end==0x3a63f47 and w(0x14)==0x5800,'invalid stack bounds')
        gate(f%8==0 and start<=f and f+7<=end,'saved frame outside stack')
        def stack(address,size):
            gate(start<=address and address+size-1<=end,'fixed frame extent outside stack')
            return get(address,size)
        header=stack(f,8);tag=word(header);cpsr=word(header,4)
        assert d['frame_tag']==tag and d['saved_cpsr']==cpsr
        gate(tag==0 and cpsr&0x3f==0x13,'noncooperative frame')
        gate(word(stack(f+0xcc,4))==0x2a5f590,'saved r4 mismatch')
        lr=word(stack(f+0xec,4));assert lr==d['continuation_lr']
        gate(lr==0x574a13,'other saved continuation')
        outer=word(stack(f+0x104,4));assert outer==d['generic_outer_lr']
        gate(outer==0x48ec79,'other generic wait caller')
        c=word(stack(f+0xf8,4));assert c==d['packet_address']
        gate(c==f+0x140 and c+487<=end,'saved request pointer mismatch')
        caller=word(stack(f+0x13c,4));assert caller==d['rpc_caller_lr']
        gate(caller==0x48ee51,'other RPC wrapper')
        h=stack(c,56)
        gate(tuple(word(h,o) for o in (0,4,16,24,28,32))==(0x12000,0,1,293,141,4),'other request header')
        tail=stack(c+0xc0,8);status=int.from_bytes(tail[:2],'little')
        assert word(tail,4)==d['retained_pointer'] and status==d['status_raw']
        gate(word(tail,4)==c+16,'retained request pointer mismatch')
        higher=word(stack(c+0x1fc,4));assert higher==d['higher_caller']
        gate(higher in (0x2b23cd,0x6b3b77,0x6b3c05),'unknown command04 caller')
        assert cursor==len(reads) and j['status']=='captured'
        activity='active_command04_pending' if status==0xf11e else 'active_command04_wait_status_zero' if status==0 else 'active_command04_wait_status_unclassified'
        assert activity==d['classification'] and d['sender']==293 and d['command']==4
        return dict(activity=activity,packet_address=c,saved_sp=f,higher_caller=higher,status_raw=status,
                    mask_words=d['mask_words'],bytes_returned=j['returned_bytes'],response_or_rootcause_proven=False)
    except _Terminal as terminal:return terminal.result
