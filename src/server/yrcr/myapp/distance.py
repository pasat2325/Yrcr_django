from haversine import haversine #구면 상 두 지점에서의 거리 계산 공식
from typing import List,Dict,Any
import itertools
import time

def total_distance(order,coords):
    """
    주어진 방문 순서로 관광지를 방문할 때, 총 이동 경로를 리턴한다.
    order : 방문 순서 (ex: A, C, B)
    coords : 관광지의 좌표 튜플 저장 배열(ex: coords[A] = A(lat,lon))
    """

    distance = 0.0
    for i in range(len(order) - 1):
        start, end = order[i], order[i + 1]
        distance += haversine(coords[start],coords[end], unit = 'km') # 단위는 Km
    return distance


def find_best_routes(candidates, coords, r = 4):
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

def rank_routes(routes: List[Dict[str, Any]], picked: List[str], alpha: float = 1.0, beta: float = 0.05) -> List[Dict[str, Any]]:
    """사용자 선택 관광지 반영하여 코스 랭킹

    picked : 사용자 선택 후보군
    alpha : 선택 관광지 포함 개수 가중치
    beta : 총 이동 거리 패널티
    routes : 최적 방문 순서 저장 리스트트

    score = alpha * 포함개수 - beta * 거리(km)  
    -> 포함 개수 우선, 동일하면 거리 짧은 순
    """
    picked_set = set(picked)
    for r in routes:
        match_cnt = len(set(r["comb"]) & picked_set)
        r["match_cnt"] = match_cnt
        r["score"] = alpha * match_cnt - beta * r["best_distance"]
    return sorted(routes, key=lambda x: (-x["match_cnt"], x["best_distance"]))



if __name__ == "__main__":
    candidates = [
    'A', 'B', 'C', 'D', 'E',
    'F', 'G', 'H', 'I', 'J',
    'K', 'L', 'M', 'N', 'O',
    'P', 'Q', 'R', 'S', 'T'
    ]

    coords = {
    'A': (35.1600, 126.9127),  # 광주역
    'B': (35.1765, 126.8943),  # 국립광주박물관
    'C': (35.1776, 126.8949),  # 광주비엔날레전시관
    'D': (35.1458, 126.9173),  # 펭귄마을
    'E': (35.1446, 126.9161),  # 양림동역사문화마을
    'F': (35.1761, 126.8958),  # 중외공원
    'G': (35.1470, 126.9230),  # 518기념공원
    'H': (35.1390, 126.7933),  # 송정역시장
    'I': (35.1391, 126.7913),  # 광주송정역
    'J': (35.1396, 126.8071),  # 광주공항
    'K': (35.1685, 126.9369),  # 전통문화관
    'L': (35.1598, 126.9894),  # 무등산국립공원
    'M': (35.1481, 126.9168),  # 충장로
    'N': (35.1502, 126.9139),  # 사직공원
    'O': (35.1745, 126.9093),  # 전남대학교
    'P': (35.1589, 126.8887),  # 광주학생독립운동기념관
    'Q': (35.1479, 126.9159),  # 광주예술의거리
    'R': (35.1388, 126.8536),  # 운천저수지
    'S': (35.1989, 126.8913),  # 우치공원동물원
    'T': (35.1861, 127.0060),  # 광주호호수생태원
    }
    
    start_time = time.time()
    routes = find_best_routes(candidates, coords, r=5)
     # ex: 사용자가 ['A','C','D'] 선택
    picked=['A', 'P', 'G']
    ranked = rank_routes(routes, picked)

    end_time = time.time()
    elapsed = end_time - start_time

    """
    for route in routes:
        print(f"관광지 조합: {route['comb']} | 최적 방문 순서: {route['best_order']} | 거리: {route['best_distance']:.2f} km")
    """
    
    print("사용자 선택 후보군: ")
    for p in picked:
        print(f"{p}", end= ' ')
    print("")

    for r in ranked[:10]:
        print(f"관광지 조합: {r['comb']} | 최적 방문 순서: {r['best_order']} | 포함수: {r['match_cnt']} | 거리: {r['best_distance']:.2f} km")

    print(f"\n총 연산 시간: {elapsed:.2f}초")