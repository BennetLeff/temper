// Geometric verification only. No model writer. Reuse the pinned OCCT
// operations and consume the U213 interface readback without changing it.
#include <array>
#include "primitives.h"
void close_mm(double a,double b){check(abs(a-b)<0.000001);}
Shape annulus(Point p,double z,double h,double r,double bore){
    return cut(cyl(p,z,r,h),cyl(p,z-1,bore,h+2));
}
void contact(Shape a,Shape b){
    close_mm(overlap(a,b),0.);
    close_mm(gap(a,b),0.);
}
int main(int argc,char** argv){
    check(argc==3);
    Point taps[3],pockets[10],target;
    for(auto &p:taps)cin>>p.x>>p.y;
    for(auto &p:pockets)cin>>p.x>>p.y;
    cin>>target.x>>target.y;
    check(cin.good());
    Shape donor=read_step(argv[1]);
    valid(donor);
    close_mm(taps[2].x,29.5);
    close_mm(target.x,28.);
    taps[2]=target;
    cout<<fixed<<setprecision(6);
    // Stock and thread envelopes. Depth includes only the cylindrical
    // portion. No tap profile, entrance taper or tip chamfer is modeled.
    for(auto [sheet,spacer,pcb,depth,length,shim,expected]:
          vector<array<double,7>>{{2.85,1.88,1.76,1.32,4.90,0.40,0.86},
                                  {3.,1.78,1.60,1.30,5.,0.80,0.82},
                                  {3.15,1.68,1.44,1.28,5.10,1.10,0.88},
                                  {3.,1.78,1.59,1.28,5.095,0.76,0.965}}){
        double face=-sheet-spacer,rear=face-pcb;
        Shape panel=BRepPrimAPI_MakeBox(Pt(-55,-40,-sheet),110,80,sheet);
        for(auto q:pockets)panel=cut(panel,cyl(q,-4,4.25,2.5));
        // Shift tab and holes together by 0.05 mm against fixed screws.
        Shape tab=BRepPrimAPI_MakeBox(Pt(-31.95,-16,rear),64,32,pcb);
        for(auto q:taps) {
            tab=cut(tab,cyl({q.x+0.05,q.y},rear-1,1.325,pcb+2));
            panel=cut(panel,cyl(q,-sheet-1,1.25,1+depth));
        }
        valid(tab);valid(panel);
        for(auto q:taps){
            auto post=annulus(q,face,spacer,2.5,1.40);
            auto washer=annulus(q,rear-shim,shim,2.5,1.40);
            auto head=cyl(q,rear-shim-1.6,2.25,1.6);
            auto shaft=cyl(q,rear-shim,1.25,length);
            for(auto solid:{post,washer,head,shaft})valid(solid);
            contact(panel,post);contact(post,tab);contact(tab,washer);contact(washer,head);
            close_mm(gap(tab,shaft),0.025);
            close_mm(overlap(panel,shaft),0.);
            // Witness at the full bore bottom. The entire thread proxy
            // intentionally touches the cylindrical wall.
            auto bottom=cyl(q,-sheet+depth,1.20,0.05);
            close_mm(gap(bottom,shaft),depth-expected);
            close_mm(overlap(bottom,panel),volume(bottom));
        }
        cout<<"WP2 fresh model T "<<sheet<<" grip "<<spacer+pcb<<" three shaft gaps 0.025, tip gap "<<depth-expected<<"\n";
    }
    // Extrude the conservative H5 footprint by 1 mm to check its area.
    for(auto [r,expected]:vector<pair<double,double>>{{2.65,7.554345},{2.80,9.440483}}){
        Shape disk=cyl({0,0},0,r,1);
        Shape stock=BRepPrimAPI_MakeBox(Pt(-1.83,-5,0),7,10,1);
        stock=cut(stock,cyl({0,0},-1,1.87,3));
        stock=cut(stock,BRepPrimAPI_MakeBox(Pt(-3,-1.87,-1),3,3.74,3));
        valid(stock);
        close_mm(overlap(stock,disk),expected);
        cout<<"H5 inner footprint R "<<r<<" area "<<overlap(stock,disk)<<"\n";
    }
}
