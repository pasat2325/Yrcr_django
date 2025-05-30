from haversine import haversine #구면 상 두 지점에서의 거리 계산 공식
# 추후 캐싱 필요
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
