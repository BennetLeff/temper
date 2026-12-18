// Same two-pole model. Bound each make/break transition by the two
// extremal modes, even if the contact order changes between transitions.
static struct {
    limits bound;
    double weakWire, strongWire, highPin, lowPin, lead;
} spread={.bound={.rise_min=300,.fall_min=300,.floor_high=1},
          .weakWire=1,.highPin=1};

static void skew(network n) {
    limits *r=&spread.bound;
    mode high=poles(n,0,1),low=poles(n,1,1);
    // Artificial extremes enclose every intermediate topology.
    network outer=n;
    outer.sink=1/(49.9*.99+1/(2/3861.+1/326700.));
    outer.weak=0;
    mode on=poles(outer,1,1),off=poles(outer,0,1);
    state floor=poles(outer,1,0).dc,ceiling=off.dc;
    assert(outer.sink>=n.sink && n.sink>n.weak && n.weak>0);
    assert(floor.wire*n.rail>(n.sign>0?.1:0));
    assert(ceiling.wire*n.rail<3.65);
    // Prior skew takes at most 1 us out of each fully settled phase.
    state rising=propagate(low,ceiling,197.);
    state falling=propagate(high,floor,325.7);
    inside(rising,(box){low.dc,ceiling});
    inside(falling,(box){on.dc,high.dc});
    inside(low.dc,(box){floor,ceiling});
    inside(high.dc,(box){floor,ceiling});
    assert(rising.pin<.24 && falling.pin>.76);
    r->peak_low=fmax(r->peak_low,rising.pin);
    r->floor_high=fmin(r->floor_high,falling.pin);

    // Even the fastest possible crossing comes after contact motion.
    // The slowest starts from the broad rail bound after the full 1 us.
    curve earliestUp=pin(off,rising), earliestDown=pin(on,falling);
    earliest(&r->rise_min,earliestUp,.24);
    earliest(&r->fall_min,earliestDown,.76);
    latest(&r->rise_max,pin(high,floor),.76);
    latest(&r->fall_max,pin(low,ceiling),.24);
    spread.lowPin=fmax(spread.lowPin,value(earliestUp,1));
    spread.highPin=fmin(spread.highPin,value(earliestDown,1));
    // Simultaneous wire readers have 183/53 us from final settlement.
    spread.weakWire=fmin(spread.weakWire,propagate(high,floor,183).wire);
    spread.strongWire=fmax(spread.strongWire,propagate(low,ceiling,53).wire);

    // At a later rise, the post-skew state is no smaller than on.dc.
    // A release from that minimum overtakes the possible post-skew max.
    state peak=propagate(off,rising,1);
    state ref=propagate(high,on.dc,spread.lead);
    if(ref.wire<peak.wire || ref.pin<peak.pin) {
        double a=spread.lead,b=8.;
        for(int i=0;i<42;i++) {
            double t=(a+b)*.5;
            ref=propagate(high,on.dc,t);
            if(ref.wire<peak.wire || ref.pin<peak.pin)a=t;else b=t;
        }
        spread.lead=b;
    }
    // Static wire bound at .26 pin for the passive U650 rise estimate.
    const double g=1/(4*3240*.99)+1./39000;
    // Use the actual pull, bridge and pin resistor to bound wire voltage.
    double w26=(n.pu+n.leak+1e-6/n.rail+.26*n.g)/(n.pu+n.leak+n.g);
    assert(rising.wire<w26 && n.pu+n.leak<=g+1e-18);
    r->count++;
}

static void summary(void) {
    limits *r=&spread.bound;
    r->rise_max+=1;r->fall_max+=1;
    printf("Mixed modes, all transitions complete in 1 us, %ld networks.\n",r->count);
    printf("Rise %.6f..%.6f us, fall %.6f..%.6f us.\n",
           r->rise_min,r->rise_max,r->fall_min,r->fall_max);
    printf("End of skew: LOW at most %.7f, HIGH at least %.7f rail.\n",
           spread.lowPin,spread.highPin);
    printf("Wire HIGH after 183 us at least %.7f, LOW after 53 us at most %.7f rail.\n",
           spread.weakWire,spread.strongWire);
    printf("Fixed threshold delay difference at most %.7f us.\n",spread.lead);
    assert(r->rise_min>1 && r->fall_min>1 && r->rise_max<183 && r->fall_max<53);
    assert(spread.lowPin<.24 && spread.highPin>.76);
    assert(spread.weakWire>.76 && spread.strongWire<.24);
    assert(spread.lead<2.858 && r->count==3686400);
    windows(*r,2.858);
    const int start[]={320,520,900,1300,1800},last[]={320,520,900,1300,1990};
    int t=0,total=0;
    for(int i=0;i<5;i++) {
        double settle=start[i]-1-(130+1.01*t+1);
        double lead=.99*(t+widths[i])-(last[i]+1);
        assert(settle>=(i%2?53:183) && lead>0);
        total+=1+(last[i]-start[i])/10;
        t+=widths[i];
    }
    assert(total==24);
    puts("24 observation apertures within fixed contact phases.");
    // Same passive bound as U650. A passive shunt can only remove charge
    // while both nodes are above the minimum return potential.
    double pull=1/(1/(4*3240*.99)+1./39000);
    double top=1+(pull*1e-6+(pull+9900)*50e-9)/3;
    double slew=.000952*(pull+9900)*log((top-.26)/(top-.74));
    assert(slew>19.);
    printf("Mixed-mode passive rise >= %.6f us before timestamp error.\n",slew);
}

static void missed(void) {
    network n=select_case(100,INFINITY,4000,3,4,39000,126,1);
    mode high=poles(n,0,1),low=poles(n,1,1);
    double weak=n.weak;
    n.weak=0;
    mode off=poles(n,0,1);
    state q=propagate(low,poles(n,1,0).dc,80);
    // First HIGH observation at 320 us. An EOL closing 200 us after
    // the LOW branches release would still be absent at that instant.
    state normal=propagate(high,q,190);
    state late=propagate(off,q,190);
    double uv=1e6*49.9*1.01*(normal.wire*n.rail-.1)*weak;
    assert(normal.pin>.76 && late.pin>.76 && late.wire>.76);
    assert(uv-100>150 && uv+100<1000);
    printf("At 320 us shunt %.3f uV, delayed end branch 0 uV. Pin %.6f and %.6f rail.\n",
           uv,normal.pin,late.pin);
    q=propagate(high,q,333.3);
    for(int skew=0;skew<=10;skew+=10) {
        state initial=propagate(off,q,skew);
        double time=130+333.3+skew+cross(pin(low,initial),.24);
        printf("First fall with %d us open interval %.6f us, sampled %d us.\n",skew,time,up(time));
        assert(skew?up(time)>520:up(time)<=520);
    }
}
