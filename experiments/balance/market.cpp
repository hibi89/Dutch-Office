// 24 monthly settlements. Prices in 10,000 won. Synthetic agents only.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;

struct Offer {
    double cap, cut;
    int grace;
    double price(int n, int left) const {
        return (n==20 || left>0) ? cap-cut : cap;
    }
};
struct Market {
    double rate, budgetShift, caution, jump, churn, bad;
    int shock;
};
struct Firm { double budget; int call; int until; bool flexible; };
struct Result {
    double seats=0,billed=0,received=0,over=0,up=0,joins=0,exits=0,full=0;
};
Result simulate(Offer offer, Market m, unsigned seed) {
    if(offer.cap>=35+m.budgetShift || offer.cap<=0 || offer.cut<0 ||
       offer.cut>=offer.cap || offer.grace<0 || m.rate<=0)
        throw invalid_argument("invalid market");
    mt19937 rng(seed);
    auto u=[&](){ return rng()/4294967296.; };
    poisson_distribution<int> count(m.rate);
    array<Firm,20> seat{};
    vector<Firm> pending;
    const double floor=max(21.+m.budgetShift,offer.cap);
    for(int j=0;j<20;j++) if(j%10<8)
        seat[j]={floor+(35+m.budgetShift-floor)*u(),j/10,0,false};
    int n=16,left=0;
    double price=offer.cap, rise=0;
    Result r;
    for(int t=0;t<24;t++){
        // Draw for every seat, even vacant ones, to pair offers within a market.
        array<double,20> pay{};
        for(int j=0;j<20;j++){
            const double departure=u();
            pay[j]=u();
            auto &f=seat[j];
            if(!f.budget) continue;
            double p=m.churn+.10*(j/10!=f.call)+.10*max(0.,price-f.budget)+m.jump*rise;
            if(departure<min(1.,p)){
                f={}; --n; ++r.exits;
            }
        }
        if(m.shock && t==6){
            array<int,20> idx{};
            for(int j=0;j<20;j++) idx[j]=j;
            for(int j=19;j>0;j--) swap(idx[j],idx[int(u()*(j+1))]);
            int loss=m.shock;
            for(int j:idx) if(loss && seat[j].budget){
                seat[j]={}; --n; --loss; ++r.exits;
            }
        }
        int fresh=count(rng);
        for(int i=0;i<fresh;i++){
            Firm f{21.+m.budgetShift+14*u(),int(u()<.5),t+1,u()<.5};
            if(!m.shock || t<6 || t>8) pending.push_back(f);
        }
        vector<Firm> next;
        for(auto f:pending){
            int fit=-1,other=-1;
            for(int j=0;j<20;j++) if(!seat[j].budget){
                if(j/10==f.call){fit=j;break;}
                other=j;
            }
            if(fit<0 && f.flexible) fit=other;
            double ask=offer.price(n+1,left);
            double perceived=ask+m.caution*(offer.cap-ask);
            if(fit>=0 && f.budget>=perceived){
                seat[fit]=f; ++n; ++r.joins;
            } else if(t<f.until) next.push_back(f);
        }
        pending.swap(next);
        double now=offer.price(n,left);
        rise=max(0.,now-price);
        r.up=max(r.up,rise);
        price=now;
        left=n==20 ? offer.grace : max(0,left-1);
        int observed=0;
        for(int j=0;j<20;j++) if(seat[j].budget){
            ++observed;
            r.over+=price>seat[j].budget;
            r.received+=price*(pay[j]>=m.bad);
        }
        if(observed!=n) throw logic_error("seat mismatch");
        r.seats+=n; r.billed+=n*price; r.full+=n==20;
    }
    return r;
}
#ifndef BALANCE_TEST
int main(){
    ios::sync_with_stdio(false);
    Offer o;
    Market m;
    int size;
    unsigned seed;
    cout.precision(12);
    while(cin>>o.cap>>o.cut>>o.grace>>m.rate>>m.budgetShift>>m.caution>>m.jump
             >>m.churn>>m.bad>>m.shock>>size>>seed){
        for(int i=0;i<size;i++){
            auto a=simulate(o,m,seed+i);
            cout<<a.seats<<' '<<a.billed<<' '<<a.received<<' '<<a.over<<' '
                <<a.up<<' '<<a.joins<<' '<<a.exits<<' '<<a.full<<'\n';
        }
    }
}
#endif
