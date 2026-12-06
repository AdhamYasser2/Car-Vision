const chatbotToggle = document.getElementById("chatbotToggle");
const chatbotWindow = document.getElementById("chatbotWindow");
const closeChat = document.getElementById("closeChat");

const chatInput = document.getElementById("chatInput");
const sendMessage = document.getElementById("sendMessage");
const chatMessages = document.getElementById("chatMessages");


// Chat API Settings

// Same origin when Flask serves the site, local API when the HTML is opened
// straight from disk.
const CHAT_URL = window.location.protocol === "file:"
    ? "http://127.0.0.1:5001/api/v1/chat"
    : "/api/v1/chat";

// How many messages of history we send back with each question
const MAX_HISTORY = 6;

let history = [];
let waiting = false;


// Open Chatbot

chatbotToggle.addEventListener("click", function() {
    chatbotWindow.classList.toggle("hidden");
});


// Close Chatbot

closeChat.addEventListener("click", function() {
    chatbotWindow.classList.add("hidden");
});


// Display Message

function addMessage(message, sender) {

    let messageDiv = document.createElement("div");

    messageDiv.classList.add(sender + "-message");

    messageDiv.textContent = message;

    chatMessages.appendChild(messageDiv);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return messageDiv;

}


// Ask the backend (which talks to Gemini)

function askChatbot(message, replyBox) {

    fetch(CHAT_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: message, history: history })
    })
        .then(function(response) {
            return response.json().then(function(body) {
                if (!response.ok) {
                    throw new Error(body.error || "Request failed");
                }
                return body;
            });
        })
        .then(function(body) {
            replyBox.textContent = body.reply;
            history.push({ role: "user", text: message });
            history.push({ role: "model", text: body.reply });
            history = history.slice(-MAX_HISTORY);
        })
        .catch(function() {
            replyBox.textContent =
                "Sorry, I can't reach the assistant right now. Please try again in a moment.";
        })
        .then(function() {
            waiting = false;
            sendMessage.disabled = false;
            chatMessages.scrollTop = chatMessages.scrollHeight;
            chatInput.focus();
        });

}


// Send Message

function sendUserMessage() {

    let message = chatInput.value.trim();

    if (message === "" || waiting) {
        return;
    }

    addMessage(message, "user");

    chatInput.value = "";

    let replyBox = addMessage("...", "bot");

    waiting = true;
    sendMessage.disabled = true;

    askChatbot(message, replyBox);

}


// Send Button

sendMessage.addEventListener("click", sendUserMessage);


// Enter Key

chatInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        sendUserMessage();
    }

});


// Suggestion Buttons

document.querySelectorAll(".suggestion").forEach(function(button) {

    button.addEventListener("click", function() {

        chatInput.value = button.textContent;

        sendUserMessage();

    });

});
