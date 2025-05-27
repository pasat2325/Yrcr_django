// form에 리스너 연결
console.log("index.js loaded");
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
        .then(res => {
            const reader = res.body.getReader();  
            const decoder = new TextDecoder("utf-8");
            const botBox = addBotBox(""); 
        
            function readChunk() {
                return reader.read().then(({ done, value }) => {
                    if (done) {
                        return;
                    }
                    const chunk = decoder.decode(value, { stream: true });
                    botBox.innerText += chunk;
                    return readChunk();
                });
            }
        
            return readChunk();
        })
        .catch(err => {
            addBotBox("Error");
        });
    }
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
