console.log("index.js loaded");

let selectedRange = null;
let confirmedTags   = null;   // === 수정: 태그 저장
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

    addUserBox(msg);
    input.value = "";

    const payload = {
        message: msg,
        start_date: selectedRange?.start_date || null,
        end_date: selectedRange?.end_date || null,
    };

    fetch("http://127.0.0.1:8000", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
        },
        body: JSON.stringify(payload),
    })
        // === 수정 사항: JSON vs 텍스트 스트림 둘 다 처리 =========
        .then((res) => {
            const contentType = res.headers.get("Content-Type") || "";
            if (contentType.includes("application/json")) {
                return res.json().then(handleJsonSchedule);
            } else {
                // 계속 스트림으로 올 수도 있으므로 기존 로직 유지
                const reader = res.body.getReader();
                const decoder = new TextDecoder("utf-8");
                const botBox = addBotBox("");
                function readChunk() {
                    return reader.read().then(({ done, value }) => {
                        if (done) return;
                        const chunk = decoder.decode(value, { stream: true });
                        botBox.innerText += chunk;
                        return readChunk();
                    });
                }
                return readChunk();
            }
        })
        .catch((err) => {
            console.error(err);
            addBotBox("에러가 발생했습니다.");
        });
}

// GPT JSON 일정 → HTML ==========================
function handleJsonSchedule(data) {
    if (data.status !== "schedule_generated") {
        addBotBox("Error: 일정 생성 실패");
        return;
    }
    const html = renderSchedule(data.schedule);
    addBotBox(html);      // HTML 삽입
}

function renderSchedule(s){
  return `
    <div class="schedule-card">
      <h3>추천 루트:</h3>
      <p>${s.reason}</p>
      <ul>
        ${s.slots.map(sl => `
          <li>
            <img src="${sl.image}" class="slot-img" alt="${sl.place}">
            <div class="slot-text">
              <b>${sl.label}</b> (${sl.time})<br>
              ${sl.place}<br>
              ${sl.weather || ""}<br>
              ${sl.reason || ""}<br>
              ${
                sl.label === "점심" && sl["점심식당"]
                  ? `근처식당: ${sl["점심식당"]}<br>상세정보: <a href="${sl["식당정보"]}" target="_blank">${sl["식당정보"]}</a><br>`
                  : ""
              }
              ${
                sl.label === "저녁" && sl["저녁식당"]
                  ? `근처식당: ${sl["저녁식당"]}<br>상세정보: <a href="${sl["식당정보"]}" target="_blank">${sl["식당정보"]}</a><br>`
                  : ""
              }
            </div>
          </li>`).join("")}
      </ul>
    </div>`;
}

// 박스 생성 util
function addUserBox(msg) {
    return addBox(msg, true);
}
function addBotBox(msg) {
    return addBox(msg, false);
}
function addBox(msg, type = true) {
    const box = document.createElement("div");
    box.classList.add("box");
    box.classList.add(type ? "user" : "bot");
    // === 수정 사항: HTML 렌더링 위해 innerHTML 사용 ===========
    box.innerHTML = msg;
    // === 수정 사항 끝 =========================================
    document.getElementById("chatbox").appendChild(box);
    return box;
}

// CSRF 토큰 함수 (변경 없음)
function getCookie(name) { /* … (생략) … */ }

// 초기 안내 메시지
window.addEventListener("DOMContentLoaded", () => {
    const msg = "안녕하세요! 여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.";
    addBotBox(msg);
});
