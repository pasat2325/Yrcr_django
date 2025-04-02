// form에 리스너 연결
const form = document.getElementById("chat-form");
form.addEventListener("submit", function (e) {
    console.log("submit");
    e.preventDefault();
    sendMsg();
});

function sendMsg() {
    const input = document.getElementById("input");
    const msg = input.value;
    if (msg) {
        addUserBox(msg);
        input.value = "";

        var rand = Math.floor(Math.random() * 1000);
        addBotBox("Hello! Your random number is " + rand);
    }
}

function addUserBox(msg) {
    addBox(msg, true);
}

function addBotBox(msg) {
    addBox(msg, false);
}

function addBox(msg, type = true) {
    const box = document.createElement("div");
    box.classList.add("box");
    box.classList.add(type ? "user" : "bot");
    box.innerText = msg;
    document.getElementById("chatbox").appendChild(box);
}
