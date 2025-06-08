
# step1.프로젝트에 필요한 패키지 불러오기
from bs4 import BeautifulSoup as bs
import requests
import pandas as pd

# Django ORM 사용 준비
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'yrcr.settings')
django.setup()


# step2. 검색할 키워드 입력

# query = input('입력할 데이터: ')

# step3. 입력받은 query가 포함된 url 주소(네이버 뉴스 검색 결과 페이지) 저장

url = 'https://dmgj.kr/event.es?mid=a10308000000'


# step4. requests 패키지를 이용해 'url'의 html 문서 가져오기

response = requests.get(url)

html_text = response.text


# step5. beautifulsoup 패키지로 파싱 후, 'soup' 변수에 저장

soup = bs(response.text, 'html.parser')

# step6.뉴스 제목 텍스트 추출

news_titles = soup.select("strong.title")
titles=[]
for i in news_titles:
    title = i.get_text()
    titles.append(title)


news_dates = soup.select("span.period")
date=[]
for i in news_dates:
    title = i.get_text()
    date.append(title)


news_place = soup.select("span.place")
places=[]
for i in news_place:
    title = i.get_text()
    places.append(title)

 # 이미지 URL 리스트
img_urls = []

# 모든 이미지 태그를 찾고, 이미지의 src 속성 값 추출
for img in soup.find_all('img'):
    img_url = img.get('src')
    if img_url:
        # 절대 경로로 변환 (상대 경로일 경우)
        if not img_url.startswith('http'):
            img_url = 'https://dmgj.kr/'+ img_url
         # '2025'가 포함된 이미지 URL만 필터링
        if '2025' in img_url:
            img_urls.append(img_url)

# 행사 세부사항 링크 크롤
links = []

for a_tag in soup.find_all("a",class_='pic',href=True):  # 모든 <a> 태그에서 href 속성 추출
    link = a_tag.get("href")
    if link:
            # 절대 경로로 변환 (상대 경로일 경우)
        if not link.startswith('http'):
            link = url + link
        links.append(link)


df = pd.DataFrame(zip(titles, places, date, img_urls, links), columns=['title', 'place', 'date', 'img_url', 'link'])
print(df)


from myapp.models import exhibition_db

for _, row in df.iterrows():
    exhibition_db.objects.get_or_create(
        title=row['title'],
        place = row['place'],
        new_date = row['date'],
        img_url = row['img_url'],
        description = row['link']
        
    )
print("데이터프레임의 모든 데이터가 exhibition_db에 저장되었습니다.")
