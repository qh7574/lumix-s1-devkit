/* Offline command-lease controls: no QEMU, no Guest memory. */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include "command_lease.h"
#define TRACE(...) ((void)0)
#define g_autofree
#define g_malloc malloc
static uint32_t ldl_le_p(const void *v) { const uint8_t *p=v; return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24; }
static void put(uint8_t *p,uint32_t v) { for(unsigned i=0;i<4;i++)p[i]=v>>(8*i); }
static struct CPU {int cpu_index;} cpu={2};
static struct CPU *current_cpu = &cpu;
typedef struct {
    S1LiveCommandLease live_commands;
    void *high,*low;
    struct {bool poisoned;} objects;
    struct {uint64_t pairs; bool fault,locked; unsigned fresh[2]; struct {unsigned dmp_ready,pending;} core;} pair;
    uint32_t dma[2],len[2],pa[2]; uint8_t g_submit[16];
} S1GPU;
static S1GPU d;
static int mutate;
static uint8_t fixture[S1_LIVE_COMMAND_BYTES];
static bool s1_gpu_objects_arm_regs(void *c,uint32_t regs[16],bool *thumb) {
    (void)c; memset(regs,0,16*sizeof *regs); *thumb=true;
    regs[4]=d.live_commands.packet;regs[0]=regs[5]=d.live_commands.descriptor;
    regs[14]=mutate==6?0:0x3cf781;return true;
}
static bool s1_live_input_ram_read(void *c,void *h,void *l,uint32_t a,void *dst,size_t n,bool code) {
    (void)c;(void)h;(void)l;(void)code;
    S1LiveCommandLease *s=&d.live_commands;
    const void *src=NULL;
    static const uint8_t code_bytes[16]={0x70,0xb5,0x0d,0x46,0x04,0x46,0xf5,0xf7,0xb0,0xff,0x96,0xf7,0x53,0xfa,0x41,0xf2};
    if(a==0x3d2f4e && n==16 && code)src=code_bytes;
    if(a==0x026e963c && n==16)src=s->g;
    for(unsigned i=0;i<2;i++)if(a==d.pa[i]&&n==d.len[i])
        src=s->payload+(i?s->lane[0].bytes:0);
    if(a==s->packet && n==8)src=s->header;
    if(a==s->packet+0x24 && n==8)src=s->link;
    if(a==s->descriptor && n==64)src=s->desc;
    if(a==s->producer && n==96)src=s->prod;
    if(!src)return false;
    memcpy(dst,src,n);
    if((mutate==1 && a==s->packet)||(mutate==2&&a==s->descriptor)||
       (mutate==3&&a==s->producer)||(mutate==7&&code)) ((uint8_t*)dst)[0]^=1;
    return true;
}
static bool gpu_ram(S1GPU *p,uint64_t a,uint64_t n,bool high) {
    (void)p;return high&&n&&a>=0x82000000ULL&&a+n<=0x96100000ULL&&mutate!=5;
}
static bool gpu_read_ram(uint32_t a,void *dst,size_t n) {
    S1LiveCommandLease *l=&d.live_commands;
    for(unsigned i=0;i<2;i++)if(a==d.pa[i]&&n==d.len[i]){
        memcpy(dst,l->payload+(i?l->lane[0].bytes:0),n);
        if(mutate==4)((uint8_t*)dst)[0]^=1;
        return true;
    }
    return false;
}
#include "command_lease_impl.h"
static void init(void) {
    memset(&d,0,sizeof d);mutate=0;
    S1LiveCommandLease *l=&d.live_commands;
    l->valid=true;l->epoch=7;l->consumed=6;l->pair=20;d.pair.pairs=19;
    memcpy(l->payload,fixture,704+2944);
    put(l->header,1);put(l->header+4,10);
    put(l->g+4,0x08cbe800);put(l->g+8,0x88cbe800);put(l->g+12,0x01700000);
    memcpy(d.g_submit,l->g,16);
    l->packet=0x3000000;l->descriptor=l->packet+0x30;l->producer=0x5c67460;
    l->lane[0]=(S1LiveCommandSpan){0x9b64800,0x89b64800,0x6650,0x6700,0x9b7e140,704};
    l->lane[1]=(S1LiveCommandSpan){0x9be4800,0x89be4800,0x54e0,0x57c0,0x9bf9b80,2944};
    d.pair.locked=true;d.pair.fresh[0]=d.pair.fresh[1]=3;d.pair.core.dmp_ready=1;
    put(l->link+4,l->producer);
    s1_live_input_ram_read(current_cpu,NULL,NULL,0x3d2f4e,l->code,16,true);
    put(l->prod+4,0x20000);put(l->prod+44,0x100);put(l->prod+48,0x10000);
    for(unsigned i=0;i<2;i++){
        uint8_t *p=l->prod+(i?0x30:4);S1LiveCommandSpan *s=l->lane+i;
        put(p+4,s->base);put(p+8,s->va);put(p+12,s->cursor);put(p+16,s->end);
        put(p+20,s->end);put(p+24,s->end);put(p+28,s->end-1);
        put(p+32,0x4000);put(p+36,0x4000);
        put(l->desc+i*8,s->dma);put(l->desc+i*8+4,s->bytes/4);
        d.dma[i]=s->dma;d.len[i]=s->bytes;d.pa[i]=s->va+s->dma-s->base;
    }
}
#define MUST(x) do{if(!(x)){fprintf(stderr,"failed line %d\n",__LINE__);return 1;}}while(0)
int main(int argc,char **argv) {
    if(argc!=3)return 2;
    for(unsigned i=0;i<2;i++) {
        FILE *f=fopen(argv[i+1],"rb");size_t n=i?2944:704;
        if(!f||fread(fixture+(i?704:0),1,n,f)!=n)return 2;
        fclose(f);
    }
    init();S1LiveCommandLease *l=&d.live_commands;
    MUST(s1_live_command_structure(fixture,704,fixture+704,2944));
    MUST(!s1_live_command_structure(fixture,700,fixture+704,2944));
    MUST(!s1_live_command_structure(fixture,704,fixture+704,2940));
    uint8_t bad_structure[3648];
    memcpy(bad_structure,fixture,sizeof bad_structure);bad_structure[0]=0xff;
    MUST(!s1_live_command_structure(bad_structure,704,bad_structure+704,2944));
    /* Change the mode register byte upload 8 -> 7. Same bounds, syntactically
     * valid stream, but not the evidenced mode8 semantic profile. */
    bool changed=false;
    memcpy(bad_structure,fixture,sizeof bad_structure);
    for(size_t pos=704;pos+8<=sizeof bad_structure;pos+=8) {
        if((ldl_le_p(fixture+pos)&0xffff)==0x184 &&
           ((ldl_le_p(fixture+pos)>>16)&15)==1) {
            bad_structure[pos+4]=7;changed=true;
        }
    }
    MUST(changed);MUST(!s1_live_command_structure(bad_structure,704,bad_structure+704,2944));
    MUST(s1_live_command_bounds(0x8cbe800,0x88cbe800,0x1700000,l->lane));
    for(unsigned i=0;i<2;i++) {
        S1LiveCommandSpan bad[2];memcpy(bad,l->lane,sizeof bad);bad[i].dma=0xfffffff8;
        MUST(!s1_live_command_bounds(0x8cbe800,0x88cbe800,0x1700000,bad));
        memcpy(bad,l->lane,sizeof bad);bad[i].end++;MUST(!s1_live_command_bounds(0x8cbe800,0x88cbe800,0x1700000,bad));
        memcpy(bad,l->lane,sizeof bad);bad[i].bytes=131080;MUST(!s1_live_command_bounds(0x8cbe800,0x88cbe800,0x1700000,bad));
        memcpy(bad,l->lane,sizeof bad);bad[i].va-=0x80000000;MUST(!s1_live_command_bounds(0x8cbe800,0x88cbe800,0x1700000,bad));
    }
    MUST(s1_live_command_claim(&d,l->prod));MUST(l->active);
    MUST(!s1_live_command_claim(&d,l->prod));MUST(!l->active);
    for(int i=1;i<=5;i++){init();mutate=i;MUST(!s1_live_command_claim(&d,l->prod));MUST(!l->active);}
    init();l->consumed=l->epoch;MUST(!s1_live_command_claim(&d,l->prod));
    init();d.objects.poisoned=true;MUST(!s1_live_command_claim(&d,l->prod));
    init();d.pair.fresh[1]=0;MUST(!s1_live_command_claim(&d,l->prod));
    init();put(l->prod+44,0);MUST(!s1_live_command_claim(&d,l->prod));
    init();l->pair--;MUST(!s1_live_command_claim(&d,l->prod));
    init();s1_live_command_capture(&d);MUST(l->valid);MUST(l->epoch==8);
    MUST(s1_live_command_claim(&d,l->prod));
    init();mutate=6;s1_live_command_capture(&d);MUST(!l->valid);
    init();mutate=7;s1_live_command_capture(&d);MUST(!l->valid);
    init();put(l->header+4,1);s1_live_command_capture(&d);MUST(!l->valid);
    init();put(l->link+4,0x5c67464);s1_live_command_capture(&d);MUST(!l->valid);
    init();l->lane[0].end++;put(l->prod+20,l->lane[0].end);
    s1_live_command_capture(&d);MUST(!l->valid);
    puts("command lease bounds, mutation, generation reuse and context controls PASS");
    return 0;
}
