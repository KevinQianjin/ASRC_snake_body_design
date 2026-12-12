// Closed-surface geometry checks. Distances in millimetres.
#include <cmath>
#include <vector>
#include <algorithm>
using namespace std;
struct V{
 double x,y,z;
 double operator[](int i)const{return i==0?x:(i==1?y:z);}
 V operator+(V p)const{return{x+p.x,y+p.y,z+p.z};}
 V operator-(V p)const{return{x-p.x,y-p.y,z-p.z};}
 V operator*(double c)const{return{x*c,y*c,z*c};}
 V cross(V v)const{return {y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x};}
 double dot(V p)const{return p.x*x+p.y*y+p.z*z;}
 double n2()const{return dot(*this);}
};
V lo(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
V hi(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Box{
 V a,b;
 double d2(V p)const{return hi(hi(a-p,p-b),{0,0,0}).n2();}
 bool touches(Box r)const{return !(a.x>r.b.x||a.y>r.b.y||a.z>r.b.z||b.x<r.a.x||b.y<r.a.y||b.z<r.a.z);}
};
struct Tri{
 V a,b,c;
 double point(V p)const{
    V ab=b-a,ac=c-a,ap=p-a;
    double d1=ab.dot(ap),d2=ac.dot(ap);
    if(d1<=0&&d2<=0)return ap.n2();
    V bp=p-b;double d3=ab.dot(bp),d4=ac.dot(bp);
    if(d3>=0&&d4<=d3)return bp.n2();
    if(d1*d4<=d3*d2&&d1>=0&&d3<=0&&d1>d3)return (ap-ab*(d1/(d1-d3))).n2();
    V cp=p-c;double d5=ab.dot(cp),d6=ac.dot(cp);
    if(d6>=0&&d5<=d6)return cp.n2();
    if(d5*d2<=d1*d6&&d2>=0&&d6<=0&&d2>d6)return (ap-ac*(d2/(d2-d6))).n2();
    if(d3*d6<=d5*d4&&d4>=d3&&d5>=d6&&d4-d3+d5-d6>0)return (bp-(c-b)*((d4-d3)/(d4-d3+d5-d6))).n2();
    V n=ab.cross(ac);double d=n.dot(ap);
    return d*d/max(n.n2(),1.e-60);
 }
};
struct Node{Box h;int i,j,l=-1,r=-1;};
struct Slice{V v;double c;};
struct Geometry{
 vector<Tri> t;
 vector<Node> tree;
 Geometry(const Tri *p,int n):t(p,p+n){tree.reserve(n*2);build(0,n);}
 int build(int i,int j){
    const int k=tree.size();
    Box b{t[i].a,t[i].a};
    for(int x=i;x<j;x++){const Tri &v=t[x];b.a=lo(b.a,lo(v.a,lo(v.b,v.c)));b.b=hi(b.b,hi(v.a,hi(v.b,v.c)));}
    tree.push_back({b,i,j});
    if(j-i<=6)return k;
    V z=b.b-b.a;
    int axis=z.x>z.y?0:1;if(z.z>z[axis])axis=2;
    int m=(i+j)/2;
    nth_element(t.begin()+i,t.begin()+m,t.begin()+j,[axis](const Tri& a,const Tri& b){
        return (a.a+a.b+a.c)[axis]<(b.a+b.b+b.c)[axis];});
    tree[k].l=build(i,m);tree[k].r=build(m,j);
    return k;
 }
 double distance(int k,V p,double best)const{
    const Node &v=tree[k];
    if(v.l<0){for(int l=v.i;l<v.j;l++)best=min(best,t[l].point(p));return best;}
    int a=v.l,b=v.r;
    double q=tree[a].h.d2(p),r=tree[b].h.d2(p);
    if(r<q){swap(q,r);swap(a,b);}
    if(q<best)best=distance(a,p,best);
    if(r<best)best=distance(b,p,best);
    return best;
 }
// Conservative broad phase for the four-point convex hull swept by a segment.
// Reject a triangle only after an explicit separating projection with a lower
// bound strictly above the requested radius. Otherwise use the original test.
 bool separated(const Tri& t,V a,V b,V c,V d,double radius)const{
    const V v[]={a,b,c,d},q[]={t.a,t.b,t.c};
    auto test=[&](V u){
        double L=u.n2();
        if(L<1.e-22)return false;
        double x=u.dot(a),y=u.dot(b),z=u.dot(c),w=u.dot(d);
        double A=u.dot(t.a),B=u.dot(t.b),C=u.dot(t.c);
        double dx=max(min({A,B,C})-max({x,y,z,w}),min({x,y,z,w})-max({A,B,C}));
        return dx>0 && dx*dx>radius*radius*L;
    };
    if(test((t.b-t.a).cross(t.c-t.a)))return true;
    if(test((b-a).cross(c-a)))return true;
    V u=(a+b+c+d)*.25-(t.a+t.b+t.c)*(1./3.);
    // Generate additional separating directions using a segment update.
    for(int k=0;k<18;k++){
        double h=u.n2();
        if(h<1.e-18)break;
        V x=v[0],y=q[0];
        for(int j=1;j<4;j++)if(u.dot(v[j])<u.dot(x))x=v[j];
        for(int j=1;j<3;j++)if(u.dot(q[j])>u.dot(y))y=q[j];
        V z=x-y;
        double proj=u.dot(z);
        if(proj>0 && proj*proj>radius*radius*h)return true;
        if(h<radius*radius || h<=proj+1.e-18)break;
        V r=z-u;
        double rr=r.n2();
        if(rr<1.e-22)break;
        u=u+r*min(1.,(h-proj)/rr);
    }
    // Refine an inconclusive search with finite feature directions. This
    // can only certify separation. All candidate axes go through test(),
    // which projects all four patch points and all three triangle corners.
    for(int i=0;i<4;i++) {
        for(int j=0;j<3;j++){
            V delta=v[i]-q[j], edge=q[(j+1)%3]-q[j];
            double d=edge.n2();
            if(test(delta))return true;
            if(d>1e-20&&test(delta-edge*(delta.dot(edge)/d)))return true;
        }
        for(int j=i+1;j<4;j++){
            V edge=v[j]-v[i];double d=edge.n2();
            if(d<1e-20)continue;
            for(int k=0;k<3;k++){
                V delta=q[k]-v[i];
                if(test(delta-edge*(delta.dot(edge)/d)))return true;
                if(test(edge.cross(q[(k+1)%3]-q[k])))return true;
            }
            for(int k=j+1;k<4;k++)if(test(edge.cross(v[k]-v[i])))return true;
        }
    }
    return false;
 }
 bool hull(int k,const Box& area,V a,V b,V c,V d,double r)const{
    auto& v=tree[k];
    if(hi(hi(v.h.a-area.b,area.a-v.h.b),{0.,0.,0.}).n2()>r*r)return true;
    if(v.l>=0)return hull(v.l,area,a,b,c,d,r)&&hull(v.r,area,a,b,c,d,r);
    for(int j=v.i;j<v.j;j++)if(!separated(t[j],a,b,c,d,r))return false;
    return true;
 }

 // Each space-time patch is contained in the convex hull of its four corners.
 bool patch(V a,V b,V c,V d,double limit,double &gap,int depth=0)const{
    V p=(a+b+c+d)*.25;
    double r=sqrt(max({(a-p).n2(),(b-p).n2(),(c-p).n2(),(d-p).n2()}));
    double need=limit+r+1.e-7;
    double dist=sqrt(distance(0,p,(need+10)*(need+10)));
    if(dist>=need){gap=min(gap,dist-r-limit);return true;}
    if(dist<limit||depth>=28)return false;
    if(depth<20 && hull(0,{lo(lo(a,b),lo(c,d)),hi(hi(a,b),hi(c,d))},a,b,c,d,limit+3.e-7)){
        gap=min(gap,1.e-7);
        return true;
    }
    if(max((a-b).n2(),(c-d).n2())>=max((a-c).n2(),(b-d).n2())){
        V e=(a+b)*.5,f=(c+d)*.5;
        return patch(a,e,c,f,limit,gap,depth+1)&&patch(e,b,f,d,limit,gap,depth+1);
    }
    V e=(a+c)*.5,f=(b+d)*.5;
    return patch(a,b,e,f,limit,gap,depth+1)&&patch(e,f,c,d,limit,gap,depth+1);
 }
 bool clip(int k,const Slice *planes,int n,Box bb,double pad)const{
    const Node &v=tree[k];
    if(!v.h.touches(bb))return false;
    if(v.l>=0)return clip(v.l,planes,n,bb,pad)||clip(v.r,planes,n,bb,pad);
    for(int l=v.i;l<v.j;l++){
        // A triangle gains at most one corner per convex clipping plane.
        V buf[2][168];V *u=buf[0],*q=buf[1];
        const Tri &s=t[l];u[0]=s.a;u[1]=s.b;u[2]=s.c;
        int count=3;
        for(int j=0;j<n&&count>0;j++){
            auto pl=planes[j];int w=0;
            double prev=pl.v.dot(u[count-1])+pl.c-pad;
            for(int i=0;i<count;i++){
                double z=pl.v.dot(u[i])+pl.c-pad;
                if((z>0)!=(prev>0))q[w++]=u[i]+(u[(count+i-1)%count]-u[i])*(z/(z-prev));
                if(z<=0)q[w++]=u[i];
                if(w>=165)return true;
                prev=z;
            }
            count=w;swap(q,u);
        }
        if(count>0)return true;
    }
    return false;
 }
};
extern "C" {
void *create_bay(const Tri *t,int n){return new Geometry(t,n);}
void free_bay(Geometry *g){delete g;}
void query(Geometry *g,const V *p,int n,double *out){for(int j=0;j<n;j++)out[j]=sqrt(g->distance(0,p[j],1.e100));}
double sweep(Geometry *g,const V *a,const V *b,int n,double limit){
 double gap=1.e6;
 for(int j=n-2;j>=0;j--)if(!g->patch(a[j],a[j+1],b[j],b[j+1],limit,gap))return -1.;
 return gap;
}
int hits(Geometry *g,const Slice *p,int n,const Box *box,double pad){
 if(n<4||n>78)return 1;
 return g->clip(0,p,n,*box,pad);
}
}
