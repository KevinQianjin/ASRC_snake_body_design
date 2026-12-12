// Optional diagnostic. Compute Euclidean box-triangle separating gaps for
// candidate generation. Does not replace or modify the selected sweep test.
#include "bounds.hpp"
namespace {
constexpr V basis[3]={{1.,0.,0.},{0.,1.,0.},{0.,0.,1.}};
struct Frame {
 V c,u,v,w;
 V map(V a)const{a=a-c;return {a.dot(u),a.dot(v),a.dot(w)};}
 Tri local(const Tri&t)const{return{map(t.a),map(t.b),map(t.c)};}
};
// The closest regions can be vertex/box, corner/triangle, or edge/edge.
// Every direction is evaluated against the complete two convex shapes.
// A missed direction can reduce the gap, never enlarge it.
double gap(const Tri&t,double cutoff){
 double best=-1.e10;
 auto axis=[&](V n){
    double nn=n.n2();
    if(nn<=1.e-22)return;
    double a=t.a.dot(n),b=t.b.dot(n),c=t.c.dot(n);
    double d=max(min({a,b,c}),-max({a,b,c}))-33.*fabs(n.x)-12.*fabs(n.y)-16.*fabs(n.z);
    best=max(best,d/sqrt(nn));
 };
 V p[3]={t.a,t.b,t.c};
 for(auto b:basis)axis(b);
 if(best>cutoff)return best;
 V h{33.,12.,16.};
 for(V v:p)axis(v-hi(h*(-1.),lo(h,v)));
 if(best>cutoff)return best;
 axis((t.b-t.a).cross(t.c-t.a));
 for(int i=0;i<3;i++){
   V edge=p[(i+1)%3]-p[i];
   for(auto b:basis)axis(edge.cross(b));
   if(best>cutoff)return best;
   double len=edge.n2();
   for(double x:{-33.,33.})for(double y:{-12.,12.})for(double z:{-16.,16.}){
     V q=V{x,y,z}-p[i];axis(q-edge*(clamp(q.dot(edge)/max(len,1.e-22),0.,1.)));
   }
 }
 return best;
}
struct RoundProbe {
 const Geometry&geo; Frame frame; Box roi;
 double cutoff,*out;int count=0,cap=0;
 void scan(int k){
    const auto&node=geo.tree[k];
    if(!roi.touches(node.h))return;
    if(node.l>=0){scan(node.l);scan(node.r);return;}
    for(int i=node.i;i<node.j;i++){
      const auto&t=geo.t[i];double val=gap(frame.local(t),cutoff);
      if(val>=cutoff)continue;
      if(count++>=cap)continue;
      *out++=val;
      for(int j=0;j<6;j++) {
        auto a=frame,b=frame;
        double h=j<3?1.e-5:1.e-6;
        V u=basis[j%3]*h;
        if(j<3){a.c=a.c+u;b.c=b.c-u;}
        else {
          auto spin=[u](V& x,V& y){V r=u.cross(x);x=x+r;y=y-r;};
          spin(a.u,b.u);spin(a.v,b.v);spin(a.w,b.w);
        }
        *out++=(gap(a.local(t),1.e6)-gap(b.local(t),1.e6))/(2.*h);
      }
    }
 }
};
}
extern "C" int round_gap(const Geometry *g,const V *axes,V*c,double cutoff,int cap,double*out){
 Frame f{*c,axes[0],axes[1],axes[2]};
 V r{cutoff,cutoff,cutoff};
 for(int i=0;i<3;i++){
   V p=axes[i];r=r+V{fabs(p.x),fabs(p.y),fabs(p.z)}*(i==0?33.:i==1?12.:16.);
 }
 RoundProbe q{*g,f,{*c-r,*c+r},cutoff,out,0,cap};q.scan(0);return q.count;
}
extern "C" double facet_gap(const Tri*t){return gap(*t,1.e12);}
