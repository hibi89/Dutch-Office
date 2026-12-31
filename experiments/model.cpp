// DutchOffice synthetic experiments. Money in units of KRW 10,000.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;
struct Config {
    int cap,start,grace,shock,wait,strict;
    double budgetShift,screen,rent,inflow,churn,discount,reserve,defaultRate,callShare,callSpace,
           referrals,sensitivity,ops,fee,fixedFee,setup,support;
    string policy;
};
struct Firm { double budget; bool calls; int expires; };
struct Ledger {
    int left=0;
    double quarter=0;
    double price(const Config& c,int n) {
        double base=c.rent/c.cap, fixed=base*1.25;
        if (!n) {left=max(0,left-1); return 0;}
        if (c.policy=="split") return c.rent/n;
        if (c.policy=="fixed" || c.policy=="rebate") return fixed;
        if (n==c.cap) left=c.grace;
        else if (left>0) --left;
        else return (c.policy=="capped" || n*5>=c.cap*4) ? fixed : base*1.5;
        return fixed*(1-c.discount);
    }
};
struct Outcome {
    double occupancy=0,full=0,leavers=0,first=25,shortage=0,need=0,
           total=0,paidSeats=0,operatorCash=0,platform=0,wrong=0,
           expired=0,refAccepted=0,rebates=0,over=0,landlordGap=0;
};
Outcome path(const Config& c,unsigned seed) {
    mt19937 gen(seed);
    auto u=[&](){return gen()/4294967296.;};
    poisson_distribution<int> arrivals(c.inflow>0?c.inflow:1);
    vector<Firm> seats(c.cap),queue;
    int phone=lround(c.cap*c.callSpace),n=c.start;
    const double base=c.rent/c.cap;
    auto candidate=[&](bool calls,int expiry){return Firm{base*(1.05+c.budgetShift+.70*u()),calls,expiry};};
    // Spread the initial contracts across both zones.
    for(int i=0;i<n;i++){
        int j=i*c.cap/n;
        seats[j]=candidate(j<phone,0);
        if(c.screen){
            Ledger preview;
            double minimum=preview.price(c,n)+c.fee;
            if(minimum>=base*(1.75+c.budgetShift)) throw logic_error("infeasible contract");
            while(seats[j].budget<minimum) seats[j]=candidate(j<phone,0);
        }
    }
    Ledger ledger;
    Outcome a;
    double last=0,balance=0,unassisted=0;
    if(n*5>=4*c.cap) a.first=0;
    for(int month=1;month<=24;++month){
        int exits=0;
        for(int j=0;j<c.cap;j++){
            auto &f=seats[j];
            if(!f.budget) continue;
            double p=c.churn+.10*(f.calls!=(j<phone))
                      +c.sensitivity*max(0.,(last+c.fee-f.budget)/base);
            if(u()<min(1.,p)){f={}; --n; ++exits;}
        }
        if(month==7 && c.shock){
            int count=min(n,c.shock);
            for(int k=0;k<count;k++){
                int rank=int(u()*n);
                for(auto &f:seats) if(f.budget && rank--==0){f={};--n;++exits;break;}
            }
        }
        a.leavers+=exits;
        bool freeze=c.shock && month>=7 && month<=9;
        int fresh=!freeze && c.inflow>0 ? arrivals(gen):0;
        bool referral=!freeze && (c.policy=="tier" || c.policy=="capped") && n==c.cap-1 && n>0
                      && c.discount>0 && u()<c.referrals;
        for(int k=0;k<fresh+int(referral);++k)
            queue.push_back(candidate(u()<c.callShare,month+c.wait));
        vector<Firm> pending;
        int joined=0;
        for(size_t k=0;k<queue.size();k++){
            Firm f=queue[k];
            int best=-1,other=-1;
            for(int j=0;j<c.cap;j++) if(!seats[j].budget){
                if((j<phone)==f.calls){best=j;break;}
                other=j;
            }
            if(best<0 && other>=0 && !c.strict && u()<.5) best=other;
            Ledger preview=ledger;
            double quote=preview.price(c,n+1)+c.fee;
            if(best>=0 && quote<=f.budget){
                seats[best]=f; ++n; ++joined;
                if(referral && k==queue.size()-1) ++a.refAccepted;
            }else if(f.expires>month) pending.push_back(f);
            else ++a.expired;
        }
        queue.swap(pending);
        last=ledger.price(c,n);
        int paid=0,occupied=0;
        for(int j=0;j<c.cap;j++) if(seats[j].budget){
            ++occupied;
            a.wrong+=(seats[j].calls!=(j<phone));
            a.over+=last+c.fee>seats[j].budget;
            paid+=u()>=c.defaultRate;
        }
        if(occupied!=n || n<0 || n>c.cap) throw logic_error("seat accounting");
        double collected=last*paid;
        if(c.policy=="rebate"){
            ledger.quarter+=collected-c.rent;
            if(month%3==0){
                double refund=max(0.,ledger.quarter);
                collected-=refund; a.rebates+=refund; ledger.quarter=0;
            }
        }
        balance+=collected-c.rent;
        unassisted+=collected-c.rent; a.need=max(a.need,-unassisted);
        a.shortage+=collected+1e-8<c.rent;
        // A rent-only reserve is replenished from later surpluses.
        double available=c.reserve*c.rent+balance;
        if(available< -1e-8){a.landlordGap-=available;balance-=available;}
        a.operatorCash+=collected-c.rent-c.ops-c.fixedFee-(month==1?c.setup:0);
        a.platform+=c.fixedFee+paid*c.fee-c.support-joined*.5;
        a.total+=collected+paid*c.fee;
        a.paidSeats+=paid;
        a.occupancy+=n;
        a.full+=n==c.cap;
        if(n*5>=4*c.cap) a.first=min(a.first,double(month));
    }
    return a;
}
#ifndef UNIT_TEST
int main(){
    ios::sync_with_stdio(false);
    Config c;
    int runs;
    unsigned seed;
    string id;
    cout.precision(12);
    while(cin>>id>>runs>>seed>>c.cap>>c.start>>c.grace>>c.shock>>c.wait>>c.strict
             >>c.budgetShift>>c.screen>>c.rent>>c.inflow>>c.churn>>c.discount>>c.reserve>>c.defaultRate
             >>c.callShare>>c.callSpace>>c.referrals>>c.sensitivity>>c.ops
             >>c.fee>>c.fixedFee>>c.setup>>c.support>>c.policy){
        for(int i=0;i<runs;i++){
            auto a=path(c,seed+i);
            cout<<id<<' '<<a.occupancy<<' '<<a.full<<' '<<a.leavers<<' '<<a.first
                <<' '<<a.shortage<<' '<<a.need<<' '<<a.total<<' '<<a.paidSeats
                <<' '<<a.operatorCash<<' '<<a.platform<<' '<<a.wrong<<' '<<a.expired
                <<' '<<a.refAccepted<<' '<<a.rebates<<' '<<a.over<<' '<<a.landlordGap<<'\n';
        }
    }
}
#endif
