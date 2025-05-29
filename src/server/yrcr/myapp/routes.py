import itertools
from .distance import total_distance

def find_best_routes(candidates, coords, r):
    """
    후보 관광지 목록에서 r개 만큼을 뽑고(nCr) 각각의 관광지 조합에서, 최적의 방문 순서가 무엇인지 계산하여 리턴한다.
    candidates : 후보 관광지 목록
    coords : 관광지의 좌표 튜플 저장 배열(ex: coords[A] = A(lat,lon))

    20C4 : 후보 관광지 목록 20개에서 4개 만큼을 뽑는다.(4845개)
    r >= 5 일 땐 haversine 거리 사전 캐싱 필수. (연산 시간 이슈, 캐싱 없인 10 sec 넘어감)
    """
    results = []
    for comb in itertools.combinations(candidates,r):
        best_dist = float('inf')
        best_order = None
        for perm in itertools.permutations(comb):
            d = total_distance(perm, coords)
            if d < best_dist:
                best_dist = d
                best_order = perm
        results.append({
            'comb': comb,
            'best_order': best_order,
            'best_distance': best_dist
        })
    return results

def rank_routes(routes, picked ,alpha = 1.0, beta= 0.05):
    picked_set = set(picked)
    for r in routes:
        match_cnt = len(set(r["comb"]) & picked_set)
        r["match_cnt"] = match_cnt
        r["score"] = alpha * match_cnt - beta * r["best_distance"]
    return sorted(routes, key=lambda r: (-r["match_cnt"], r["best_distance"]))
