// Equilibrium tangent for fixed-base search. Derivatives use material frames.
// The final acceptance test re-evaluates the independent Python shared-bore model.
#include <algorithm>
#include <cmath>
#include <cstring>
#include <array>
#include <vector>
using namespace std;
namespace {
constexpr int N=48, R=12, D=N*4;
struct V {
    double a[3];
    double& operator[](int i){return a[i];}
    const double& operator[](int i) const{return a[i];}
    V operator+(const V& q)const{return {a[0]+q[0],a[1]+q[1],a[2]+q[2]};}
    V operator-(const V& q)const{return {a[0]-q[0],a[1]-q[1],a[2]-q[2]};}
    V operator*(double f)const{return {a[0]*f,a[1]*f,a[2]*f};}
    double dot(const V& q)const{return a[0]*q[0]+a[1]*q[1]+a[2]*q[2];}
    double norm()const{return sqrt(dot(*this));}
};
struct M {
    V a[3];
    V& operator[](int i){return a[i];}
    const V& operator[](int i)const{return a[i];}
    V operator*(const V& z)const{return {a[0].dot(z),a[1].dot(z),a[2].dot(z)};}
    V pull(const V& z)const{return a[0]*z[0]+a[1]*z[1]+a[2]*z[2];}
    M operator+(const M& b)const{return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
    M T()const{
        M c;for(int i=0;i<3;i++)for(int j=0;j<3;j++)c[i][j]=a[j][i];return c;
    }
    M operator*(const M& b)const{
        return {b.pull(a[0]),b.pull(a[1]),b.pull(a[2])};
    }
};
constexpr M I={V{1,0,0},V{0,1,0},V{0,0,1}};
// Local forward differentiation with Hessians in a 4-variable cell.
struct J {
    double x,d[4],h[4][4];
    J()=default;
    J(double v):x(v),d{},h{}{}
    J operator+(const J& q)const{
        J r;r.x=x+q.x;
        for(int i=0;i<4;i++){
            r.d[i]=d[i]+q.d[i];
            for(int j=0;j<4;j++)r.h[i][j]=h[i][j]+q.h[i][j];
        }
        return r;
    }
    J operator-(const J& q)const{
        J r;r.x=x-q.x;
        for(int i=0;i<4;i++){
            r.d[i]=d[i]-q.d[i];
            for(int j=0;j<4;j++)r.h[i][j]=h[i][j]-q.h[i][j];
        }
        return r;
    }
    J operator*(const J& q)const{
        J r;r.x=x*q.x;
        for(int i=0;i<4;i++){
            r.d[i]=d[i]*q.x+x*q.d[i];
            for(int j=0;j<4;j++)r.h[i][j]=h[i][j]*q.x+x*q.h[i][j]+d[i]*q.d[j]+d[j]*q.d[i];
        }
        return r;
    }
    J operator*(double q)const{
        J r;r.x=x*q;
        for(int i=0;i<4;i++){
            r.d[i]=d[i]*q;
            for(int j=0;j<4;j++)r.h[i][j]=h[i][j]*q;
        }
        return r;
    }
};
struct Transform {M A,da[4],ha[4][4]; V v,dv[4],hv[4][4];};
struct Cell {Transform fwd,rev;V c,dc[4],hc[4][4];};
struct Setup {
    double scale[D],mass[N],len,gu[4],gw[4],payload,com;
    V off[R];double profile[4][5],ax[96],rad[96];int m;
};
static Setup setup;
void cell(Cell& r, const double* state,int index) {
    J q[4];
    for(int j=0;j<4;j++){
        int k=index*4+j;q[j]=J(state[k]/setup.scale[k]);q[j].d[j]=1./setup.scale[k];
    }
    J u[3]={q[0],q[2]*-1.,q[1]};
    J t=u[0]*u[0]+u[1]*u[1]+u[2]*u[2];
    J S[3][3]={{0,u[2]*-1.,u[1]},{u[2],0,u[0]*-1.},{u[1]*-1.,u[0],0}};
    J Q[3][3];
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)Q[i][j]=u[i]*u[j]-(i==j?t:J(0.));
    // Series for sin(a)/a and (1-cos(a))/a^2 up to the 16th power.
    J sa[5],co[5];
    for(int k=0;k<=4;k++){
        double s=k==4?1.:setup.gu[k];
        J w=t*(-s*s);
        J a=1./355687428096000.,b=1./6402373705728000.;
        constexpr double fac[]={1.,1.,2.,6.,24.,120.,720.,5040.,40320.,362880.,3628800.,39916800.,479001600.,6227020800.,87178291200.,1307674368000.,20922789888000.};
        for(int j=7;j>=0;--j){
            a=a*w+1./fac[2*j+1];
            b=b*w+1./fac[2*j+2];
        }
        sa[k]=a*s;co[k]=b*(s*s);
    }
    J A[3][3],v[3],c[3],nv[3];
    for(int i=0;i<3;i++){
        for(int j=0;j<3;j++){
            A[i][j]=S[i][j]*sa[4]+Q[i][j]*co[4]+double(i==j);
            J y=A[i][j];
            r.fwd.A[i][j]=r.rev.A[j][i]=y.x;
            for(int l=0;l<4;l++){
                r.fwd.da[l][i][j]=r.rev.da[l][j][i]=y.d[l];
                for(int m=0;m<4;m++)r.fwd.ha[l][m][i][j]=r.rev.ha[l][m][j][i]=y.h[l][m];
            }
        }
        J b=0,d=0;
        for(int k=0;k<4;k++){
            J el=S[i][0]*sa[k]+Q[i][0]*co[k]+double(i==0);
            b=b+el*setup.gw[k];d=d+el*(setup.gw[k]*(1.-setup.gu[k]));
        }
        v[i]=b*(q[3]+1.)*setup.len;
        c[i]=d*(q[3]+1.)*setup.len;
    }
    for(int i=0;i<3;i++){
        J q=J(0.);
        for(int k=0;k<3;k++)q=q-A[k][i]*v[k];
        nv[i]=q;
        r.fwd.v[i]=v[i].x;r.rev.v[i]=nv[i].x;r.c[i]=c[i].x;
        for(int j=0;j<4;j++){
            r.fwd.dv[j][i]=v[i].d[j];r.rev.dv[j][i]=nv[i].d[j];r.dc[j][i]=c[i].d[j];
            for(int l=0;l<4;l++){
                r.fwd.hv[j][l][i]=v[i].h[j][l];r.rev.hv[j][l][i]=nv[i].h[j][l];r.hc[j][l][i]=c[i].h[j][l];
            }
        }
    }
}
static inline M radial(V u,double x){
    M m;
    for(int k=0;k<3;k++)m[k]=(I[k]-u*u[k])*x;
    return m;
}
struct Span {double length;V g;M H;};
Span bell(V x, int fi){
    double d=x.norm();
    auto chord=[&](){
        V e=x*(1./d);return Span{d,e,radial(e,1./d)};
    };
    if(fi<0)return chord();
    auto p=setup.profile[fi];
    double sign=(fi%2==0)?1.:-1.;
    double s0=p[0]-p[1]*sin(p[2]),rad=p[1]+p[4],cy=p[1]+p[3];
    double t0=acos(rad/hypot(s0,cy))-atan2(s0,cy);
    double rho=hypot(x[1],x[2]);
    if(rho<1.e-14||atan2(rho,x[0]*sign)<=t0)return chord();
    double a=x[0]*sign-s0,b=rho-cy,t=atan2(b,a)+asin(rad/hypot(a,b));
    double out=sqrt(a*a+b*b-rad*rad);
    V w={0,x[1]/rho,x[2]/rho};
    V g=I[0]*(sign*cos(t))+w*sin(t),n=I[0]*(-sign*sin(t))+w*cos(t),z={0,-w[2],w[1]};
    M H;
    for(int i=0;i<3;i++)H[i]=n*(n[i]/out)+z*(sin(t)*z[i]/rho);
    return {sqrt(s0*s0+cy*cy-rad*rad)+rad*(t-t0)+out,g,H};
}

// Shortest path through concentric disks. Only a disk touching the taut
// polygon can turn the rope. Solve contact azimuths, check multipliers and
// all excluded disks, then condense the azimuth Hessian into endpoint space.
struct Shared {
    double length;
    V g[2];M H[2][2];
};
bool shared(V L,V R,Shared& ret){
    constexpr int S=100;
    int id[S],n=0;
    V x[S],d[S],t[S],z[S],ax[S];
    M h[S];double u[S],v[S],c[S],grad[S],incr[S],ang[S];
    if(!(L[0]<setup.ax[0] && setup.ax[setup.m-1]<R[0]))return false;
    auto active=[&](int i,double theta){
        int j=id[i];double r=setup.rad[j];
        return V{setup.ax[j],r*cos(theta),r*sin(theta)};
    };
    auto solveTridiagonal=[&](double* r){
        for(int k=2;k<=n;k++)r[k]-=c[k]*r[k-1];
        for(int k=n;k>0;k--)r[k]=(r[k]-(k==n?0:v[k]*r[k+1]))/u[k];
    };
    for(int pass=0;pass<130;pass++){
        id[0]=-1;id[n+1]=setup.m;
        x[0]=L;x[n+1]=R;
        for(int opt=0;opt<30;opt++){
            for(int i=1;i<=n;i++){
                x[i]=active(i,ang[i]);
                t[i]={0,-x[i][2],x[i][1]};
                ax[i]={0,-x[i][1],-x[i][2]};
            }
            ret.length=0.;
            for(int k=0;k<=n;k++){
                V delta=x[k+1]-x[k];double a=delta.norm();
                ret.length+=a;d[k]=delta*(1/a);h[k]=radial(d[k],1/a);
            }
            double mx=0.;
            for(int i=1;i<=n;i++){
                V q=d[i-1]-d[i];
                grad[i]=q.dot(t[i]);
                incr[i]=-grad[i];
                mx=max(mx,abs(grad[i])/setup.rad[id[i]]);
                z[i]=q;
                u[i]=t[i].dot((h[i-1]+h[i])*t[i])+q.dot(ax[i]);
                if(i<n)v[i]=-t[i].dot(h[i]*t[i+1]);
                if(i>1){c[i]=v[i-1]/u[i-1];u[i]-=v[i-1]*c[i];}
                if(!(u[i]>1.e-19))return false;
            }
            if(mx<5.e-11||opt==29)break;
            solveTridiagonal(incr);
            double scale=1.;
            for(int k=1;k<=n;k++)scale=min(scale,.36/(abs(incr[k])+1.e-25));
            for(int k=1;k<=n;k++)ang[k]+=incr[k]*scale;
        }
        double rm=1.e-10;int neg=0;
        for(int i=1;i<=n;i++){
            double f=-z[i].dot(ax[i])/setup.rad[id[i]];
            if(f>rm){rm=f;neg=i;}
        }
        if(neg){
            for(int k=neg;k<n;k++){id[k]=id[k+1];ang[k]=ang[k+1];}
            --n;continue;
        }
        double worst=2.e-12,a=0.;int add=-1,where=0;
        for(int k=0;k<=n;k++){
            for(int i=id[k]+1;i<id[k+1];i++){
                V p=x[k]+d[k]*((setup.ax[i]-x[k][0])/d[k][0]);
                double gap=hypot(p[1],p[2])-setup.rad[i];
                if(gap>worst){worst=gap;add=i;where=k+1;a=atan2(p[2],p[1]);}
            }
        }
        if(add>=0){
            n++;
            for(int k=n;k>where;k--){id[k]=id[k-1];ang[k]=ang[k-1];}
            id[where]=add;ang[where]=a;continue;
        }
        ret.g[0]=d[0]*-1;ret.g[1]=d[n];
        ret.H[0][0]=h[0];ret.H[1][1]=h[n];
        if(n==0){
            M m;for(int i=0;i<3;i++)m[i]=h[0][i]*-1;
            ret.H[1][0]=ret.H[0][1]=m;
        }else{
            ret.H[0][1]=ret.H[1][0]=M{};
            double diag0[S]={},diagn[S]={};
            diag0[1]=1.;diagn[n]=1.;
            solveTridiagonal(diag0);solveTridiagonal(diagn);
            V vv[2]={h[0]*t[1],h[n]*t[n]};
            double inverse[2][2]={{diag0[1],diag0[n]},{diagn[1],diagn[n]}};
            for(int i=0;i<2;i++)for(int j=0;j<2;j++)for(int k=0;k<3;k++)
                ret.H[i][j][k]=ret.H[i][j][k]-vv[j]*(vv[i][k]*inverse[i][j]);
        }
        return true;
    }
    return false;
}
// Fixed-end position and scalar second derivative for a chain segment.
// Gravity can be expressed as one mass-weighted chain with a distal offset.
struct Chain {
    int n;const Transform* link[N];int ix[N];M prefix[N];
    V suffix[N];V J[D];V x;
    void fill(const Transform* const *ls,const int* ids,int count,V end,V offset){
        n=count;
        M first=I;
        for(int k=0;k<n;k++){
            ix[k]=ids[k];link[k]=ls[k];prefix[k]=first;
            first=first*ls[k]->A;
        }
        for(int k=n-1;k>=0;k--){
            auto f=link[k];suffix[k]=end;
            for(int j=0;j<4;j++)J[4*k+j]=prefix[k]*(f->dv[j]+f->da[j]*end);
            end=f->v+f->A*end;
        }
        x=end-offset;
    }
    void initialize(Cell* cells,int a,int b,V offset){
        int ids[8];const Transform* ls[8];int step=a<b?1:-1;
        for(int i=0;i<abs(a-b);i++){
            int k=a+step*i-(step<0?1:0);
            ids[i]=k;ls[i]=step>0?&cells[k].fwd:&cells[k].rev;
        }
        fill(ls,ids,abs(a-b),offset,offset);
    }
    void scalar(V g,double T,double* dy,double* H){
        for(int k=0;k<n;k++){
            int z=4*ix[k];
            auto f=link[k];
            V w=prefix[k].pull(g*T);
            for(int j=0;j<4;j++){
                int s=z+j;
                dy[s]+=g.dot(J[4*k+j]);
                if(!H)continue;
                for(int l=0;l<4;l++)H[s*D+z+l]+=w.dot(f->hv[j][l]+f->ha[j][l]*suffix[k]);
                if(k+1==n)continue;
                V adj=prefix[k+1]*f->da[j].pull(w);
                for(int l=k+1;l<n;l++)for(int i=0;i<4;i++){
                    double v=adj.dot(J[4*l+i]);int q=4*ix[l]+i;
                    H[s*D+q]+=v;H[q*D+s]+=v;
                }
            }
        }
    }
    void block(const Chain& other,const M& K,double T,double* H){
        if(!H)return;
        for(int k=0;k<n;k++)for(int j=0;j<4;j++){
            int z=4*ix[k]+j;
            V g=K.pull(J[4*k+j])*T;
            for(int l=0;l<other.n;l++)for(int i=0;i<4;i++)
                H[z*D+4*other.ix[l]+i]+=g.dot(other.J[4*l+i]);
        }
    }
};
struct Engine {Cell cells[N];Transform grav[N];Chain v,e;
    int calc(const double* z,const double* force,V up,double* gradient,double* H,double* dy,double* length,V* gravJ,V* p,M* F){
        std::fill(dy,dy+D*R,0.);
        std::fill(length,length+R,0.);
        if(H)std::fill(H,H+D*D,0.);
        for(int k=0;k<D;k++){
            gradient[k]=z[k];
            if(H)H[k*D+k]=1.;
        }
        double m=setup.payload;
        int ids[N];const Transform* ls[N];
        for(int i=N-1;i>=0;i--){
            auto& t=cells[i];auto& g=grav[i];
            cell(t,z,i);g=t.fwd;
            double a=setup.mass[i];
            g.v=g.v*m+t.c*a;
            for(int j=0;j<4;j++){
                g.dv[j]=g.dv[j]*m+t.dc[j]*a;
                for(int l=0;l<4;l++)g.hv[j][l]=g.hv[j][l]*m+t.hc[j][l]*a;
            }
            m+=a;ids[i]=i;ls[i]=&g;
        }
        p[0]=V{};F[0]=I;
        for(int i=0;i<N;i++){
            F[i+1]=F[i]*cells[i].fwd.A;
            p[i+1]=p[i]+F[i]*cells[i].fwd.v;
        }
        v.fill(ls,ids,N,V{setup.payload*setup.com,0,0},V{});
        for(int i=0;i<D;i++)gravJ[i]=v.J[i]*9.81;
        v.scalar(up*9.81,1.,gradient,H);
        auto span=[&](int a,int b,int profile,int j){
            V offset=setup.off[j];
            v.initialize(cells,a,b,offset);
            auto s=bell(v.x,profile);
            length[j]+=s.length;
            v.scalar(s.g,force[j],dy+j*D,H);v.block(v,s.H,force[j],H);
        };
        for(int j=0;j<R;j++){
            for(int a=0;a<32;a+=8)span(a,a+8,-1,j);
            if(j>=4){
                for(int a=32;a<=40;a+=8){
                    if(a==40&&j<8)break;
                    int q=(a-32)/4;
                    if(j<8||a==32)span(a,a+2,q,j);
                    span(a+2,a+3,-1,j);span(a+3,a+5,-1,j);span(a+5,a+6,-1,j);
                    if(j<8||a==40)span(a+8,a+6,q+1,j);
                }
                if(j>=8){
                    V offset=setup.off[j];v.initialize(cells,40,38,offset);e.initialize(cells,40,42,offset);
                    Shared s;
                    if(!shared(v.x,e.x,s))return 1;
                    length[j]+=s.length;
                    v.scalar(s.g[0],force[j],dy+j*D,H);e.scalar(s.g[1],force[j],dy+j*D,H);
                    v.block(v,s.H[0][0],force[j],H);v.block(e,s.H[0][1],force[j],H);
                    e.block(v,s.H[1][0],force[j],H);e.block(e,s.H[1][1],force[j],H);
                }
            }
            for(int k=0;k<D;k++)gradient[k]+=dy[j*D+k]*force[j];
        }
        return 0;
    }
    void linear(const double* u,int m,double *nodes,double *frames,const M* F){
        for(int j=0;j<m;++j){
            V p{};M f{};
            for(int i=0;i<N;i++){
                M dA{};V dx{};
                auto& w=cells[i].fwd;
                for(int k=0;k<4;k++){
                    double v=u[(4*i+k)*m+j];dx=dx+w.dv[k]*v;
                    for(int l=0;l<3;l++)dA[l]=dA[l]+w.da[k][l]*v;
                }
                p=p+f*w.v+F[i]*dx;
                f=f*w.A+F[i]*dA;
                for(int l=0;l<3;l++){
                    nodes[(i*3+l)*m+j]=p[l];
                    for(int k=0;k<3;k++)frames[(i*9+l*3+k)*m+j]=f[l][k];
                }
            }
        }
    }
};
static Engine engine;
}
extern "C" int initialize(const double* scale,const double* mass,const V* offset,const double* gu,const double* gw,const double* profile,double len,double payload,double com,int m,const double* x,const double* rad){
    if(m>95||m<1)return 1;
    memcpy(setup.scale,scale,D*sizeof(double));memcpy(setup.mass,mass,N*sizeof(double));
    memcpy(setup.off,offset,R*sizeof(V));memcpy(setup.gu,gu,4*sizeof(double));memcpy(setup.gw,gw,4*sizeof(double));
    memcpy(setup.profile,profile,20*sizeof(double));
    setup.len=len;setup.payload=payload;setup.com=com;setup.m=m;
    memcpy(setup.ax,x,m*sizeof(double));memcpy(setup.rad,rad,m*sizeof(double));
    return 0;
}
extern "C" int response(const double* z,const double* force,const V* up,double* grad,double* H,double* J,double* len,V* gravity,V* nodes,M* F){
    return engine.calc(z,force,*up,grad,H,J,len,gravity,nodes,F);
}
extern "C" void linear(const double* dir,int m,double* nodes,double* frames,const M* F){
    engine.linear(dir,m,nodes,frames,F);
}
