#include "timing.h"
static const int cycle[]={0,330,530,960,1460,2060};
static int expires(const int *e,int permit,int end) {
    observer o=begin_observation(17);
    int edge=0;
    for(int t=-2000;t<=end;t+=10) {
        if(edge<6 && t==e[edge])edge++;
        if(!observe(&o,sample(t,permit,edge%2))){
            assert(o.failed && !current_evidence(&o,17,t));
            return t;
        }
        if(t>=2000) {
            assert(current_evidence(&o,17,t) && current_evidence(&o,17,t+9));
            assert(!current_evidence(&o,17,t+10));
        }
    }
    return -1;
}
static int sweep(const int *tx,int stress,bool matched) {
    int e[6],total=0,pass=0;
    for(int s=0;s<=100;s++)for(int r=99;r<=101;r++)for(int b=0;b<64;b++) {
        times(e,tx,6,s,r,b,stress);
        int weight=s<=50?s+1:101-s;
        if(expires(e,s<50?s:50,matched?e[5]:2000)==-1)pass+=weight;
        total+=weight;
    }
    assert(total==499392);
    return pass;
}
static bool counted(observer *o,observation s,bool coherent,unsigned count) {
    // Saturate at two, never wrap. Count all changes since previous tick.
    if(!coherent || count!=(unsigned)(s.high!=o->high))return frame_error(o);
    return observe(o,s);
}
static void cells(void) {
    unsigned invalid=0;
    for(int initial=0;initial<=1;initial++){
        observer ref=begin_observation(17);
        for(int t=-2000;t<260;t+=10)
            assert(observe(&ref,sample(t,0,initial && t>=100)));
        for(int bits=0;bits<1024;bits++) {
            int prev=initial,n=0;
            for(int i=0;i<10;i++) {
                int level=(bits>>i)&1;
                n+=prev!=level;
                prev=level;
            }
            observer o=ref,plain=ref;
            observation v=sample(260,0,prev);
            bool base=observe(&plain,v);
            bool ok=counted(&o,v,true,n>1?2:n);
            assert(ok==(n<2 && base));
            if(n>1){assert(o.failed);invalid++;}
        }
        for(unsigned n=0;n<=2;n++)for(int level=0;level<2;level++) {
            observer o=ref;
            observation v=sample(260,0,level);
            assert(!counted(&o,v,false,n) && o.failed);
            if(n!=(unsigned)(initial!=level)){
                o=ref;
                assert(!counted(&o,v,true,n) && o.failed);
            }
        }
    }
    assert(invalid==2026);
    puts("2048 cells checked. All 2026 multiple-transition cells and incoherent counts denied.");
}
static void alias(void) {
    const int rise[]={21,1,144,1,1,144,144,101,1,1,1,144};
    const int fall[]={48,1,1,48,1,1,1,48,48,48,1,1};
    const int expected[]={30,360,610,960,1510,2160};
    int edges[24];
    for(int i=0;i<12;i++){
        assert(within(rise[i],0,180) && within(fall[i],0,50));
        edges[2*i]=200*i+8+rise[i];
        edges[2*i+1]=200*i+158+fall[i];
    }
    for(int i=0;i<24;i++)assert(edges[i]<(i==23?2400+edges[0]:edges[i+1]));
    observer regular=begin_observation(17), guard=regular, exact=regular;
    int changes=0,events=0,failed=-1;
    for(int t=-2000;t<1024*2400;t+=10) {
        unsigned n=0;
        while(t>=edges[events%24]+2400*(events/24)){events++;n++;}
        observation s=sample(t,0,events%2);
        if(regular.high!=s.high){
            assert(t==expected[changes%6]+2400*(changes/6));
            changes++;
        }
        assert(observe(&regular,s));
        if(failed<0 && !counted(&guard,s,true,n>1?2:n))failed=t;
        unsigned clean=0;
        if(t>=0)for(int i=0;i<6;i++)clean+=t%2400==expected[i];
        assert(counted(&exact,s,true,clean));
        if(t>=2000)assert(current_evidence(&regular,17,t) && current_evidence(&exact,17,t));
    }
    assert(events==24*1024 && changes==6*1024 && failed==210 && guard.failed);
    puts("200 us source admitted for 1024 sampled blocks. Extra changes rejected at 210 us. Exact imitation still passes.");
}
static void boundary(void) {
    int e[6];
    times(e,cycle,6,100,101,63,1);
    assert(e[4]==1790 && e[5]==2270 && expires(e,50,2270)==-1 && expires(e,51,2000)==50);
    e[5]=5000;
    assert(expires(e,50,2280)==2280);
    e[5]=2000;assert(expires(e,50,2000)==2000);
    e[5]=2010;assert(expires(e,50,2010)==2010);
    times(e,cycle,6,0,99,0,0);
    assert(e[5]==2040 && expires(e,0,2040)==-1);
    e[5]=2030;assert(expires(e,0,2040)==2030);
    e[0]=0;assert(expires(e,0,0)==0);
    // Extend common flight delay by 1 us then 2 us with one late edge.
    times(e,cycle,6,101,101,4,1);
    assert(e[2]==860 && expires(e,50,2000)==860);
    times(e,cycle,6,102,101,16,1);
    assert(e[4]==1800 && expires(e,50,2000)==1800);
    puts("Recovery at 2000 denies admission. Missing fall expires at 2280 us. Late rises rejected at 860 and 1800 us.");
}
static void wraps(void) {
    observer o=begin_observation(17);
    int wraps=0;
    const int end=100+65536*2390;
    for(int t=-2000;t<=end;t+=10) {
        int x=(t-100)%2390;
        bool high=t>=100 && (x<330 || (x>=530 && x<960) || (x>=1460 && x<2060));
        unsigned last=o.edges;
        assert(observe(&o,sample(t,0,high)));
        if(t>=2160){
            assert(o.edges>=6 && o.edges<=11 && current_evidence(&o,17,t));
            wraps+=last==11 && o.edges==6;
        }
    }
    assert(wraps==65535 && !current_evidence(&o,17,end+10));
    assert(!observe(&o,sample(end+20,0,true)));
}
static void stop(void) {
    int worst=0,count=0;
    for(int t0=2000;t0<4390;t0+=10)for(int mode=0;mode<5;mode++){
        observer o=begin_observation(17);
        int trip=-1;
        for(int t=-2000;t<=t0+710;t+=10) {
            int x=(t-100)%2390;
            bool high=t>=100 && (x<330 || (x>=530 && x<960) || (x>=1460 && x<2060));
            observation s=sample(t,0,high);
            if(t>=t0) {
                if(mode<2)s.high=mode==1;
                if(mode==2)s.permit=false;
                if(mode==3)s.known=false;
            }
            if(mode!=4 || t<t0)(void)observe(&o,s);
            if(t>=2000 && !current_evidence(&o,17,t)){trip=t;break;}
        }
        assert(trip>=t0 && trip<=t0+700 && (mode<2 || trip==t0));
        if(trip-t0>worst)worst=trip-t0;
        assert(!observe(&o,sample(trip+10,0,true)) && o.failed);
        count++;
    }
    assert(count==1195 && worst==700);
    puts("1195 logic-only running faults expire by 700 us. Silence, PERMIT loss and unreadable samples expire immediately at the tick.");
}
int main(void) {
    if(FORMAT && FORMAT!=644) {
        assert(!sweep(cycle,0,false) && !sweep(cycle,1,false));
        printf("U%d rejects U644 in both 499392-case profiles.\n",FORMAT);
        return 0;
    }
    int delayed[6];
    const int delay[]={80,50,0,0,0,50};
    for(int i=0;i<6;i++)delayed[i]=800*(i/2)+360*(i%2)+delay[i];
    if(!FORMAT) {
        assert(expires(delayed,0,2000)==-1 && expires(delayed,0,2010)==2010);
        puts("Without fall spacing the 800 us source survives the entire 2000 to 2009 us grant.");
        return 0;
    }
    assert(expires(delayed,0,2000)==1160);
    puts("Fall spacing rejects the 800 us source at 1160 us.");
    const int old[4][6]={{0,350,550,1510,1710,2060},{0,350,550,1180,1680,2030},
                         {0,580,1070,1400,1600,2180},{0,600,1010,1340,1540,2140}};
    for(int i=0;i<2;i++) {
        assert(sweep(cycle,i,true)==499392);
        for(int j=0;j<4;j++)assert(!sweep(old[j],i,false));
    }
    puts("U644 accepts 499392 starts per profile through fall 3. U479, U593, U612 and U622 denied.");
    boundary();cells();alias();wraps();stop();
}
