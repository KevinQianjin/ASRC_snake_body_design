#include "bounds.hpp"

#include <random>
#include <queue>
struct Cfg{
 double x,y,z,r;
 Cfg step(const Cfg &b,double u)const{
  return {x+u*(b.x-x),y+u*(b.y-y),z+u*(b.z-z),r+u*(b.r-r)};
 }
 double cost(const Cfg&v)const{
   double a=v.x-x,b=v.y-y,c=v.z-z,d=(v.r-r)*143;
   return sqrt(a*a+b*b+c*c+d*d);
 }
};
struct Pose{V n[51];V box[8];V axis[3];};
const double PI=3.141592653589793;
V rotateY(V a,double c,double s){return {c*a.x+s*a.z,a.y,c*a.z-s*a.x};}
struct Body{
    Geometry *geo;
    const V *nodes,*corn,*ax;
    double rho=0,rb=0,top;
    Body(Geometry *g,const V*n,const V*e,const V*f):geo(g),nodes(n),corn(e),ax(f){
        top=-1.e6;
        for(int i=0;i<51;i++){
            double r=hypot(n[i].x,n[i].z);
            if(i)rho=max(r,rho);
            rb=max(rb,r);top=max(top,n[i].y+31.5);
        }
        for(int i=0;i<8;i++){
            rho=max(rho,hypot(e[i].x,e[i].z));top=max(top,e[i].y);
        }
    }
    Pose place(Cfg a)const{
        Pose p;
        double c=cos(a.r),s=sin(a.r);
        V d{a.x,a.y,a.z};
        for(int i=0;i<51;i++)p.n[i]=rotateY(nodes[i],c,s)+d;
        for(int i=0;i<8;i++)p.box[i]=rotateY(corn[i],c,s)+d;
        for(int i=0;i<3;i++)p.axis[i]=rotateY(ax[i],c,s);
        return p;
    }
    bool head(const Pose&a,const Pose&b,double pad)const{
        // 64 original bounding planes plus 7 * 6 new directions in both signs.
        // Each plane uses the support of *all* 16 endpoint corner positions.
        Slice pl[160];int n=0;
        V d=b.box[0]-a.box[0];
        V small=a.box[0],large=small;
        V u{pad*2.,pad*2.,pad*2.};
        for(int i=0;i<8;i++){
            small=lo(small,lo(a.box[i],b.box[i]));large=hi(large,hi(a.box[i],b.box[i]));
        }
        auto pairPlane=[&](V h){
            double m=sqrt(h.n2());
            if(m<1.e-8)return;
            h=h*(1./m);
            double mn=1.e9,mx=-mn;
            for(int j=0;j<8;j++){
                double s=h.dot(a.box[j]),t=h.dot(b.box[j]);
                mn=min(mn,min(s,t));mx=max(mx,max(s,t));
            }
            pl[n++]={h,-mx};pl[n++]={h*(-1),mn};
        };
        for(int i=0;i<3;i++)pairPlane(a.axis[i]);
        for(int i=0;i<3;i++)pairPlane(b.axis[i]);
        for(int i=0;i<3;i++)pairPlane(a.axis[i].cross(d));
        for(int i=0;i<3;i++)pairPlane(b.axis[i].cross(d));
        if(!geo->clip(0,pl,n,{small-u,large+u},pad+1.e-8))return true;
        for(int i=0;i<3;i++)for(double sign:{-1.,1.}){
            pairPlane(a.axis[i]+a.axis[(i+1)%3]*sign);
            pairPlane(b.axis[i]+b.axis[(i+1)%3]*sign);
        }
        for(double j:{-1.,1.})for(double k:{-1.,1.}){
            pairPlane(a.axis[0]+a.axis[1]*j+a.axis[2]*k);
            pairPlane(b.axis[0]+b.axis[1]*j+b.axis[2]*k);
        }
        if(!geo->clip(0,pl,n,{small-u,large+u},pad+1.e-8))return true;
#ifdef ASRC_CONTROL_ONE_CORNER
        // Regression control only. The production library keeps all corners.
        return false;
#else
        // Turning the rectangular probe about its axis through 180 degrees
        // relabels the eight corners. A test using the displacement of just
        // corner zero was sensitive to that relabelling during steering.
        // The additional support planes enclose the same convex hull. Keep
        // the full surface padding and the original rotational sag bound.
        for(int j=1;j<8;++j){
            V step=b.box[j]-a.box[j];
            for(int i=0;i<3;++i){
                pairPlane(a.axis[i].cross(step));
                pairPlane(b.axis[i].cross(step));
            }
        }
        return !geo->clip(0,pl,n,{small-u,large+u},pad+1.e-8);
#endif
    }
    bool check(const Pose&a,const Pose&b,double dr,double margin,double *gaps=nullptr)const{
        if(max(a.n[0].y,b.n[0].y)>-25.5||fabs(dr)>PI)return false;
        double ca=1.-cos(0.5*dr),sag=ca*rho,pad=margin+.500001+sag;
        if(!head(a,b,pad))return false;
        double L=31.5+pad;
        double best=1.e5,shaft=1.e5;
        for(int i=50;i>1;i--){
            if(max(max(a.n[i].y,a.n[i-1].y),max(b.n[i].y,b.n[i-1].y))< -L-1.e-6){best=min(best,1.e-7);continue;}
            if(!geo->patch(a.n[i-1],a.n[i],b.n[i-1],b.n[i],L,best))return false;
        }
        if(max(a.n[1].y,b.n[1].y)>=-20.500001-margin){
            if(!geo->patch(a.n[0],a.n[1],b.n[0],b.n[1],20.500001+margin+ca*rb,shaft))return false;
        }else shaft=0.;
        if(gaps){gaps[0]=best+margin;gaps[1]=margin;gaps[2]=shaft+margin;}
        return true;
    }
    bool edge(Cfg a,Cfg b,double m,int depth=0)const{
        if(fabs(b.r-a.r)<=.24 && check(place(a),place(b),b.r-a.r,m))return true;
        if(depth>=9||a.cost(b)<1.3)return false;
        Cfg q=a.step(b,.5);
        if(!check(place(q),place(q),0,m))return false;
        return edge(a,q,m,depth+1)&&edge(q,b,m,depth+1);
    }
    // Suggest placement by following the currently straddling section.
    Cfg guide(double h,double r,double xx,double zz)const{
        double sx=0,sz=0,w=0;
        for(int i=0;i<50;i++){
            auto u=nodes[i],v=nodes[i+1];double a=u.y+h-5.,b=v.y+h-5.;
            if(a*b<=0&&fabs(a-b)>1.e-8){
                V pos=u+(v-u)*(a/(a-b));
                sx+=pos.x;sz+=pos.z;w+=1.;
            }
        }
        for(int j=0;j<8;j++)if(fabs(corn[j].y+h-5)<18.){
            sx+=.15*corn[j].x;sz+=.15*corn[j].z;w+=.15;
        }
        if(w==0){
            double best=1.e9;
            for(int j=1;j<=50;j++)if(fabs(nodes[j].y+h-5)<best){best=fabs(nodes[j].y+h-5);sx=nodes[j].x;sz=nodes[j].z;}
            w=1;
        }
        double c=cos(r),s=sin(r);
        return {xx-(c*sx+s*sz)/w,h,zz-(-s*sx+c*sz)/w,r};
    }
};
struct State{Cfg q;int parent;};
extern "C" {
int proof(Geometry*g,const V*n,const V*e,const V*f,const Cfg*qs,int count,double m,double*gap){
    Body body(g,n,e,f);
    if(count<2)return -1;
    auto a=body.place(qs[0]);
    for(int j=1;j<count;j++){
        auto b=body.place(qs[j]);
        if(!body.check(a,b,qs[j].r-qs[j-1].r,m,gap+3*(j-1)))return j;
        a=b;
    }
    return 0;
}
int search(Geometry*g,const V*n,const V*e,const V*f,int seed,int budget,double margin,Cfg *out,int *stat){
    Body body(g,n,e,f);
    Cfg start{0,0,0,0};
    if(!body.check(body.place(start),body.place(start),0,margin))return -1;
    double goal=-body.top-31.;
    vector<State> tree={{start,-1}};
    mt19937 rng(seed);
    uniform_real_distribution<double> uni(0,1);
    auto rand=[&](double radius){return (uni(rng)*2-1)*radius;};
    auto store=[&](int j,Cfg target,int count){
        vector<Cfg> rev={target};
        while(j>=0){rev.push_back(tree[j].q);j=tree[j].parent;}
        reverse(rev.begin(),rev.end());
        vector<Cfg> chosen={rev[0]};
        for(int i=0;i+1<int(rev.size());){
            int k=int(rev.size())-1;
            while(k>i+1&&!body.edge(rev[i],rev[k],margin))k--;
            chosen.push_back(rev[k]);i=k;
        }
        if(chosen.size()>=512)return -3;
        copy(chosen.begin(),chosen.end(),out);stat[0]=count;stat[1]=(int)tree.size();return (int)chosen.size();
    };
    V axis=n[2]-n[1];
    double targetR=atan2(n[50].x-n[20].x,n[50].z-n[20].z);
    targetR=-targetR;
    if(targetR>PI/2)targetR-=PI;
    if(targetR< -PI/2)targetR+=PI;
    double low=0.;
    auto outside=[&](int j,int it){
        Cfg p=tree[j].q;
        if(p.y<=goal)return store(j,{p.x,goal-1,p.z,p.r},it);
        for(int k=0;k<5;k++){
            V v=rotateY(axis,cos(p.r),sin(p.r));double d=(goal-p.y)/v.y;
            Cfg u{p.x,goal,p.z,p.r};
            if(k==0){u.x+=d*v.x;u.z+=d*v.z;}
            if(k==2||k==3){
                V a=rotateY(n[50],cos(p.r),sin(p.r));
                u.x-=.93*(a.x+p.x)*(goal-p.y)/min(-1.,-a.y-p.y);
                if(k==3)u.z-=.76*(a.z+p.z)*(goal-p.y)/min(-1.,-a.y-p.y);
            }
            if(k==4)u=body.guide(goal,p.r,rand(38.),rand(125.));
            if(body.check(body.place(p),body.place(u),0,margin))return store(j,u,it);
        }
        return 0;
    };
    int initial=outside(0,0);if(initial)return initial;
    for(int it=1;it<=budget;it++){
        double u=uni(rng),h=goal*uni(rng);
        double r=rand(1.85);
        if(uni(rng)<.33)r=targetR+rand(.34);
        if(uni(rng)<.16)r=rand(.23);
        if(u<.19)h=rand(44)+7;
        else if(u<.66)h=max(goal,low-rand(57)-33.);
        Cfg objective=body.guide(h,r,rand(66),rand(167));
        int j=0;
        if(uni(rng)<.67){
            double best=1.e12;
            for(int k=0;k<(int)tree.size();k++){
                double v=tree[k].q.cost(objective);
                if(v<best){best=v;j=k;}
            }
        }else{
            j=(int)(uni(rng)*tree.size());
            Cfg a=tree[j].q;
            double radius=uni(rng)<.4?13:39;
            objective={a.x+rand(radius),a.y+rand(radius),a.z+rand(radius),a.r+rand(radius/150)};
        }
        for(int run=0;run<5;run++){
            Cfg v=tree[j].q;
            double cost=v.cost(objective);if(cost<.2)break;
            double ratio=min(1.,(19.+12.*uni(rng))/cost);
            Cfg q=v.step(objective,ratio);
            bool added=false;
            for(int trial=0;trial<3;trial++,ratio*=.42){
                q=v.step(objective,ratio);
                auto fin=body.place(q);
                if(body.check(fin,fin,0,margin)&&body.check(body.place(v),fin,q.r-v.r,margin)){added=true;break;}
            }
            if(!added||q.cost(v)<.2)break;
            low=min(q.y,low);
            tree.push_back({q,j});
            j=int(tree.size())-1;
            if(it<50||uni(rng)<.55||q.y<=low+.1){
                int result=outside(j,it);if(result)return result;
            }
            if(ratio>=1)break;
        }
    }
    stat[0]=budget;stat[1]=tree.size();stat[2]=(int)low;
    return 0;
}
}

// Linear node trajectories between solved equilibrium checkpoints. The probe
// rotates by shortest arc interpolation around the linearly moving head root.
extern "C" int between(Geometry*g,const V*n,const V*e,const V*f,const V*m,const V*r,const V*h,double margin,double*gap){
    Body a(g,n,e,f),b(g,m,r,h);
    auto p=a.place({}),q=b.place({});
    double cs=(f[0].dot(h[0])+f[1].dot(h[1])+f[2].dot(h[2])-1.)*.5;
    double radius=0.;
    for(int i=0;i<8;i++)radius=max(radius,sqrt((e[i]-n[50]).n2()));
    double pad=margin+.500001;
    if(max(n[0].y,m[0].y)>-pad-20)return -3;
    if(!a.head(p,q,pad+radius*(1.-sqrt(min(1.,max(0.,(cs+1.)*.5))))))return -2;
    double bodyGap=1.e5,shaft=1.e5;
    for(int i=50;i>1;i--)
        if(!g->patch(n[i-1],n[i],m[i-1],m[i],31.5+pad,bodyGap))return i;
    if(!g->patch(n[0],n[1],m[0],m[1],20.+pad,shaft))return -1;
    gap[0]=bodyGap+margin;gap[1]=margin;gap[2]=shaft+margin;
    return 0;
}
