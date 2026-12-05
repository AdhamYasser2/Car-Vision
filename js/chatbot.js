const chatbotToggle = document.getElementById("chatbotToggle");
const chatbotWindow = document.getElementById("chatbotWindow");
const closeChat = document.getElementById("closeChat");

const chatInput = document.getElementById("chatInput");
const sendMessage = document.getElementById("sendMessage");
const chatMessages = document.getElementById("chatMessages");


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

}


// Send Message

function sendUserMessage() {

    let message = chatInput.value.trim();

    if (message === "") {
        return;
    }

    addMessage(message, "user");

    chatInput.value = "";

    // Temporary response until Gemini is connected

    setTimeout(function() {

        addMessage(
            "Thanks for your question! Gemini AI will be connected soon.",
            "bot"
        );

    }, 700);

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