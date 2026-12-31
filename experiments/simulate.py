"""DutchOffice • paired synthetic seat allocation and cash stress test."""
import argparse
from pathlib import Path
import numpy as np

POLICIES = ('무작위', '선호 우선', '구역 일치 필수')


def rent_due(n, previous_full, grace=True):
    """Thousands of KRW. Only the first snapshot after full gets grace."""
    if np.any((n < 0) | (n > 20) | (n != np.floor(n))):
        raise ValueError('expected 0..20 occupied desks')
    rate = np.where((n == 20) | (previous_full & grace), 200,
                    np.where(n >= 16, 250, 300))
    return n * rate


def simulate(arrivals, penalty, runs=10000, months=24, seed=1201):
    if not (0 <= penalty <= .95 and 0 <= arrivals <= 100 and runs > 0 and months > 0):
        raise ValueError('invalid scenario')
    rng = np.random.default_rng(seed)
    rooms = np.repeat([1, 2], 10).reshape(1, 1, 20)
    seats = np.zeros((3, runs, 20), np.int8)
    seats[:] = rooms
    seats[:, :, 8:10] = seats[:, :, 18:] = 0
    totals = np.zeros((3, runs, 6))
    full = np.zeros((3, runs), bool)
    balance = np.zeros((3, runs), int)
    trough = balance.copy()
    for _ in range(months):
        # Identical seat-level draws and candidate profiles across policies.
        leave = ((rng.random((1, runs, 20)) < .05 + penalty * (seats != rooms))
                 & (seats != 0))
        seats[leave] = 0
        requests = rng.poisson(arrivals, runs)
        for i in range(requests.max()):
            profile = rng.integers(1, 3, (1, runs, 1))
            tie = rng.random((1, runs, 20))
            idx = np.where(requests > i)[0]
            vacant = seats[:, idx] == 0
            fit = rooms == profile[:, idx]
            score = vacant * (tie[:, idx] + 1) + np.array([0, 2, 2])[:, None, None] * (vacant & fit)
            chosen = score.argmax(axis=2)
            accept = vacant.any(axis=2)
            accept[2] = (vacant[2] & fit[0]).any(axis=1)
            a, b = np.nonzero(accept)
            seats[a, idx[b], chosen[a, b]] = profile[0, idx[b], 0]
        n = (seats != 0).sum(axis=-1)
        mismatch = ((seats != 0) & (seats != rooms)).sum(axis=-1)
        collected = rent_due(n, full)
        discount = rent_due(n, full, False) - collected
        full = n == 20
        balance += collected - 4000
        trough = np.minimum(trough, balance)
        totals += np.stack([n, mismatch, leave.sum(axis=-1), full,
                            collected < 4000, discount], axis=-1)
    means = totals.mean(axis=1) / months * [1, 1, 12, 100, 100, .1]
    return np.column_stack([means, np.percentile(-trough, 95, axis=1) / 10])


def report(runs=10000, seed=1201):
    rows = ['# 더치오피스 · 합성 시뮬레이션', '',
            f'조건당 {runs:,}경로 × 4조건 × 24개월. 각 경로에 세 정책을 짝지어 비교했다. 시드 {seed}.',
            '실측 데이터와 지불 의사 검증은 없다. 해석과 한계는 [실험계획](../docs/VALIDATION.md)을 참고한다.', '',
            '|신청/월|불일치 추가 퇴점률|배정|평균 인원|불일치 인원|연 퇴점|만실 월 %|월세 미달 월 %|월 유예 할인액(만원)|필요 초기잔액 P95(만원)|',
            '|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for rate in (2, 4):
        for penalty in (0, .1):
            result = simulate(rate, penalty, runs, seed=seed)
            for name, metrics in zip(POLICIES, result):
                rows.append(f'|{rate}|{100*penalty:.0f}%p|{name}|' +
                            '|'.join(f'{v:.2f}' for v in metrics) + '|')
    rows += ['', '필요 초기잔액은 각 경로에서 월세 분담금만 적립한 뒤 월 400만원을 지출할 때의 최대 누적 부족액이다. P95는 그 값의 95백분위다. 운영비·관리비·체납·공사비·보증금·플랫폼 매출은 제외한다.']
    return '\n'.join(rows) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs', type=int, default=10000)
    parser.add_argument('--seed', type=int, default=1201)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = report(args.runs, args.seed)
    if args.output:
        args.output.write_text(result, encoding='utf-8')
    else:
        print(result, end='')
