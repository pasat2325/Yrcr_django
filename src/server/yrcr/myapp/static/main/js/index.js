// form에 리스너 연결
const form = document.getElementById("chat-form");
form.addEventListener("submit", function (e) {
    console.log("submit");
    e.preventDefault();
    sendMsg();
});

function sendMsg() {
    const input = document.getElementById("input");
    const msg = input.value.trim();
    if (msg) {
        addUserBox(msg); 
        input.value = "";

        fetch("http://127.0.0.1:8000", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({message:msg}),
        })
        .then(res=>{
            console.log("Response 객체 전체:",res);
            return res.json()

        })
        .then(data=> {
            addBotBox("Hello! Your random number is " + data.random_number);
            addBotBox("random number was genereated from server.");
        })
        .catch(err=>{
            addBotBox("Error");
        });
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
