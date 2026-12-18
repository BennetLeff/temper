#include "receiver.h"
#include <assert.h>
#include <stdio.h>

// Contiguous, deterministic host samples. All offsets relative to command.
static inline observation sample(int us, int permit, bool level) {
    return (observation){17, us, true, us>=permit, level};
}
static inline void times(int *e,const int *offset,int n,int launch,int rate,int bits,int stress) {
    for(int i=0;i<n;i++) {
        int delay=(bits>>i)&1 ? (i%2?50:180)+4*stress : 0;
        int t100=100*(launch+delay+30*stress)+rate*offset[i];
        e[i]=10*((t100+999)/1000);
        if(!i && !e[i])e[i]=10;
        if(i)assert(e[i]>e[i-1]);
    }
}
