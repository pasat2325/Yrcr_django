from haversine import haversine

def greedy_route_order(places, coords):
    """
    greedy 하게 방문 순서를 정한다.
    - 시작점은 첫 관광지 (places[0]) 고정
    - 그 다음은 항상 현재 위치에서 가장 가까운 관광지로 이동

    places: 방문할 관광지 목록 (예: ('A', 'B', 'C', 'D'))
    coords: (위도, 경도)
    """
    if not places:
        return []

    start = places[0]
    unvisited = set(places[1:])  # 시작 지점은 고정
    route = [start]

    while unvisited:
        last = route[-1]
        next_place = min(unvisited, key=lambda p: haversine(coords[last], coords[p], unit='km'))
        route.append(next_place)
        unvisited.remove(next_place)

    return route

