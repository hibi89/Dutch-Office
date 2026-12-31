#define UNIT_TEST
#include "../experiments/model.cpp"
#include <cassert>

int main(){
    Config c{};
    c.cap=20; c.rent=400; c.grace=1; c.discount=.2; c.policy="tier";
    Ledger l;
    assert(l.price(c,15)==30 && l.price(c,16)==25);
    assert(l.price(c,20)==20 && l.price(c,19)==20 && l.price(c,19)==25);
    assert(l.price(c,20)==20 && l.price(c,0)==0 && l.price(c,13)==30);
    c.policy="capped";
    assert(l.price(c,12)==25 && l.price(c,20)==20);
    c.policy="split";
    assert(l.price(c,0)==0 && l.price(c,10)==40);
    c.policy="fixed"; c.reserve=.5;
    auto empty=path(c,42);
    assert(empty.need==9600 && empty.landlordGap==9400 && empty.first==25);
    c.start=20; c.ops=40; c.setup=240; c.fixedFee=30; c.support=20;
    auto full=path(c,42);
    assert(full.full==24 && full.need==0 && full.operatorCash==480 && full.platform==240);
    c.policy="rebate";
    auto rebate=path(c,42);
    assert(rebate.rebates==2400 && rebate.total==9600 && rebate.need==0);
    c.defaultRate=1;
    auto unpaid=path(c,42);
    assert(unpaid.need==9600 && unpaid.paidSeats==0 && unpaid.rebates==0);
}
