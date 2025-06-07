console.log("index.js loaded");

let selectedRange = null;
let confirmedTags = null;   // === 수정: 태그 저장
let calendar = null;

// 날짜 선택 캘린더 초기화
document.addEventListener("DOMContentLoaded", function () {
    const calendarEl = document.getElementById("calendar");
    calendar = new FullCalendar.Calendar(calendarEl, {
        initialView: "dayGridMonth",
        selectable: true,
        select: function (info) {
            const start_date = info.startStr;
            const end_date = info.endStr;
            selectedRange = { start_date, end_date };
            console.log("선택된 날짜:", start_date, "부터", end_date);
        },
    });
    calendar.render();

    const applyBtn = document.getElementById("applyBtn");
    applyBtn.disabled = false;

    applyBtn.addEventListener("click", function (event) {
        event.preventDefault();
        if (!selectedRange) {
            alert("먼저 날짜 범위를 선택하세요.");
            return;
        }

        fetch("http://127.0.0.1:8000/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken"),
            },
            body: JSON.stringify(selectedRange),
        })
        .then((response) => response.text())   // 날짜만 전송 시 텍스트 그대로
        .then((data) => {
            console.log("서버 응답:", data);
            addBotBox(data);
            applyBtn.disabled = true;
            calendar.unselect();
        })
        .catch((error) => {
            console.error("전송 에러:", error);
            alert("서버에 전송하는 중 오류가 발생했습니다.");
        });
    });
});

// 채팅 submit 이벤트 핸들러
const form = document.getElementById("chat-form");
form.addEventListener("submit", function (e) {
    e.preventDefault();
    sendMsg();
});

function sendMsg() {
  const input = document.getElementById("input");
  const msg = input.value.trim();
  if (!msg) return;

  // 1) 날짜가 선택되지 않았다면 먼저 날짜 선택 요구
  if (!selectedRange) {
    addUserBox(msg);
    addBotBox("먼저 여행 날짜를 선택해주세요!");
    input.value = "";
    return;
  }

  // 2) 입력 박스에 사용자 메시지 표시
  addUserBox(msg);
  input.value = "";

  // 3) “일정 짜줘” 요청인 경우 → 일정 생성
  if (/일정\s*짜줘/.test(msg)) {
    // 태그가 없으면 안내
    if (!confirmedTags || confirmedTags.length === 0) {
      addBotBox("여행 스타일을 입력해주세요!");
      return;
    }
    // 태그·날짜 모두 있으면 스트리밍 시작
    const payload = {
      message:    msg,
      start_date: selectedRange.start_date,
      end_date:   selectedRange.end_date,
      user_pref:  confirmedTags
    };
    fetchAndStreamSchedule(payload);
    return;
  }

  // 4) 그 외 메시지는 모두 태그 추출/갱신 모드
  fetch("/extract_tags/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCookie("csrftoken")
    },
    body: JSON.stringify({ message: msg })
  })
  .then(res => res.json())
  .then(data => {
    const oldTags = Array.isArray(confirmedTags) ? confirmedTags : [];
    confirmedTags = Array.from(new Set([...oldTags, ...data.tags]));
    addBotBox(`여행 스타일: ${confirmedTags.join(", ")}`);
    addBotBox("추가로 여행 스타일을 입력하거나, 일정을 원하시면 '일정 짜줘'를 입력해주세요!");
  })
  .catch(() => {
    addBotBox("태그를 정확히 추출하지 못했어요. 😥 조금 더 구체적으로 입력해 주세요! <br> 예: '자연 풍경을 좋아하고, 활동적인 걸 원해요'");
  });
}

// 스피너 토글
function showLoading(day) {
  const slot = document.getElementById("chat-spinner");
  slot.innerHTML = `
    <div class="spinner"></div>
    <div class="loading-text">${day}일차 일정 생성중입니다. 잠시만 기다려주세요...</div>
  `;
  slot.style.display = "flex";
}

function hideLoading() {
  const slot = document.getElementById("chat-spinner");
  slot.style.display = "none";
  slot.innerHTML = "";
}
function renderOneDay(daycnt,day) {
    const html = renderMultiDaySchedule(daycnt,[day]);
    addScheduleBox(html);
}

let dayCount = 0;

// 3) 스트리밍 호출 함수
async function fetchAndStreamSchedule(payload) {
    showLoading(1);
    try {
        const res = await fetch("http://127.0.0.1:8000/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken"),
            },
            body: JSON.stringify(payload),
        });
        const reader = res.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const parts = buffer.split("\n");
            buffer = parts.pop(); 

            for (const line of parts) {
                if (!line.trim()) continue;
                try {
                    const dayObj = JSON.parse(line);
                    dayCount++;
                    renderOneDay(dayCount,dayObj);
                    showLoading(dayCount + 1);
                } catch (e) {
                    console.error("라인 파싱 에러:", e, line);
                }
            }
        }
    } catch (e) {
        console.error("스트리밍 에러:", e);
        addBotBox("일정을 불러오는 중 오류가 발생했습니다.");
    } finally {
        hideLoading();
        dayCount = 0;
    }
}

// GPT JSON 일정 → HTML
// 1) JSON 수신 후 처리 
function handleJsonSchedule(data) {
    const days = data.schedules;
    if (!days.length) {
        addBotBox("Error: 일정 데이터가 없습니다.");
        return;
    }
    const html = renderMultiDaySchedule(days);
    addScheduleBox(html);
}

// 2) 다일정 렌더링
function renderMultiDaySchedule(daycnt,days) {
    return `
    <div class="multi-day-schedule">
      ${days.map((day, idx) => {
        const sch = day.schedule || {};
        const reason = sch.reason || "추천 루트 정보가 없습니다.";
        const slots = Array.isArray(sch.slots) ? sch.slots : [];

        return `
        <div class="day-block">
          <h2>Day ${daycnt} — ${day.date || "날짜 없음"}</h2>
          <p class="day-reason">${reason}</p>
          <ul class="slot-list">
            ${slots.map(slot => {
              const label = slot.label || "";
              const time = slot.time || "";
              const place = slot.place || "";
              const weather = slot.weather || "";
              const slotReason = slot.reason || "";
              const lunch = slot["점심식당"] || "";
              const dinner = slot["저녁식당"] || "";
              const infoLink = slot["식당정보"] !== "없음" ? slot["식당정보"] : "";

              return `
              <li class="slot-item">
                <img src="${slot.image||''}" alt="${place}" class="slot-img">
                <div class="slot-info">
                  <div class="slot-header">
                    <span class="slot-label">${label}</span>
                    <span class="slot-time">${time}</span>
                  </div>
                  <div class="slot-place">${place}</div>
                  ${weather ? `<div class="slot-weather">${weather}</div>` : ""}
                  ${slotReason ? `<div class="slot-reason">${slotReason}</div>` : ""}
                  ${label === "점심" && lunch ? `
                    <div class="slot-meal">
                      🍽 점심식당: ${lunch}<br>
                      ${infoLink ? `<a href="${infoLink}" target="_blank">상세정보 보기</a>` : ""}
                    </div>` : ""}
                  ${label === "저녁" && dinner ? `
                    <div class="slot-meal">
                      🍽 저녁식당: ${dinner}<br>
                      ${infoLink ? `<a href="${infoLink}" target="_blank">상세정보 보기</a>` : ""}
                    </div>` : ""}
                </div>
              </li>`;
            }).join("")}
          </ul>
        </div>`;
      }).join("")}
    </div>`;
}

function addScheduleBox(html) {
  const box = document.createElement("div");
  box.classList.add("box", "bot");  // 말풍선 스타일만 가져옴
  box.innerHTML = html;             // msg HTML 그대로
  document.getElementById("chatbox").appendChild(box);
}

// 박스 생성 util
function addUserBox(msg) {
    return addBox(msg, true);
}
function addBotBox(msg) {
  // 1) 박스 생성
  const box = addBox('', false);

  // 2) 프로필 이미지 엘리먼트
  const img = document.createElement('img');
  img.src = window.BOT_IMAGE_URL;
  img.alt = 'bot';
  img.classList.add('profile-img'); // 이미 정의된 CSS 클래스

  // 3) 메시지 컨테이너
  const content = document.createElement('div');
  content.classList.add('bot-content');
  content.innerHTML = msg;

  // 4) 박스에 이미지 + 텍스트 넣기
  box.appendChild(img);
  box.appendChild(content);

  return box;
}
function addBox(msg, type = true) {
    const box = document.createElement("div");
    box.classList.add("box");
    box.classList.add(type ? "user" : "bot");
    box.innerHTML = msg;
    document.getElementById("chatbox").appendChild(box);
    return box;
}

// CSRF 토큰 함수 
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();

            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// 초기 안내 메시지
window.addEventListener("DOMContentLoaded", () => {
    const msg = "안녕하세요! 여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.";
    addBotBox(msg);
});
