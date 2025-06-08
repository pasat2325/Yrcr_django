from .routes.distance import total_distance
from .greedy import greedy_route_order  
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

def rank_routes(routes, picked = [], alpha=1.0, beta=0.05):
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
    CANDIDATES = [
    "죽녹원", "광주천", "양림동펭귄마을", "우제길미술관",
    "국립아시아문화전당", "충장로", "예술의거리", "양림동역사문화마을",
    "광주호수생태원", "광주미술관", "전통문화관", "환벽당",
    "중외공원", "푸른길공원", "무등산국립공원", "비엔날레전시관",
    "광주폴리", "광주향교", "광주문화전당역", "메이홀"
    ]

    COORDS = {
    "죽녹원": (35.2788, 126.9994),
    "광주천": (35.1451, 126.9209),
    "양림동펭귄마을": (35.1356, 126.9111),
    "우제길미술관": (35.1342, 126.9102),
    "국립아시아문화전당": (35.1460, 126.9221),
    "충장로": (35.1467, 126.9197),
    "예술의거리": (35.1475, 126.9214),
    "양림동역사문화마을": (35.1351, 126.9108),
    "광주호수생태원": (35.1886, 126.9292),
    "광주미술관": (35.1864, 126.9287),
    "전통문화관": (35.1634, 126.9413),
    "환벽당": (35.1650, 126.9446),
    "중외공원": (35.1841, 126.9290),
    "푸른길공원": (35.1355, 126.9361),
    "무등산국립공원": (35.1438, 126.9992),
    "비엔날레전시관": (35.1855, 126.9272),
    "광주폴리": (35.1452, 126.9181),
    "광주향교": (35.1503, 126.9213),
    "광주문화전당역": (35.1459, 126.9217),
    "메이홀": (35.1399, 126.9127)
    }

    picked = ["광주향교"]  # ex: 사용자 선호 관광지

    routes = find_best_routes(CANDIDATES, COORDS, r=4)
    ranked_routes = rank_routes(routes, picked)

    for i, route in enumerate(ranked_routes[:10], 1):
        print(f"[{i}] 최적 경로: {route['best_order']}, "
              f"총 이동 거리: {route['best_distance']:.2f} km, "
              f"일치 개수: {route['match_cnt']}, "
              f"점수: {route['score']:.2f}")