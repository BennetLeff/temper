// Local OCCT bridge. No model writer. All comparisons use millimetres.
#include <STEPControl_Reader.hxx>
#include <BRepBndLib.hxx>
#include <BRepCheck_Analyzer.hxx>
#include <BRepAlgoAPI_Cut.hxx>
#include <BRepAlgoAPI_Common.hxx>
#include <BRepPrimAPI_MakeBox.hxx>
#include <BRepPrimAPI_MakeCylinder.hxx>
#include <BRepPrimAPI_MakeCone.hxx>
#include <BRepExtrema_DistShapeShape.hxx>
#include <BRepGProp.hxx>
#include <GProp_GProps.hxx>
#include <TopExp_Explorer.hxx>
#include <iomanip>
#include <iostream>
#include <vector>
#include <cmath>
#include <stdexcept>
using Shape=TopoDS_Shape;
using Pt=gp_Pnt;
using namespace std;
void check(bool ok){if(!ok)throw runtime_error("OCCT witness failed");}
Shape read_step(const char* path){
    STEPControl_Reader r;
    check(r.ReadFile(path)==IFSelect_RetDone && r.TransferRoots()>0);
    return r.OneShape();
}
double volume(const Shape& s){
    GProp_GProps g;
    BRepGProp::VolumeProperties(s,g);
    return g.Mass();
}
void valid(const Shape& s){
    check(BRepCheck_Analyzer(s).IsValid());
    TopExp_Explorer e(s,TopAbs_SOLID);
    check(e.More()); e.Next(); check(!e.More());
}
Shape cut(Shape s,Shape tool){
    BRepAlgoAPI_Cut op(s,tool);
    check(op.IsDone()); return op.Shape();
}
double overlap(Shape a,Shape b){
    BRepAlgoAPI_Common op(a,b);
    check(op.IsDone());return volume(op.Shape());
}
double gap(Shape a,Shape b){
    BRepExtrema_DistShapeShape op(a,b);
    check(op.IsDone());return op.Value();
}
void same(Shape a,Shape b){
    check(abs(volume(cut(a,b)))<1e-6 && abs(volume(cut(b,a)))<1e-6);
}
struct Point{double x,y;};
gp_Ax2 axis(Point p,double z){return gp_Ax2(Pt(p.x,p.y,z),gp_Dir(0,0,1));}
Shape cyl(Point p,double z,double r,double h){return BRepPrimAPI_MakeCylinder(axis(p,z),r,h);}
int main(int argc,char** argv){
    check(argc==3);
    cout<<fixed<<setprecision(6);
    Point taps[3],pockets[10],target;
    for(auto &p:taps)cin>>p.x>>p.y;
    for(auto &p:pockets)cin>>p.x>>p.y;
    cin>>target.x>>target.y;
    check(cin.good());
    Shape panel=read_step(argv[1]),assy=read_step(argv[2]),spacer,screw,proxy,installed,magnet;
    valid(panel);
    for(TopExp_Explorer it(assy,TopAbs_SOLID);it.More();it.Next()){
        Shape s=it.Current();
        Bnd_Box box;
        BRepBndLib::AddOptimal(s,box,false,false);
        auto match=[&](Pt low,Pt high){
            return box.CornerMin().Distance(low)<1e-5 && box.CornerMax().Distance(high)<1e-5;
        };
        auto select=[&](Shape& dst){check(dst.IsNull());dst=s;};
        if(match({-55,-40,-3},{55,40,0}))select(installed);
        if(match({-32,-16,-6.38},{32,16,-4.78}))select(proxy);
        if(match({27,-2.5,-4.78},{32,2.5,-3}))select(spacer);
        if(match({27.6,-1.9,-7.68},{31.4,1.9,-2.38}))select(screw);
        if(match({14,-4,-3.55},{22,4,-1.55}))select(magnet);
    }
    for(auto &s:{installed,proxy,spacer,screw,magnet}){check(!s.IsNull());valid(s);}
    same(panel,installed);
    auto make_panel=[&](Point h3){
        Shape p=BRepPrimAPI_MakeBox(Pt(-55,-40,-3),110,80,3);
        for(auto q:pockets)p=cut(p,cyl(q,-4,4.2,2.5));
        for(auto q:{taps[0],taps[1],h3}){
            p=cut(p,cyl(q,-4,0.8,2.02));
            p=cut(p,BRepPrimAPI_MakeCone(axis(q,-1.98),0.8,0,0.48));
        }
        valid(p);return p;
    };
    auto board=[&](Point h3,double r){
        Shape p=BRepPrimAPI_MakeBox(Pt(-32,-16,-6.38),64,32,1.6);
        for(auto q:{taps[0],taps[1],h3})p=cut(p,cyl(q,-7,r,3));
        valid(p);return p;
    };
    same(panel,make_panel(taps[2]));
    same(proxy,board(taps[2],1.1));
    same(spacer,cut(cyl(taps[2],-4.78,2.5,1.78),cyl(taps[2],-5,1.1,3)));
    auto trial=make_panel(target),tab=board(target,1.35);
    double lost=volume(cut(panel,trial)),gain=volume(cut(trial,panel));
    check(lost>0 && abs(lost-gain)<1e-6);
    cout<<"STEP panel mm3 "<<volume(panel)<<" trial "<<volume(trial)<<" old-only "<<lost<<" new-only "<<gain<<"\n";
    double stale=overlap(tab,screw);
    check(stale>0);
    gp_Trsf tr; tr.SetTranslation(gp_Vec(target.x-taps[2].x,target.y-taps[2].y,0));
    auto move_part=[&](Shape s){return s.Moved(TopLoc_Location(tr));};
    auto so=move_part(spacer),sc=move_part(screw);
    for(auto g:{overlap(so,trial),overlap(so,tab),overlap(sc,tab),overlap(sc,so)}) check(abs(g)<1e-6);
    check(gap(so,trial)<1e-6 && gap(so,tab)<1e-6 && gap(sc,tab)<1e-6);
    double interference=overlap(sc,trial);
    check(interference>0 && abs(interference-overlap(screw,panel))<1e-6);
    cout<<"screw vs simplified tab mm3 before "<<stale<<" after "<<overlap(sc,tab)<<" | screw vs pilot stock before/after "<<interference<<"\n";
    cout<<"PEEK vs P0 magnet mm before "<<gap(spacer,magnet)<<" after "<<gap(so,magnet)<<" | magnet vs simplified tab "<<gap(magnet,tab)<<"\n";
    cout<<"pilot pair shared volume mm3 "<<overlap(cyl(taps[2],-3,0.8,1.02),cyl(target,-3,0.8,1.02))<<" (straight portions only)\n";
}
