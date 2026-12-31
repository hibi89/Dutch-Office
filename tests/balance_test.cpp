#define BALANCE_TEST
#include "../experiments/balance/market.cpp"
#include <cassert>

int main(){
    Offer o{25,1,1};
    assert(o.price(20,0)==24 && o.price(19,1)==24 && o.price(19,0)==25);
    Market m{3,0,.5,.02,.05,.01,0};
    auto a=simulate(o,m,17),b=simulate(o,m,17);
    assert(a.seats==b.seats && a.billed==b.billed && a.received==b.received);
    assert(a.seats<=480 && a.received<=a.billed && a.billed<=25*a.seats);
    m.bad=1;
    auto c=simulate(o,m,17);
    assert(c.received==0 && c.seats==a.seats && c.billed==a.billed);
    m.shock=5;
    auto d=simulate(o,m,17);
    assert(d.exits>=5 && d.received==0);
    m.budgetShift=-11;
    try {simulate(o,m,1);assert(false);} catch(const invalid_argument&){}
}
