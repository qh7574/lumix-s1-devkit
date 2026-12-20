"""One same-stop task293/command04 snapshot, version 1.

This module can only read through a caller-supplied callback. It cannot resume,
step, write RAM, send input or declare a complete baseline PASS. All addresses
and offsets are stock-specific; see the separately versioned static contract.
"""
import copy
import re

PROGRAM_SHA256='1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06'
SCAN=0x2e35e4
STOCK32=bytes.fromhex('264a014600201288d20601d441f2000001f13802702a02d840f4801070478039')
TASK=0x2a5f590
SLOT=0x2a60074
REGISTERS={*(f'r{i}' for i in range(13)),'sp','lr','pc','cpsr'}

class Unsupported(RuntimeError):
    """Raw evidence is valid but does not admit the fixed frame decoder."""

def require(value,message,kind=RuntimeError):
    if not value: raise kind(message)

def u32(value): return type(value) is int and 0<=value<=0xffffffff

def words(raw):
    return [int.from_bytes(raw[i:i+4],'little') for i in range(0,len(raw),4)]

class Snapshot:
    def __init__(self,stock_code,journal):
        require(not journal,'snapshot journal cannot be reset')
        self.stock_code=stock_code
        self.journal=journal
        self.used=False

    def capture(self,anchor,read,persist=lambda:None):
        require(not self.used,'one snapshot attempt already spent')
        self.used=True
        j=self.journal
        j.update(schema_version=1,scope='one stopped observation, not continuous wait, response or rootcause proof',
                 anchor=copy.deepcopy(anchor),status='attempted',reads=[],derived={},
                 requested_bytes=0,returned_bytes=0,complete_baseline_pass=False,
                 extra_steps=0,extra_breakpoints=0,terminal_after_snapshot=True)
        persist()
        try:
            match=re.fullmatch(r'T05(?:[^;]*;)*?thread:([0-9a-fA-F]+);(?:[^;]*;)*',anchor.get('stop',''))
            require(match is not None and not any(x in anchor['stop'] for x in ('watch:','rwatch:','awatch:')),
                    'actual scan breakpoint stop missing')
            cpu=int(match[1],16)-1
            require(type(anchor.get('cpu')) is int and cpu==anchor['cpu'] and cpu in (0,1,2),
                    'actual stopped CPU mismatch')
            rows=anchor.get('cores')
            require(isinstance(rows,list) and len(rows)==4 and all(isinstance(r,dict) and set(r)==REGISTERS and
                    all(u32(v) for v in r.values()) for r in rows),'four complete uint32 integer rows required')
            require(rows[cpu]['pc']==SCAN and rows[cpu]['cpsr']&0x3f==0x33,'actual scan PC/mode mismatch')
            require(anchor.get('program_sha256')==PROGRAM_SHA256 and self.stock_code==STOCK32,
                    'original program or source code identity mismatch')
            require(anchor.get('label')=='timezone-confirm-release' and isinstance(anchor.get('guest_root'),str),
                    'wrong diagnostic phase or missing guest scope')

            def exact(address,size):
                require(u32(address) and size>0 and address+size<=0x100000000,'read outside uint32')
                item=dict(order=len(j['reads'])+1,cpu=cpu,address=address,size=size,bytes='',returned_bytes=0,
                          missing_address=address,missing_bytes=size)
                j['reads'].append(item);j['requested_bytes']+=size;persist()
                try:
                    data=read(cpu,address,size)
                    require(isinstance(data,bytes),'read did not return bytes')
                    item.update(bytes=data.hex(),returned_bytes=len(data),missing_address=address+min(len(data),size),
                                missing_bytes=max(0,size-len(data)))
                    j['returned_bytes']+=len(data)
                    require(len(data)==size,'incomplete exact read; returned partial bytes retained')
                    return data
                except BaseException as error:
                    item['error']=repr(error)
                    raise
                finally: persist()

            require(exact(SCAN,32)==STOCK32,'stopped guest instruction identity mismatch')
            tick=words(exact(0x26d6e2c,4))[0]
            require(anchor.get('readiness_state',{}).get('tick')==tick,'same-stop tick mismatch')
            mask=exact(0x2918040,20)
            j['derived'].update(tick=tick,mask_words=words(mask),mask_word1_100=bool(words(mask)[1]&0x100))
            require(words(exact(SLOT,4))[0]==TASK,'task293 table slot identity mismatch')
            tables=words(exact(0x20040,24))
            j['derived'].update(current_tasks=tables[:3],selected_tasks=tables[3:])
            tb=exact(TASK,324)
            w=lambda off:int.from_bytes(tb[off:off+4],'little')
            identity={0:0x54485244,0xc0:293,0xd8:0x21c4b7,0xdc:0x8d,0xe0:0x5800,0xe4:0x3a5e748}
            require(all(w(off)==value for off,value in identity.items()),'original task293 TCB identity mismatch')
            d=j['derived'];f=w(8);start=w(0xc);end=w(0x10)
            d.update(task_address=TASK,saved_sp=f,native_state=w(0x30),wrapper_state=w(0xec),wait_reason=w(0x100),
                     context_flags=w(0x98),stack_start=start,stack_end=end)
            require(TASK not in tables[:3],'task293 is current; saved frame may be stale',Unsupported)
            require(all(w(off)==value for off,value in {0x30:3,0x34:0,0x38:0,0xec:4,0x100:1,0x6c:0x32fd25,0x120:0}.items())
                    and w(0x98)&0x8000,'unsupported native/wrapper generic-wait tuple',Unsupported)
            require(start==w(0xe4) and w(0x14)==w(0xe0) and end==start+w(0x14)-1 and end<=0xffffffff,
                    'native/wrapper stack bounds mismatch',Unsupported)
            require(f%8==0 and start<=f and f+8<=end+1,'saved frame outside original stack',Unsupported)
            def stack(address,size):
                require(start<=address and address+size-1<=end and u32(address),'frame/request range outside stack',Unsupported)
                return exact(address,size)
            tag,cpsr=words(stack(f,8));d.update(frame_tag=tag,saved_cpsr=cpsr)
            require(tag==0 and cpsr&0x3f==0x13,'unsupported noncooperative frame or saved mode',Unsupported)
            require(words(stack(f+0xcc,4))[0]==TASK,'saved r4 does not identify task293',Unsupported)
            lr=words(stack(f+0xec,4))[0];d['continuation_lr']=lr
            require(lr==0x574a13,'unsupported saved continuation',Unsupported)
            outer=words(stack(f+0x104,4))[0];d['generic_outer_lr']=outer
            require(outer==0x48ec79,'not original RPC generic-wait caller',Unsupported)
            c=words(stack(f+0xf8,4))[0];d['packet_address']=c
            require(c==f+0x140 and start<=c and c+488-1<=end,'RPC packet pointer/frame extent mismatch',Unsupported)
            caller=words(stack(f+0x13c,4))[0];d['rpc_caller_lr']=caller
            require(caller==0x48ee51,'not original command04 wrapper return',Unsupported)
            head=stack(c,56);hw=words(head)
            d.update(sender=hw[6],priority=hw[7],command=hw[8],handle=hw[10],output_pointer=hw[11])
            require((hw[0],hw[1],hw[4],hw[6],hw[7],hw[8])==(0x12000,0,1,293,0x8d,4),
                    'request header does not bind task293 command04',Unsupported)
            tail=stack(c+0xc0,8);status=int.from_bytes(tail[:2],'little');retained=words(tail)[1]
            d.update(status_raw=status,retained_pointer=retained)
            require(retained==c+0x10,'retained request pointer mismatch',Unsupported)
            higher=words(stack(c+0x1fc,4))[0];d['higher_caller']=higher
            require(higher in (0x2b23cd,0x6b3b77,0x6b3c05),'unknown original command04 caller',Unsupported)
            d['classification']=('active_command04_pending' if status==0xf11e else
                                 'active_command04_wait_status_zero' if status==0 else 'active_command04_wait_status_unclassified')
            j['status']='captured'
        except Unsupported as error:
            j.update(status='unsupported',error=repr(error))
        except Exception as error:
            j.update(status='partial',error=repr(error))
        except BaseException as error:
            j.update(status='partial',error=repr(error))
            raise
        finally: persist()
        return j
