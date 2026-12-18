// Disposable tab and spacer envelopes in mm. Use the U213 DXF/STEP reader.
#include <algorithm>
#include "primitives.h"
#include <array>
void same(double a,double b) { check(abs(a-b)<1e-6); }
Shape ring(Point p,double z,double height,double outer,double inner) {
    return cut(cyl(p,z,outer,height),cyl(p,z-1,inner,height+2));
}
void contact(Shape a, Shape b) {
    same(overlap(a,b),0.);
    same(gap(a,b),0.);
}
int main(int argc,char** argv) {
    check(argc==3);
    Point taps[3],pockets[10],target;
    for(auto &p:taps) cin>>p.x>>p.y;
    for(auto &p:pockets) cin>>p.x>>p.y;
    cin>>target.x>>target.y;
    check(cin.good());
    valid(read_step(argv[1]));
    same(taps[2].x,29.5); same(target.x,28.);
    taps[2]=target;
    // Bounds in the screw frame. P04 is applied radially to free bores.
    auto gap_bound=[](int min_bore,int offset){return (min_bore-2500)-2*offset;};
    check(gap_bound(2650,50)==50 && gap_bound(2800,0)==300);
    check(gap_bound(3200,100)==500 && gap_bound(3300,150)==500);
    check(gap_bound(3200,151)<400 && gap_bound(3300,201)<400);
    const double inner=max({1.70+.10,1.75+.15,1.90});
    const double outer=min(2.45-.15,2.10);
    same(inner,1.90); same(outer,2.10);
    cout<<fixed<<setprecision(6);
    cout<<"Common bearing annulus "<<inner<<".."<<outer<<" area "
        <<acos(-1.)*(outer*outer-inner*inner)<<" mm2\n";
    // Extremes of the U500 grip and axial examples. The +28 panel is new.
    for(auto [sheet,spacer,pcb,depth,length,shim,expected]:
          vector<array<double,7>>{{2.85,1.88,1.76,1.32,4.90,0.40,0.86},
                                  {3.,1.78,1.60,1.30,5.,0.80,0.82},
                                  {3.15,1.68,1.44,1.28,5.10,1.10,0.88},
                                  {3.,1.78,1.59,1.28,5.095,0.76,0.965}}) {
        const double face=-sheet-spacer, rear=face-pcb;
        Shape panel=BRepPrimAPI_MakeBox(Pt(-55,-40,-sheet),110,80,sheet);
        for(auto q:pockets) panel=cut(panel,cyl(q,-4,4.25,2.5));
        Shape tab=BRepPrimAPI_MakeBox(Pt(-31.9,-16,rear),64,32,pcb);
        for(auto q:taps) {
            tab=cut(tab,cyl({q.x+.10,q.y},rear-1,1.60,pcb+2));
            panel=cut(panel,cyl(q,-sheet-1,1.25,1+depth));
        }
        valid(tab); valid(panel);
        for(auto q:taps) {
            auto post=ring({q.x-.15,q.y},face,spacer,2.5,1.65);
            auto washer=ring({q.x+.15,q.y},rear-shim,shim,2.5,1.65);
            auto head=cyl(q,rear-shim-1.6,2.25,1.6);
            auto shaft=cyl(q,rear-shim,1.25,length);
            for(auto solid:{post,washer,head,shaft}) valid(solid);
            contact(panel,post); contact(post,tab); contact(tab,washer); contact(washer,head);
            for(auto solid:{post,washer,tab}) same(gap(solid,shaft),.25);
            same(overlap(panel,shaft),0.);
            const auto bottom=cyl(q,-sheet+depth,1.20,0.05);
            same(gap(bottom,shaft),depth-expected);
            same(overlap(bottom,panel),volume(bottom));
        }
        cout<<"WP2 new panel "<<sheet<<" grip "<<spacer+pcb
            <<" shaft to tab, spacer and shim 0.250000, tip gap "<<depth-expected<<"\n";
    }
}
