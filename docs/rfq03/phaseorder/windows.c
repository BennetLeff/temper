/* Disposable host observer, built against each frozen timing format. */
#include "receiver.h"
#include <assert.h>
#include <stdio.h>

static const int old[6]={0,350,550,1510,1710,2060};
static const int span[6]={0,350,550,1180,1680,2030};
static const int order[6]={0,580,1070,1400,1600,2180};
static int up10(int n){return 10*((n+999)/1000);}

// Each edge is independently early or late. Shift every edge by 'common'
// without extending either the PERMIT deadline or the qualification limit.
static void times(int e[6],const int t[6],int start,int rate,int bits,int common,int extra){
    for(int i=0;i<6;i++){
        int delay=(bits>>i)&1 ? (i%2?50:180)+extra : 0;
        e[i]=up10(100*(start+delay+common)+rate*t[i]);
        if(!i && !e[i])e[i]=10;
        if(i)assert(e[i]>e[i-1]);
    }
}
static int expired(const int e[6],int permit,int until){
    observer o=begin_observation(17);
    int edge=0;
    for(int us=-2000;us<=until;us+=10){
        if(edge<6 && us>=e[edge])edge++;
        if(!observe(&o,(observation){17,us,true,us>=permit,(edge&1)!=0})){
            assert(o.failed && !current_evidence(&o,17,us));
            return us;
        }
        if(us>=2000){
            assert(current_evidence(&o,17,us) && current_evidence(&o,17,us+9));
            assert(!current_evidence(&o,17,us+10));
        }
    }
    return -1;
}
static int sweep(const int t[6],int common,int extra){
    int total=0,pass=0,e[6];
    for(int p=0;p<=50;p++)for(int q=0;q<=50;q++)
        for(int rate=99;rate<=101;rate++)for(int bits=0;bits<64;bits++){
            times(e,t,p+q,rate,bits,common,extra);
            int end=t==order && FORMAT>=609 ? e[5] : 2000;
            pass+=expired(e,p,end)==-1;
            total++;
        }
    assert(total==499392);
    return pass;
}
static void boundary(void){
    int e[6];
    int common=FORMAT==609?30:0;
    int extra=FORMAT==609?4:0;
    int max=FORMAT==609?2390:2360;
    times(e,order,100,101,63,common,extra);
    assert(e[5]==max && expired(e,50,max)==-1);
    e[5]=max+10;
    assert(expired(e,50,max+10)==max+10);
    e[5]=5000; // Held HIGH at admission. First absent edge must expire.
    assert(expired(e,50,max+10)==max+10);
    times(e,order,0,99,0,0,0);
    assert(e[5]==2160 && expired(e,0,2160)==-1);
    e[5]=2150;
    assert(expired(e,0,2160)==2150);
    e[0]=0;
    assert(expired(e,0,0)==0);
    times(e,order,100,101,63,30,4);
    assert(expired(e,51,2000)==50);
    if(FORMAT==609){
        times(e,order,100,101,63,30,4);
        assert(expired(e,50,e[5])==-1);
        times(e,order,100,101,16,31,4);
        assert(expired(e,50,2000)==1940); // fifth absolute gate
        times(e,order,100,101,63,81,4);
        assert(e[4]==1990 && expired(e,50,2000)!=-1);
    } else {
        assert(expired(e,50,e[5])==2370); // reduced deadline rejects a healthy stressed case
    }
    printf("First post-admission fall accepted through %d us; missing or one tick late expires at %d us.\n",max,max+10);
}
static void long_capture(void){
    observer o=begin_observation(87);
    unsigned wraps=0;
    const int end=100+65537*1600;
    for(int us=-2000;us<=end;us+=10){
        int x=(us-100)%1600;
        bool high=us>=100 && (x<580 || (x>=1070 && x<1400));
        unsigned before=o.edges;
        assert(observe(&o,(observation){87,us,true,us>=0,high}));
        if(us>=2280){
            assert(o.edges>=6 && o.edges<=9 && current_evidence(&o,87,us));
            wraps+=before==9 && o.edges==6;
        }
    }
    assert(wraps==65535);
    assert(!current_evidence(&o,87,end+10));
    assert(!observe(&o,(observation){87,end+20,true,true,true}));
    puts("65535 phase wraps preserved; stale capture and first omitted tick rejected.");
}
int main(void){
    if(FORMAT==479 || FORMAT==593){
        assert(!sweep(order,0,0) && !sweep(order,30,4));
        printf("U%d rejected the replacement in both 499392-case sweeps.\n",FORMAT);
        if(FORMAT==593){
            int e[6];
            times(e,span,100,101,63,0,0);
            assert(e[4]==1980);
            e[5]=5000;
            assert(expired(e,50,2400)==2400);
            times(e,span,100,101,63,30,4);
            assert(e[4]==2020 && expired(e,50,2000)!=-1);
            puts("U593 latest held HIGH expires at 2400 us; stressed last sampled rise can slip to 2020 us.");
        }
        return 0;
    }
    boundary();
    if(FORMAT==612){
        assert(sweep(order,0,0)==499392);
        puts("Tighter fall gate accepts all 499392 original-delay cases but rejects the stressed late fall.");
        return 0;
    }
    assert(FORMAT==609);
    assert(sweep(order,0,0)==499392 && sweep(order,30,4)==499392);
    assert(!sweep(old,0,0) && !sweep(span,0,0));
    puts("Replacement accepts 499392 original and 499392 stressed starts through the sixth edge. Both earlier formats rejected.");
    long_capture();
}
