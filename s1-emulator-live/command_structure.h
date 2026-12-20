/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Complete bounded syntax + mode8 surface pairing preflight. No raster writes,
 * and no memory address in the streams is followed by this predicate.
 * This narrowly evidenced alternate profile is intentionally not a universal
 * DMP authorization. Resource headers/generations/mappings remain device checks. */
#ifndef S1_LIVE_COMMAND_STRUCTURE_H
#define S1_LIVE_COMMAND_STRUCTURE_H
static uint32_t s1_live_command_word(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static bool s1_live_command_reg(unsigned r, bool geometry)
{
    if (geometry) return (r>=0x40&&r<=0x48)||(r>=0x60&&r<=0x6a)||
        r==0x7b||r==0x7c||(r>=0x80&&r<=0x85);
    switch (r) {
    case 0x140:case 0x190:case 0x1c0:case 0x14d:case 0x143:case 0x153:
    case 0x144:case 0x154:case 0x1a2:case 0x1a3:case 0x184:case 0x187:
    case 0x188:case 0xa6:case 0x14e:case 0x156:case 0x1a7:case 0x11c:
    case 0x147:case 0x157:case 0x1a0:case 0x1a1:case 0x1b0:case 0x1b3:
    case 0x1aa:case 0x1a4:case 0x1a5:case 0x115:case 0xc0:case 0xc1:
    case 0x100:case 0x185:case 0xa0:case 0xa1:case 0xa2:case 0xa3:
    case 0xa4:case 0xa5:case 0x1a6:case 0x28:case 0x31:case 0x18:
        return true;
    default:return false;
    }
}
static bool s1_live_command_structure(const uint8_t *geo, size_t gn,
                                       const uint8_t *pix, size_t pn)
{
    uint32_t surfaces[512][5];
    unsigned jobs[2]={0,0};
    if (!gn||!pn||(gn&7)||(pn&7)||gn+pn>S1_LIVE_COMMAND_BYTES) return false;
    for(unsigned lane=0;lane<2;lane++) {
        const uint8_t *raw=lane?pix:geo;
        size_t n=lane?pn:gn, pos=0;
        uint32_t bank[512]={0};uint8_t known[512]={0};
        while(pos<n) {
            if(n-pos<4)return false;
            uint32_t head=s1_live_command_word(raw+pos);
            if (!head) {
                for(;pos<n;pos++)if(raw[pos])return false;
                break;
            }
            if ((head&0xfff00000)==0x40000000) {
                unsigned reg=head&65535, lanes=(head>>16)&15;
                if(n-pos<8||!lanes||!s1_live_command_reg(reg,lane==0))return false;
                uint32_t value=s1_live_command_word(raw+pos+4), mask=0;
                for(unsigned j=0;j<4;j++)if(lanes&(1u<<j))mask|=UINT32_C(255)<<(j*8);
                bank[reg]=(bank[reg]&~mask)|(value&mask);known[reg]|=lanes;
                pos+=8;
                if(reg==(lane?0x1a6:0x7c)) {
                    if(jobs[lane]==512||bank[reg]!=1)return false;
                    unsigned surface=lane?0xa0:0x80;
                    if(lane && (known[0x184]!=15||bank[0x184]!=8||jobs[1]>=jobs[0]))return false;
                    for(unsigned j=0;j<5;j++) {
                        if(known[surface+j]!=15)return false;
                        if(!lane)surfaces[jobs[0]][j]=bank[surface+j];
                        else if(surfaces[jobs[1]][j]!=bank[surface+j])return false;
                    }
                    jobs[lane]++;
                }
            } else {
                if(lane||head&65535)return false;
                unsigned words;
                switch(head>>24) {
                case 0x28:case 0x29:case 0x2a:case 0x2b:case 0x2c:words=3;break;
                case 0x30:words=5;break;
                case 0x31:words=7;break;
                case 0x32:case 0x33:words=9;break;
                default:return false;
                }
                if(n-pos<words*4)return false;
                pos+=words*4;
            }
        }
    }
    return jobs[0]&&jobs[0]==jobs[1];
}
#endif
