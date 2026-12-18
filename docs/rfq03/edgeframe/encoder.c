// Discrete 1 us observer of already conditioned logic. This is an
// executable interface requirement, with no physical hardware outputs.
#include "receiver.h"
#include <stdio.h>
#include <assert.h>
#include <string.h>

typedef struct { unsigned phase, elapsed; bool active, lost; } tx;

static bool wire_released(tx *q,bool permit,bool bias_good,bool heartbeat_recent) {
    if (!permit) {
        *q=(tx){0};
        return bias_good; // preserve an idle stuck-high indication
    }
    if (q->lost) return false;
    if (!bias_good || !heartbeat_recent) {
        if (q->active || q->elapsed>=50) q->lost=true;
        else q->elapsed++;
        return false;
    }
    q->active=true;
    bool bit=q->phase<350 || (q->phase>=550 && q->phase<1510);
    q->phase=(q->phase+1)%1710;
    return bit;
}

static void generate(void) {
    tx q={0};
    bool previous=false;
    printf("Vsend pull 0 PWL(0 3.3");
    for (int us=0;us<=2100;us++) {
        bool high=wire_released(&q,true,us>=50,us>=50);
        if(previous!=high) {
            printf(" %du %s %d.001u %s",100+us,previous?"0":"3.3",100+us,high?"0":"3.3");
            previous=high;
        }
    }
    puts(")");
}
static void run(unsigned delay,int kind,int when) {
    tx q={0};
    observer o=begin_observation(1);
    int trip=-1;
    for(int us=-2000;us<=8000;us++) {
        bool permit=us>=0;
        bool good=(us>=(int)delay);
        bool recent=good;
        if (us==when && kind==1) good=false;
        if (us==when && kind==2) recent=false;
        if (kind==3 && us<0) good=true;
        bool level=wire_released(&q,permit,good,recent);
        if(us%10)continue;
        // The first sampled transition occurs strictly after release.
        if(us==0)level=false;
        bool ok=observe(&o,(observation){1,us,true,permit,level});
        if(!ok){trip=us;break;}
        if(us>=2000)assert(current_evidence(&o,1,us));
    }
    if (kind==0){assert(trip==-1);return;}
    if (kind==3){assert(o.failed && trip==-2000);return;}
    assert(q.lost && trip>=when && trip<=when+1040);
}
int main(int argc,char **argv) {
    if(argc==2 && !strcmp(argv[1],"--deck")) {generate();return 0;}
    for(unsigned t=0;t<=50;t++)run(t,0,0);
    run(0,3,0);
    for(int t=2000;t<3710;t++){
        run(50,1,t);
        run(50,2,t);
    }
    tx q={0};
    for(int t=0;t<3000;t++)assert(!wire_released(&q,true,t>50,t>50));
    assert(q.lost);
    puts("51 launch delays accepted. Late launch and idle stuck high denied.");
    puts("3420 one-tick losses of U40 or conditioned heartbeat held through the request and detected.");
}
