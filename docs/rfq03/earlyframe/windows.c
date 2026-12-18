/* Disposable host observer, built against each frozen timing format. */
#include "receiver.h"
#include <assert.h>
#include <stdio.h>

static const int old[6]={0,350,550,1510,1710,2060};
static const int span[6]={0,350,550,1180,1680,2030};
static const int prior[6]={0,580,1070,1400,1600,2180};
static const int order[6]={0,600,1010,1340,1540,2140};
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
            int end=t==order && FORMAT>=622 ? e[5] : 2000;
            pass+=expired(e,p,end)==-1;
            total++;
        }
    assert(total==499392);
    return pass;
}
static void boundary(void){
    int e[6];
    int common=FORMAT==622?30:0;
    int extra=FORMAT==622?4:0;
    int max=FORMAT==622?2350:2320;
    times(e,order,100,101,63,common,extra);
    assert(e[5]==max && expired(e,50,max)==-1);
    if(FORMAT==622){
        // Latest fifth rise. Treat post-disturbance recovery as a digital
        // transition here, without assuming an analog threshold or delay.
        assert(e[4]==1870);
        for(int delay=0;delay<=11;delay++){
            e[5]=up10(100*(e[4]+72+48+delay));
            int at=expired(e,50,2000);
            assert(delay<=10 ? at==e[5] : at==-1);
            assert(expired(e,50,2010)==e[5]);
        }
        puts("Recovery sampled at 1990 or 2000 prevents admission. At 2010 the earlier admission survives until that sample.");
    }
    e[5]=max+10;
    assert(expired(e,50,max+10)==max+10);
    e[5]=5000; // Held HIGH at admission. First absent edge must expire.
    assert(expired(e,50,max+10)==max+10);
    times(e,order,0,99,0,0,0);
    assert(e[5]==2120 && expired(e,0,2120)==-1);
    e[5]=2110;
    assert(expired(e,0,2120)==2110);
    e[0]=0;
    assert(expired(e,0,0)==0);
    times(e,order,100,101,63,30,4);
    assert(expired(e,51,2000)==50);
    if(FORMAT==622){
        times(e,order,100,101,63,30,4);
        assert(expired(e,50,e[5])==-1);
        times(e,order,100,101,16,31,4);
        assert(expired(e,50,2000)==1880); // fifth absolute gate
        times(e,order,100,101,63,141,4);
        assert(e[4]==1990 && expired(e,50,2000)!=-1);
    } else {
        assert(expired(e,50,e[5])==2330); // reduced deadline rejects a healthy stressed case
    }
    printf("First post-admission fall accepted through %d us; missing or one tick late expires at %d us.\n",max,max+10);
}
static void long_capture(void){
    observer o=begin_observation(87);
    unsigned wraps=0;
    const int end=100+65537*1540;
    for(int us=-2000;us<=end;us+=10){
        int x=(us-100)%1540;
        bool high=us>=100 && (x<600 || (x>=1010 && x<1340));
        unsigned before=o.edges;
        assert(observe(&o,(observation){87,us,true,us>=0,high}));
        if(us>=2240){
            assert(o.edges>=6 && o.edges<=9 && current_evidence(&o,87,us));
            wraps+=before==9 && o.edges==6;
        }
    }
    assert(wraps==65535);
    assert(!current_evidence(&o,87,end+10));
    assert(!observe(&o,(observation){87,end+20,true,true,true}));
    puts("65535 phase wraps preserved; stale capture and first omitted tick rejected.");
}
// Count admission separately from survival through the next fall.
static void cross(const int *other,int common,int extra){
    int admitted=0,six=0,e[6];
    for(int start=0;start<=100;start++){
        // After the PERMIT checks only total launch delay affects edge times.
        // Use one legal split and weight by the number of equivalent splits.
        int p=start<=50?start:50;
        int weight=start<=50?start+1:101-start;
        for(int rate=99;rate<=101;rate++)for(int bits=0;bits<64;bits++){
            times(e,other,start,rate,bits,common,extra);
            if(expired(e,p,2000)==-1){
                admitted+=weight;
                if(expired(e,p,e[5])==-1)six+=weight;
            }
        }
    }
    assert(six>0 && six<=admitted && admitted<499392);
    printf("U%d receiving U%d with %d us common: %d admissions, %d through sixth edge of 499392.\n",FORMAT,FORMAT==612?622:612,common,admitted,six);
}
static void mismatch_train(void){
    const int *other=FORMAT==612?order:prior;
    int period=other[4];
    observer o=begin_observation(17);
    for(int us=-2000;us<=100+1024*period;us+=10){
        int t=(us-100)%period;
        // An extra 20 us on the second rise is inside both electrical bounds.
        bool high=us>=100 && (t<other[1] || (t>=other[2]+20 && t<other[3]));
        assert(observe(&o,(observation){17,us,true,us>=50,high}));
        if(us>=2000)assert(current_evidence(&o,17,us));
    }
    printf("U%d also admits 1024 periods of the other long-first format.\n",FORMAT);
}
int main(void){
    if(FORMAT==479 || FORMAT==593){
        assert(!sweep(order,0,0) && !sweep(order,30,4));
        printf("U%d rejected the replacement in both 499392-case sweeps.\n",FORMAT);
        return 0;
    }
    if(FORMAT==612 || FORMAT==622){
        const int *other=FORMAT==612?order:prior;
        cross(other,0,0);
        cross(other,30,4);
        mismatch_train();
        if(FORMAT==612)return 0;
    }
    boundary();
    if(FORMAT==624){
        assert(sweep(order,0,0)==499392);
        puts("Tighter fall gate accepts all 499392 original-delay cases but rejects the stressed late fall.");
        return 0;
    }
    assert(FORMAT==622);
    assert(sweep(order,0,0)==499392 && sweep(order,30,4)==499392);
    assert(!sweep(old,0,0) && !sweep(span,0,0));
    puts("Replacement accepts 499392 original and 499392 stressed starts through the sixth edge. U479 and U593 rejected.");
    long_capture();
}
