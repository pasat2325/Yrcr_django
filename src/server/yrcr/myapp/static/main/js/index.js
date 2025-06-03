console.log("index.js loaded");

let selectedRange = null;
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
            selectedRange = {
                start_date,
                end_date,
            };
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
            .then((response) => response.text())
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
    /*
    if (!selectedRange) {
        alert("먼저 날짜를 선택하세요.");
        return;
    }*/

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
        .then((res) => {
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
        })
        .catch((err) => {
            console.error(err);
            addBotBox("에러가 발생했습니다.");
        });
}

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
    box.innerText = msg;
    document.getElementById("chatbox").appendChild(box);
    return box;
}

// CSRF 토큰 함수
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
window.addEventListener("DOMContentLoaded", () => {
  const msg = "안녕하세요! 여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.";
  addBotBox(msg);  // 기존 함수 사용
});
