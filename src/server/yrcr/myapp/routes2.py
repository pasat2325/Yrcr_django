from distance import total_distance
from greedy import greedy_route_order  
import itertools

def find_best_routes(candidates, coords, r):
    """
    후보 관광지 목록에서 r개만큼을 뽑고 (nCr),
    각 조합에 대해 greedy 방식으로 최적 방문 순서를 찾는다.

    candidates : 후보 관광지 목록
    coords     : 관광지 좌표 (ex: coords['A'] = (lat, lon))
    r          : 조합 당 관광지 수 (ex: 4)

    반환: 각 루트에 대해 {'comb': 조합, 'best_order': 순서, 'best_distance': 총 거리}
    """
    results = []

    for comb in itertools.combinations(candidates, r):  
        route = greedy_route_order(comb, coords)       
        dist = total_distance(route, coords)
        results.append({
            'comb': comb,
            'best_order': route,
            'best_distance': dist
        })

    return results

def rank_routes(routes, picked, alpha=1.0, beta=0.05):
    """
    주어진 루트 목록을 사용자 선호 장소와의 일치도 + 이동 거리 기준으로 랭킹.

    picked : 사용자 선호 관광지 리스트
    alpha  : 선호 장소 일치 시 부여할 가중치
    beta   : 이동 거리 페널티 가중치

    """
    picked_set = set(picked)

    for r in routes:
        comb_set = set(r.get("comb", []))
        match_cnt = len(comb_set & picked_set)
        r["match_cnt"] = match_cnt
        r["score"] = alpha * match_cnt - beta * r.get("best_distance", float('inf'))

    return sorted(routes, key=lambda r: (-r["score"], r["best_distance"]))


if __name__ == '__main__':
    candidates = [
    'A', 'B', 'C', 'D', 'E',
    'F', 'G', 'H', 'I', 'J',
    'K', 'L', 'M', 'N', 'O',
    'P', 'Q', 'R', 'S', 'T'
    ]

    coords = {
    'A': (35.10, 126.90),
    'B': (35.11, 126.88),
    'C': (35.13, 126.89),
    'D': (35.12, 126.91),
    'E': (35.14, 126.92),
    'F': (35.15, 126.93),
    'G': (35.16, 126.94),
    'H': (35.17, 126.95),
    'I': (35.18, 126.96),
    'J': (35.19, 126.97),
    'K': (35.20, 126.98),
    'L': (35.09, 126.91),
    'M': (35.08, 126.92),
    'N': (35.07, 126.93),
    'O': (35.06, 126.94),
    'P': (35.05, 126.95),
    'Q': (35.04, 126.96),
    'R': (35.03, 126.97),
    'S': (35.02, 126.98),
    'T': (35.01, 126.99),
    }

    picked = ['B', 'C', 'E']  # ex: 사용자 선호 관광지

    routes = find_best_routes(candidates, coords, r=5)
    ranked_routes = rank_routes(routes, picked)

    for i, route in enumerate(ranked_routes[:10], 1):
        print(f"[{i}] 최적 경로: {route['best_order']}, "
              f"총 이동 거리: {route['best_distance']:.2f} km, "
              f"일치 개수: {route['match_cnt']}, "
              f"점수: {route['score']:.2f}")