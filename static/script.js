/* ==========================================================
   script.js — Frontend Interactivity for SMART CAMPUS AI
   Connects the webpage (index.html) to Flask (app.py)
   ========================================================== */

// Grab the HTML elements we need to control
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const clearChatBtn = document.getElementById("clear-chat-btn");
const quickChips = document.querySelectorAll(".chip");

// Save the initial welcome HTML so "Clear chat" can restore it
const welcomeMarkup = chatMessages.innerHTML;

/**
 * Scroll the chat box smoothly to the latest message.
 */
function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Create and display a student's chat bubble on the right side.
 */
function addUserMessage(text) {
  const article = document.createElement("article");
  article.className = "message user-message";

  const avatar = document.createElement("div");
  avatar.className = "avatar user-avatar";
  avatar.textContent = "You";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  const paragraph = document.createElement("p");
  paragraph.textContent = text; // Safe text rendering
  bubble.appendChild(paragraph);

  article.appendChild(avatar);
  article.appendChild(bubble);
  chatMessages.appendChild(article);
  scrollToBottom();
}

/**
 * Show the animated three-dot "typing..." bubble while waiting for Flask.
 */
function showTypingIndicator() {
  const article = document.createElement("article");
  article.className = "message bot-message";
  article.id = "typing-indicator";

  const avatar = document.createElement("div");
  avatar.className = "avatar bot-avatar";
  avatar.textContent = "AI";

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = `<div class="typing-dots" aria-label="Thinking"><span></span><span></span><span></span></div>`;

  article.appendChild(avatar);
  article.appendChild(bubble);
  chatMessages.appendChild(article);
  scrollToBottom();
}

function removeTypingIndicator() {
  const indicator = document.getElementById("typing-indicator");
  if (indicator) {
    indicator.remove();
  }
}

/**
 * Send student feedback (helpful: true/false + optional comment) to Flask.
 */
async function sendFeedback(payload, container) {
  try {
    const response = await fetch("/api/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error("Could not save feedback.");
    }

    container.innerHTML = "";
    const savedNote = document.createElement("span");
    savedNote.className = "feedback-saved";
    savedNote.textContent = "Thanks! Your feedback was recorded.";
    container.appendChild(savedNote);
  } catch (error) {
    const errNote = document.createElement("span");
    errNote.className = "hint-text";
    errNote.textContent = "Could not save feedback right now.";
    container.appendChild(errNote);
  }
}

/**
 * Display the chatbot's answer bubble with match metadata and feedback buttons.
 */
function addBotMessage(questionAsked, data) {
  const article = document.createElement("article");
  article.className = "message bot-message";

  const avatar = document.createElement("div");
  avatar.className = "avatar bot-avatar";
  avatar.textContent = "AI";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  // Main answer text
  const answerText = document.createElement("p");
  answerText.textContent = data.answer;
  bubble.appendChild(answerText);

  // Small info tags (Category, Confidence %, Mode)
  const metaRow = document.createElement("div");
  metaRow.className = "meta-row";

  if (data.category) {
    const catTag = document.createElement("span");
    catTag.className = "meta-tag";
    catTag.textContent = data.category;
    metaRow.appendChild(catTag);
  }

  if (typeof data.confidence === "number") {
    const percent = Math.round(data.confidence * 100);
    const scoreSpan = document.createElement("span");
    scoreSpan.textContent = `Match: ${percent}%`;
    metaRow.appendChild(scoreSpan);
  }

  if (data.mode) {
    const modeSpan = document.createElement("span");
    modeSpan.textContent =
      data.mode === "ai" ? "• AI Semantic" : "• Offline Fallback";
    metaRow.appendChild(modeSpan);
  }

  bubble.appendChild(metaRow);

  // Feedback section: thumbs up / thumbs down
  const feedbackContainer = document.createElement("div");
  const feedbackRow = document.createElement("div");
  feedbackRow.className = "feedback-row";

  const label = document.createElement("span");
  label.textContent = "Was this helpful?";

  const yesBtn = document.createElement("button");
  yesBtn.type = "button";
  yesBtn.className = "feedback-btn";
  yesBtn.textContent = "👍 Yes";

  const noBtn = document.createElement("button");
  noBtn.type = "button";
  noBtn.className = "feedback-btn";
  noBtn.textContent = "👎 No";

  // Clicking "Yes" immediately saves positive feedback
  yesBtn.addEventListener("click", () => {
    yesBtn.classList.add("selected");
    yesBtn.disabled = true;
    noBtn.disabled = true;
    sendFeedback(
      {
        question: questionAsked,
        answer: data.answer,
        faq_id: data.faq_id,
        helpful: true,
        comment: "",
      },
      feedbackContainer
    );
  });

  // Clicking "No" opens a small optional comment box before saving
  noBtn.addEventListener("click", () => {
    noBtn.classList.add("selected");
    yesBtn.disabled = true;
    noBtn.disabled = true;

    const commentBox = document.createElement("div");
    commentBox.className = "feedback-comment-box";

    const commentInput = document.createElement("input");
    commentInput.type = "text";
    commentInput.placeholder = "Optional: What information was missing?";
    commentInput.maxLength = 300;

    const submitBtn = document.createElement("button");
    submitBtn.type = "button";
    submitBtn.className = "feedback-submit";
    submitBtn.textContent = "Send";

    submitBtn.addEventListener("click", () => {
      sendFeedback(
        {
          question: questionAsked,
          answer: data.answer,
          faq_id: data.faq_id,
          helpful: false,
          comment: commentInput.value.trim(),
        },
        feedbackContainer
      );
    });

    commentBox.appendChild(commentInput);
    commentBox.appendChild(submitBtn);
    feedbackContainer.appendChild(commentBox);
    commentInput.focus();
    scrollToBottom();
  });

  feedbackRow.appendChild(label);
  feedbackRow.appendChild(yesBtn);
  feedbackRow.appendChild(noBtn);
  feedbackContainer.appendChild(feedbackRow);
  bubble.appendChild(feedbackContainer);

  article.appendChild(avatar);
  article.appendChild(bubble);
  chatMessages.appendChild(article);
  scrollToBottom();
}

/**
 * Send a question to Flask (/api/chat) and display the reply.
 */
async function askChatbot(question) {
  const cleaned = question.trim();
  if (!cleaned) return;

  addUserMessage(cleaned);
  userInput.value = "";
  userInput.disabled = true;
  sendBtn.disabled = true;
  showTypingIndicator();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: cleaned }),
    });

    if (!response.ok) {
      throw new Error("Server returned an error.");
    }

    const data = await response.json();
    removeTypingIndicator();
    addBotMessage(cleaned, data);
  } catch (error) {
    removeTypingIndicator();
    addBotMessage(cleaned, {
      answer:
        "Oops! I could not connect to the server. Make sure app.py is running in your terminal.",
      category: "Connection Error",
      confidence: null,
      faq_id: null,
      mode: null,
    });
  } finally {
    userInput.disabled = false;
    sendBtn.disabled = false;
    userInput.focus();
  }
}

// Listen for form submission (clicking Send or pressing Enter)
chatForm.addEventListener("submit", (event) => {
  event.preventDefault(); // Stop the page from refreshing
  askChatbot(userInput.value);
});

// Listen for clicks on the quick-question chip buttons
quickChips.forEach((chip) => {
  chip.addEventListener("click", () => {
    const question = chip.getAttribute("data-question");
    if (question) {
      askChatbot(question);
    }
  });
});

// Reset conversation back to the welcome bubble
clearChatBtn.addEventListener("click", () => {
  chatMessages.innerHTML = welcomeMarkup;
  userInput.focus();
});
