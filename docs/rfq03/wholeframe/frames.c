// Host only. Normalized voltages, microseconds and ohms.
#include <assert.h>
#include <math.h>
#include <stdio.h>

typedef struct { double wire, pin; } state;
typedef struct {
    double rail, pu, leak, g, d, sink, cw, cp;
    int sign;
} network;
typedef struct {
    state dc;
    double slow, fast, a, g, d, cw, cp;
} mode;
typedef struct { double dc, u, z, slow, fast; } curve;
typedef struct {state min, max;} box;

static mode poles(network n,int closed,int permit) {
    double v=n.rail;
    double source=n.sign>0 ? v : v-.12;
    double high=n.sign>0 ? v : (v==3?2.4:source);
    double sh=closed?n.sink:0;
    double iw=(source*n.pu + permit*high*n.leak +
               (n.sign>0?.1:0)*sh + n.sign*1e-6)/v;
    double ip=n.sign*50e-9/v;
    double a=n.g+n.pu+n.leak+sh, d=n.d, g=n.g;
    double det=a*d-g*g, sum=a/n.cw+d/n.cp, prod=det/(n.cw*n.cp);
    double f=(sum+sqrt(sum*sum-4*prod))/2, s=prod/f;
    assert(f>s && s>0);
    return (mode){{(iw*d+g*ip)/det,(ip*a+g*iw)/det},s,f,a,g,d,n.cw,n.cp};
}

static double slow_part(mode m,double x,double dx) {
    return (m.fast*x+dx)/(m.fast-m.slow);
}
static curve pin(mode m,state initial) {
    double x=initial.wire-m.dc.wire,y=initial.pin-m.dc.pin;
    double u=slow_part(m,y,(m.g*x-m.d*y)/m.cp);
    return (curve){m.dc.pin,u,y-u,m.slow,m.fast};
}
static double value(curve p,double us) {
    return p.dc+p.u*exp(-p.slow*us)+p.z*exp(-p.fast*us);
}
static state propagate(mode m,state initial,double us) {
    double x=initial.wire-m.dc.wire,y=initial.pin-m.dc.pin;
    double u=slow_part(m,x,(m.g*y-m.a*x)/m.cw);
    double v=slow_part(m,y,(m.g*x-m.d*y)/m.cp);
    double l=exp(-m.slow*us),h=exp(-m.fast*us);
    return (state){m.dc.wire+u*l+(x-u)*h,m.dc.pin+v*l+(y-v)*h};
}

static int before(curve p,double level,double us) {
    return p.dc>level ? value(p,us)<level : value(p,us)>level;
}
static double cross(curve p,double level) {
    double lo=0,hi=300;
    assert(before(p,level,lo) && !before(p,level,hi));
    for(int i=0;i<42;i++) {
        double mid=(lo+hi)/2;
        if(before(p,level,mid))lo=mid;else hi=mid;
    }
    return hi;
}
static void latest(double *t,curve p,double level) {
    if(before(p,level,*t))*t=cross(p,level);
}
static void earliest(double *t,curve p,double level) {
    if(!before(p,level,*t))*t=cross(p,level);
}

static void inside(state s,box b) {
    assert(s.wire>=b.min.wire-1e-12 && s.wire<=b.max.wire+1e-12);
    assert(s.pin>=b.min.pin-1e-12 && s.pin<=b.max.pin+1e-12);
}
static const int widths[]={330,200,430,500,600,330};
typedef struct {
    double rise_min,rise_max,fall_min,fall_max,slew,loose;
    double peak_low,floor_high,lag;
    long count,negative;
} limits;

static void inspect(limits *r,network n) {
    state idle=poles(n,1,0).dc;
    mode high=poles(n,0,1),low=poles(n,1,1);
    // Bound each new state using the shortest possible preceding phase.
    // Steady states enclose the commanded transitions component by component.
    box start_high={idle,propagate(low,high.dc,198)};
    box start_low={propagate(high,idle,326.7),high.dc};
    inside(low.dc,start_high);
    inside(low.dc,(box){idle,start_low.min});
    inside(start_high.max,(box){low.dc,high.dc});
    assert(idle.pin>0 && start_high.max.pin<.24 && start_low.min.pin>.76);
    assert(start_high.max.wire<1 && high.dc.pin<1.05);
    r->peak_low=fmax(r->peak_low,start_high.max.pin);
    r->floor_high=fmin(r->floor_high,start_low.min.pin);
    curve fastest=pin(high,start_high.max), slowest=pin(high,start_high.min);
    earliest(&r->rise_min,fastest,.24);
    latest(&r->rise_max,slowest,.76);
    earliest(&r->fall_min,pin(low,start_low.min),.76);
    latest(&r->fall_max,pin(low,start_low.max),.24);
    // If z>=0, P' <= slow*(dc-P). The smallest z is at maximum
    // initial wire voltage and minimum initial pin voltage.
    assert(high.d/high.cp>high.slow);
    curve worst=pin(high,(state){start_high.max.wire,idle.pin});
    if(!(worst.z>=0))r->negative++;
    r->slew=fmin(r->slew,log((high.dc.pin-.26)/(high.dc.pin-.74))/high.slow);

    // After the first LOW phase, every later rise starts between
    // low.dc and start_high.max. Bound the time it takes an opening
    // from low.dc to overtake that upper state on both nodes.
    state actual=propagate(high,low.dc,r->lag);
    if(actual.wire<start_high.max.wire || actual.pin<start_high.max.pin) {
        double l=r->lag,h=10;
        for(int i=0;i<42;i++) {
            double t=.5*(l+h);
            actual=propagate(high,low.dc,t);
            if(actual.wire<start_high.max.wire || actual.pin<start_high.max.pin)l=t;else h=t;
        }
        r->lag=h;
    }
    actual=propagate(high,low.dc,.077);
    assert(actual.wire>start_high.max.wire && actual.pin>start_high.max.pin);

    // Spot-check enclosure with complete trajectories. None of the twelve
    // successive phases resets either capacitor. The late fall comparison
    // uses these actual trajectories, not an initially overcharged rail.
    for(int scale=99;scale<=101;scale++) {
        state q=propagate(low,idle,(scale-99)*40);
        for(int k=0;k<12;k++) {
            int down=k%2;
            inside(q,down?start_low:start_high);
            if(down)latest(&r->loose,pin(low,q),.23);
            q=propagate(down?low:high,q,scale*widths[k%6]/100.);
        }
        inside(q,start_high);
    }
    r->count++;
}

static double tol(int m,int bit) {return (m>>bit)&1?1.01:.99;}
static network select_case(int pf,double probe,int line,double rail,int sections,
                           double bridge,int m,int sign) {
    double g=1/(1e4*tol(m,1));
    return (network){rail,1/(3240*sections*tol(m,0)),1/bridge,g,
        g+1/(1e6*tol(m,2))+1/probe,1/(1960*tol(m,4)+(m&32?50:0)),
        line*1e-6,(1002+(m&8?50:-50)+pf)*1e-6,sign};
}
static int up(double x) {return 10*(int)ceil(x/10);}
static int down(double x) {return 10*(int)floor(x/10);}

static void verify(limits r) {
    // Independent +/-1 us event errors. Absolute samples round up.
    // For two-tick differences, the lower bound rounds down.
    double first[]={r.rise_min-1,r.fall_min-1};
    double last[]={r.rise_max+1,r.fall_max+1};
    const int lo[]={10,330,530,960,1450,2040},hi[]={320,520,850,1160,1790,2270};
    const int min_width[]={140,140,240,440,410,270},max_width[]={390,390,490,690,660,520};
    assert(first[0]>0 && first[1]>0 && last[0]<184 && last[1]<54);
    assert(r.negative==0 && r.slew>19 && r.loose>54 && r.lag<.077);
    int phase=0;
    puts("edge   sample_us    following_width_us");
    for(int i=0;i<6;i++){
        int j=i%2;
        int a=up(.99*phase+first[j]),b=up(1.01*phase+last[j]+130);
        int c=down(.99*widths[i]+first[1-j]-last[j]);
        int d=up(1.01*widths[i]+last[1-j]-first[j]);
        assert(a>=lo[i] && b<=hi[i] && c>=min_width[i] && d<=max_width[i]);
        printf("%d      %4d..%4d    %3d..%3d\n",i+1,a,b,c,d);
        phase+=widths[i];
    }
    assert(phase==2390);
    for(int i=0;i<3;i++){
        int w=i==0?530:(i==1?930:630);
        int j=i==2;
        int a=down(.99*w+first[j]-last[j]), b=up(1.01*w+last[j]-first[j]);
        assert(a>=(i==0?340:(i==1?730:560)) && b<=(i==0?720:(i==1?1130:700)));
        printf("Nominal %d us interval %d..%d us.\n",w,a,b);
    }
    int a=down(.99*930-.077-2),b=up(1.01*930+.077+2);
    assert(a==910 && b==950);
    printf("Fixed threshold inter-rise span %d..%d us.\n",a,b);
    // Repeat the failing complete nominal case without an ideal initial rail.
    network n=select_case(100,INFINITY,4000,3,4,39000,62,1);
    mode high=poles(n,0,1), low=poles(n,1,1);
    state q=propagate(low,poles(n,1,0).dc,80);
    for(int i=0;i<5;i++)q=propagate(i%2?low:high,q,widths[i]);
    double fall=cross(pin(low,q),.23);
    assert(fall>54);
    printf("Third fall in nominal-rate 23%% control %.6f us.\n",fall);
}
int main(void) {
    const int loads[]={0,15,50,100};
    const double probes[]={INFINITY,10e6,1e6},rails[]={3,3.135,3.3,3.465,3.6};
    const double bridges[]={1e12,47000,39000};
    limits r={.rise_min=300,.fall_min=300,.slew=300,.floor_high=1};
    for(int sign=-1;sign<=1;sign+=2)
    for(int i=0;i<4;i++)for(int j=0;j<3;j++)for(int line=100;line<=4000;line+=100)
    for(int v=0;v<5;v++)for(int s=4;s<=5;s++)for(int k=0;k<3;k++)
    for(int m=0;m<64;m++) {
        inspect(&r,select_case(loads[i],probes[j],line,rails[v],s,bridges[k],m,sign));
    }
    assert(r.count==1843200);
    printf("%ld networks, %ld two-cycle replays, %ld transitions.\n",r.count,3*r.count,36*r.count);
    printf("Peak initial LOW %.8f, minimum HIGH %.8f rail.\n",r.peak_low,r.floor_high);
    printf("Rise %.6f..%.6f us, fall %.6f..%.6f us.\n",r.rise_min,r.rise_max,r.fall_min,r.fall_max);
    printf("Slew lower bound %.6f us, %ld negative coefficients.\n",r.slew,r.negative);
    printf("Settled-pair lag %.9f us.\n",r.lag);
    printf("Latest replayed 23%% crossing %.6f us.\n",r.loose);
    verify(r);
}
