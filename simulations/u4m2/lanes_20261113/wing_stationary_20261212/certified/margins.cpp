// Local distance derivatives for constrained station and entrance optimization.
// The final audit uses the existing swept library independently.
#include "bounds.hpp"
#include <array>
#include <limits>
namespace {
constexpr V directions[13]={
 {1,0,0},{0,1,0},{0,0,1},{1,1,0},{1,-1,0},{1,0,1},{1,0,-1},{0,1,1},{0,1,-1},
 {1,1,1},{1,1,-1},{1,-1,1},{1,-1,-1}
};
struct Frame{
 V c, u,v,w;
 V proj(V a) const {
   a=a-c;
   return {a.dot(u),a.dot(v),a.dot(w)};
 }
 Tri local(const Tri&t)const{return {proj(t.a),proj(t.b),proj(t.c)};}
};
// Euclidean supporting-plane gap at a static pose. Only used by the optimizer.
// A separate 16-corner certificate is required on the entire swept edge.
double clearance(const Tri &t, double stop){
 double gap=-1.e10;
 auto axis=[&](V d){
    V a{fabs(d.x),fabs(d.y),fabs(d.z)};
    double top=max({a.x,a.y,a.z});
    if(top<1.e-16)return;
    double x=t.a.dot(d),y=t.b.dot(d),z=t.c.dot(d);
    double sep=max(min({x,y,z}),-max({x,y,z}))-33*a.x-12*a.y-16*a.z;
    gap=max(gap,sep/sqrt(d.n2()));
 };
 for(auto d:directions){axis(d); if(gap>stop)return gap;}
 V e[3]={t.b-t.a,t.c-t.b,t.a-t.c};
 axis(e[0].cross(e[1]));
 if(gap>stop)return gap;
 for(auto p:e)for(int i=0;i<9;i++) {
    axis(p.cross(directions[i])); if(gap>stop)return gap;
 }
 const V v[3]={t.a,t.b,t.c};
 for(auto p:v) {
    axis(p-V{clamp(p.x,-33.,33.),clamp(p.y,-12.,12.),clamp(p.z,-16.,16.)});
    if(gap>stop)return gap;
 }
 for(double a:{-33.,33.}) for(double b:{-12.,12.}) for(double c:{-16.,16.})
    for(int k=0;k<3;k++){
        V r=V{a,b,c}-v[k];
        if(e[k].n2()>1e-16)r=r-e[k]*clamp(r.dot(e[k])/e[k].n2(),0.,1.);
        axis(r);
        if(gap>stop)return gap;
    }
 return gap;
}
// Derivatives in the world frame about the probe centre.
struct ProbeSearch {
 const Geometry &g;
 Frame f;
 Box area;
 double cutoff;
 double *out;
 int n=0,capacity=0;
 void visit(int k){
   const Node& v=g.tree[k];
   if(!area.touches(v.h))return;
   if(v.l>=0){visit(v.l);visit(v.r);return;}
   for(int i=v.i;i<v.j;++i){
     const Tri& t=g.t[i]; double d=clearance(f.local(t),cutoff);
     if(!(d<cutoff))continue;
     if(n++>=capacity)continue;
     *out++=d;
     for(int j=0;j<6;j++) {
        Frame a=f,b=f;
        double h=j<3?1.e-5:1.e-6;
        V q=directions[j%3]*h;
        if(j<3){a.c=a.c+q;b.c=b.c-q;}
        else {
            auto turn=[q](V& ap,V& bp){V v=q.cross(ap); ap=ap+v; bp=bp-v;};
            turn(a.u,b.u);turn(a.v,b.v);turn(a.w,b.w);
        }
        *out++=(clearance(a.local(t),1.e6)-clearance(b.local(t),1.e6))/(2*h);
     }
   }
 }
};
// Closest points on a capsule spine and a triangle. Used for a local
// linearization of all body segments. The final sweep requires clearance
// along every edge, independent of this linearization.
struct SpineSearch{
 const Geometry &g;
 V a,b,dir,c;
 double length2,rad,d2,beta=0.0;
 V diff{};
 SpineSearch(const Geometry &geo,V a_,V b_,double bound):g(geo),a(a_),b(b_),dir(b-a),c((a+b)*.5),
    length2(dir.n2()),rad(.5*sqrt(length2)),d2(bound*bound){}
 inline void keep(V q,double t) {
    double p=q.n2();if(p<d2){d2=p;diff=q;beta=t;}
 }
 void tri(const Tri &t){
   V edge[3]={t.a,t.b,t.c};
   V ab=t.b-t.a,ac=t.c-t.a;
   V normal=ab.cross(ac);
   double den=normal.n2();
   if(den>1e-22) {
     double qa=normal.dot(a-t.a),qb=normal.dot(b-t.a);
     double u=qa*qb<0?qa/(qa-qb):(fabs(qa)<fabs(qb)?0.:1.);
     V p=a+dir*u;
     if((ab.cross(p-t.a)).dot(normal)>=0 && ((t.c-t.b).cross(p-t.b)).dot(normal)>=0
          && (ac.cross(t.c-p)).dot(normal)>=0)
         keep(normal*(normal.dot(p-t.a)/den),u);
   }
   for(int i=0;i<3;i++){
     V v=edge[i],e=edge[(i+1)%3]-v,r=a-v;
     double ee=e.n2(),dd=length2,de=dir.dot(e),rd=r.dot(dir),re=r.dot(e);
     if(ee<1.e-22)continue;
     double det=dd*ee-de*de;
     double s=det>1.e-12*dd*ee?clamp((de*re-rd*ee)/det,0.,1.):0.;
     double u=(s*de+re)/ee;
     if(u<0.){u=0;s=clamp(-rd/dd,0.,1.);}
     if(u>1.){u=1;s=clamp((de-rd)/dd,0.,1.);}
     keep(r+dir*s-e*u,s);
   }
 }
 void visit(int k){
   const Node& v=g.tree[k];
   double z=rad+sqrt(d2);
   if(v.h.d2(c)>z*z)return;
   if(v.l>=0){
     int l=v.l,r=v.r;
     if(g.tree[l].h.d2(c)>g.tree[r].h.d2(c))swap(l,r);
     visit(l);visit(r);return;
   }
   for(int j=v.i;j<v.j;j++)tri(g.t[j]);
 }
};
}
extern "C" int box_constraints(const Geometry *geo,const V *axes,V* centre,double cutoff,int capacity,double*out){
 Frame f{*centre,axes[0],axes[1],axes[2]};
 V r{};
 for(int i=0;i<3;i++) {
   double h= i==0?33.:(i==1?12.:16.);
   V p=axes[i]; r=r+V{fabs(p.x),fabs(p.y),fabs(p.z)}*h;
 }
 r=r+V{cutoff,cutoff,cutoff}*1.14;
 ProbeSearch q{*geo,f,{*centre-r,*centre+r},cutoff,out,0,capacity};
 q.visit(0);return q.n;
}
extern "C" void spine_constraints(const Geometry*geo,const V* pts,int n,double cutoff,double*out){
 for(int i=0;i<n-1;i++){
   SpineSearch q(*geo,pts[i],pts[i+1],cutoff);
   q.visit(0);
   double d=sqrt(q.d2);
   *out++=d; *out++=q.beta;
   for(int j=0;j<3;j++)*out++=q.diff[j]/max(1.e-12,d);
 }
}
