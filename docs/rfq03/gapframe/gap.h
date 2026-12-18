// U676. Bound the intentional end-current interruption within HIGH 3.
// Nominal times from rise 3 are 352, 375, 600 and 930 us.
static struct {
    double floorW, floorP, peakW, peakP, atFall, atRise, slowFall;
    long traces;
} gaps={.floorW=1,.floorP=1};

static void gap(network n,mode low,mode high,mode off,state floor,state ceiling,
                state rising,state falling) {
    const double early=352*.99-1;
    const double left=225*.99-1;
    // The least conducting enabled end still sinks more current than
    // the greatest possible combined leakage with the end disabled.
    network leak=n;
    leak.weak=1/(49.9*.99+1e7/3);
    assert(leak.weak<n.weak && early>325.7 && left>0);
    mode weak=poles(leak,0,1);
    state first=propagate(high,floor,early);
    inside(first,(box){falling,ceiling});
    assert(first.wire>.76 && first.pin>.76);
    gaps.floorW=fmin(gaps.floorW,first.wire);
    gaps.floorP=fmin(gaps.floorP,first.pin);

    // A matched unmodulated trajectory and one with the resistor
    // temporarily absent. Compare on the same network and initial state.
    for(int scale=99;scale<=101;scale+=2) {
        double rate=scale*.01;
        state a=propagate(high,low.dc,352*rate);
        state ordinary=propagate(high,a,23*rate);
        state fall=propagate(high,ordinary,225*rate);
        state next=propagate(low,fall,330*rate);
        for(int i=0;i<2;i++) {
            state shifted=propagate(i?weak:off,a,23*rate);
            inside(shifted,(box){ordinary,ceiling});
            state edge=propagate(high,shifted,225*rate);
            inside(edge,(box){fall,ceiling});
            inside(edge,(box){falling,ceiling});
            latest(&gaps.slowFall,pin(low,edge),.24);
            state later=propagate(low,edge,330*rate);
            inside(later,(box){next,rising});
            gaps.peakW=fmax(gaps.peakW,n.rail*(shifted.wire-ordinary.wire));
            gaps.peakP=fmax(gaps.peakP,n.rail*(shifted.pin-ordinary.pin));
            gaps.atFall=fmax(gaps.atFall,n.rail*(edge.pin-fall.pin));
            gaps.atRise=fmax(gaps.atRise,n.rail*(later.pin-next.pin));
            gaps.traces++;
        }
    }
}
static void report_gap(void) {
    assert(gaps.traces==14745600 && gaps.slowFall<53);
    printf("%ld paired third intervals with 23 us nominal end interruption.\n",gaps.traces);
    printf("At earliest gap, wire >= %.7f and pin >= %.7f rail.\n",
        gaps.floorW,gaps.floorP);
    printf("Max extra voltage at restoration, wire %.6f mV and pin %.6f mV.\n",
        1e3*gaps.peakW,1e3*gaps.peakP);
    printf("Max residual on pin at fall %.6f uV and next rise %.6f uV.\n",
        1e6*gaps.atFall,1e6*gaps.atRise);
    printf("Slowest paired 24%% fall %.6f us.\n",gaps.slowFall);
}
