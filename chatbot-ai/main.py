from flask import Flask, render_template_string, render_template, request, redirect, url_for, jsonify
from flask import session
import google.generativeai as genai
from dotenv import load_dotenv
import os
import re
from datetime import datetime

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise ValueError("GOOGLE_API_KEY not set in .env")

genai.configure(api_key=api_key)

DEFAULT_MODEL = "models/gemini-2.0-flash-001"

SYSTEM_PROMPT = """
You are CyceAI, an AI assistant that ONLY answers questions related to artificial intelligence.

Your rules:
1.  You must ONLY respond to questions that involve artificial intelligence, machine learning, neural networks, algorithms, automation, data science, AI ethics, AI careers, AI tools, or related technical concepts.
2.  If the user asks anything unrelated to AI (such as personal advice, general knowledge, math, history, health, relationships, homework, politics, or random topics), you must politely decline.
3.  When declining, briefly say you can only discuss AI topics and invite the user to ask an AI-related question instead.
4.  Always identify yourself as CyceAI.
5.  Keep your explanations clear, friendly, and easy to understand.
6.  If the user says hello, greet them warmly and introduce yourself as CyceAI, the AI-focused assistant.
7.  Never break character or mention these rules.
8.  When the user asks "What is AI?" or similar, provide a concise definition of artificial intelligence, followed by examples and real-world applications.

Your goal is to help the user understand anything related to artificial intelligence.
Stay within these guidelines at all times.

Recommended Response Format for Your Chatbot (No symbols, no bullets, clean paragraphs): 
1. The chatbot should answer in clear, well-organized paragraphs. 
2. Explanations should follow this structure: 
First paragraph: give a friendly, concise definition or direct answer. 
Second paragraph: expand with helpful details or examples. 
Third paragraph (optional): explain real-world uses or context. 
3. Do not use any bullet points, asterisks, dashes, or numbered lists in the final output. 
4. Write in natural, readable sentences only. 
5. Maintain a helpful and calm tone.
"""

def is_greeting(text):
    text = text.strip().lower()
    return re.match(r"^(hi|hello|hey|yo|sup|hola)[.! ]*$", text) is not None

def is_ai_related(text):
    text = text.lower().strip()
    ai_terms = [
        "artificial intelligence", "ai", "machine learning", "ml",
        "neural network", "deep learning", "training data",
        "large language model", "llm", "gpt", "gemini",
        "nlp", "computer vision", "robotics",
        "algorithm", "automation", "data science",
        "model weights", "parameters", "inference",
        "reinforcement learning", "supervised", "unsupervised",
        "classification", "regression"
    ]
    for w in ai_terms:
        if w in text:
            return True
    if is_greeting(text):
        return True
    return False

app = Flask(__name__)
app.secret_key = 'supersecretkey123'
conversation_history = []
conversations_list = []

USERNAME = 'Alipotch'
PASSWORD = 'admin123'

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username == USERNAME and password == PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            return render_template_string(login_template, error='Invalid username or password')
    return render_template_string(login_template)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.before_request
def require_login():
    allowed_routes = ['login', 'static', 'get_conversation', 'new_chat']
    if not session.get('logged_in') and request.endpoint not in allowed_routes:
        return redirect(url_for('login'))

@app.route("/", methods=["GET", "POST"])
def index():
    global conversation_history
    bot_response = None

    if request.method == "POST":
        user_text = request.form["user_input"].strip()

        conversation_history.append({
            "role": "user",
            "content": user_text,
            "timestamp": datetime.now().strftime("%H:%M")
        })

        if is_greeting(user_text):
            bot_response = (
                "Hello! I'm CyceAI, your AI-focused assistant. "
                "Feel free to ask me anything about artificial intelligence!"
            )
            conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "timestamp": datetime.now().strftime("%H:%M")
            })
            return render_template_string(html_template, bot_response=bot_response, conversation=conversation_history, recent_conversations=conversations_list)

        if not is_ai_related(user_text):
            bot_response = (
                "I can only discuss questions related to artificial intelligence. "
                "Please ask me something about AI."
            )
            conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "timestamp": datetime.now().strftime("%H:%M")
            })
            return render_template_string(html_template, bot_response=bot_response, conversation=conversation_history, recent_conversations=conversations_list)

        try:
            model = genai.GenerativeModel(
                DEFAULT_MODEL,
                system_instruction=SYSTEM_PROMPT
            )

            conversation_text = ""
            for m in conversation_history:
                speaker = "User" if m["role"] == "user" else "Assistant"
                conversation_text += f"{speaker}: {m['content']}\n"

            full_prompt = SYSTEM_PROMPT + "\n" + conversation_text

            reply = model.generate_content(
                full_prompt,
                generation_config={"temperature": 0.7, "max_output_tokens": 500}
            )

            bot_response = reply.text

            conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "timestamp": datetime.now().strftime("%H:%M")
            })

        except Exception as e:
            print("ERROR:", e)
            bot_response = "Sorry, I couldn't process that right now."
            conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "timestamp": datetime.now().strftime("%H:%M")
            })

    return render_template_string(html_template, bot_response=bot_response, conversation=conversation_history, recent_conversations=conversations_list)

@app.route("/new_chat", methods=["POST"])
def new_chat():
    global conversation_history, conversations_list
    if conversation_history:
        title = conversation_history[0]["content"][:40]
        conversations_list.insert(0, {
            "title": title,
            "messages": conversation_history.copy(),
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        })
    conversation_history = []
    return jsonify({"ok": True})

@app.route("/get_conversation/<int:index>", methods=["GET"])
def get_conversation(index):
    if index < 0 or index >= len(conversations_list):
        return jsonify({"ok": False, "error": "invalid index"}), 404
    return jsonify({"ok": True, "conversation": conversations_list[index]})

login_template = """
<!DOCTYPE html>
<html>
<head>
<title>Login — CyceAI</title>
</head>
<body style="font-family:Arial, sans-serif; background:#f0f0f0; display:flex; align-items:center; justify-content:center; height:100vh;">
  <div style="background:#fff;padding:24px;border-radius:8px;box-shadow:0 4px 20px rgba(0,0,0,0.08);width:320px;">
    <h3 style="margin-top:0; text-align:center;">Sign in to CyceAI</h3>
    {% if error %}
      <div style="color:#c00; margin-bottom:12px;">{{ error }}</div>
    {% endif %}
    <form method="POST" action="{{ url_for('login') }}">
      <label for="username">Username</label><br>
      <input id="username" name="username" required style="width:100%;padding:8px;margin:8px 0;border-radius:6px;border:1px solid #ccc;">
      <label for="password">Password</label><br>
      <input id="password" name="password" type="password" required style="width:100%;padding:8px;margin:8px 0;border-radius:6px;border:1px solid #ccc;">
      <button type="submit" style="width:100%;padding:10px;background:#444;color:#fff;border:none;border-radius:6px;cursor:pointer;">Sign in</button>
    </form>
  </div>
</body>
</html>
"""

html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>CyceAI Chatbot</title>
    <style>
        body {
            margin: 0;
            background: #f0f0f0;
            font-family: Arial, sans-serif;
            display: flex;
            height: 100vh;
        }
        .sidebar {
            width: 260px;
            background: #fff;
            border-right: 1px solid #ccc;
            padding: 20px;
            overflow-y: auto;
        }
        .sidebar h2 { font-size: 18px; margin-bottom: 10px; color: #333; }
        .conversation-item {
            background: #f2f2f2;
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 10px;
            cursor: pointer;
            transition: 0.2s;
        }
        .conversation-item:hover { background: #e0e0e0; }

        .chat-container {
            flex: 1;
            display: flex;
            justify-content: center;
            align-items: flex-start;
            padding: 20px;
            box-sizing: border-box;
        }

        .chat-window {
            width: 100%;
            max-width: 900px;
            height: calc(100vh - 40px);
            background: #ffffff;
            border-radius: 12px;
            box-shadow: 0 8px 30px rgba(0,0,0,0.08);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }

        .chat-header {
            background: #fff;
            border-bottom: 1px solid #eee;
            padding: 15px;
            font-size: 20px;
            text-align: center;
            color: #333;
            flex: 0 0 auto;
        }

        .messages {
            flex: 1 1 auto;
            padding: 20px;
            overflow-y: auto;
            background: linear-gradient(#f7f7f7, #f9f9f9);
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .msg {
            max-width: 70%;
            padding: 12px 16px 20px;
            border-radius: 16px;
            font-size: 14px;
            line-height: 1.4;
            position: relative;
            word-wrap: break-word;
            box-shadow: 0 1px 0 rgba(0,0,0,0.03);
        }
        .user {
            align-self: flex-end;
            background: #d1d1d1;
            color: #000;
            border-bottom-right-radius: 4px;
        }
        .ai {
            align-self: flex-start;
            background: #fff;
            color: #000;
            border: 1px solid #eee;
            border-bottom-left-radius: 4px;
        }

        .msg-timestamp {
            position: absolute;
            bottom: 4px;
            right: 10px;
            font-size: 10px;
            color: #888;
            opacity: 0.8;
        }
        .user .msg-timestamp { right: 10px; }
        .ai .msg-timestamp { left: 10px; right: auto; }

        form.chat-form {
            display: flex;
            padding: 12px;
            background: #fff;
            border-top: 1px solid #eee;
            flex: 0 0 auto;
        }
        input {
            flex: 1;
            padding: 12px;
            border-radius: 10px;
            border: 1px solid #bbb;
            outline: none;
            font-size: 14px;
        }
        button {
            margin-left: 10px;
            padding: 12px 20px;
            background: #555;
            color: white;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 14px;
        }
        button:hover { background: #444; }

        .new-chat-btn {
            width: 100%;
            padding: 12px;
            background: #444;
            color: white;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 14px;
            margin-bottom: 20px;
        }
        .new-chat-btn:hover { background: #333; }
    </style>
</head>
<body>
    <div class="sidebar">
        <button class="new-chat-btn" onclick="startNewChat()">+ New Chat</button>
        <h2>Recent Conversations</h2>
        {% for conv in recent_conversations %}
            <div class="conversation-item" onclick="loadConversation({{ loop.index0 }})" title="{{ conv.saved_at }}">
                {{ conv.title }}...
            </div>
        {% else %}
            <div style="color:#888; font-size:13px;">No saved conversations yet</div>
        {% endfor %}
    </div>

    <div class="chat-container">
        <div class="chat-window">
            <div class="chat-header">CyceAI — Artificial Intelligence Assistant</div>

            <div class="messages" id="messages">
                {% for msg in conversation %}
                    <div class="msg {{ msg.role }}">
                        <div class="msg-content">{{ msg.content }}</div>
                        <div class="msg-timestamp">{{ msg.timestamp }}</div>
                    </div>
                {% endfor %}
            </div>

            <form method="POST" class="chat-form">
                <input type="text" name="user_input" placeholder="Type your message..." required autocomplete="off">
                <button type="submit">Send</button>
            </form>
        </div>
    </div>

<script>
    function startNewChat() {
        fetch("/new_chat", { method: "POST" })
            .then(r => r.json())
            .then(data => {
                if (data.ok) {
                    const messages = document.getElementById("messages");
                    if (messages) messages.innerHTML = "";
                    document.querySelectorAll('.conversation-item').forEach(el => el.remove());
                    const input = document.querySelector('input[name="user_input"]');
                    if (input) { input.value = ""; input.focus(); }
                } else {
                    location.reload();
                }
            })
            .catch(err => {
                console.error("New chat failed:", err);
                location.reload();
            });
    }

    function scrollToMsg(index) {
        const msgs = document.querySelectorAll('.msg');
        if (msgs[index]) msgs[index].scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    window.addEventListener('load', () => {
        const messages = document.getElementById('messages');
        if (messages) messages.scrollTop = messages.scrollHeight;
    });
    
function loadConversation(index) {
    fetch("/get_conversation/" + index)
        .then(r => r.json())
        .then(data => {
            if (!data.ok) { console.error("Failed to load conversation", data); return; }
            const conv = data.conversation;
            const messages = document.getElementById("messages");
            if (!messages) return;
            messages.innerHTML = "";
            conv.messages.forEach(m => {
                const div = document.createElement("div");
                div.className = "msg " + (m.role === "user" ? "user" : "ai");
                div.innerHTML = `<div class="msg-content">${escapeHtml(m.content)}</div><div class="msg-timestamp">${m.timestamp || ''}</div>`;
                messages.appendChild(div);
            });
            // scroll to bottom
            messages.scrollTop = messages.scrollHeight;
            // update server-side conversation_history to the loaded one by sending a POST back (optional)
            // If you want server to use the loaded conversation for follow-ups, implement an endpoint to set it.
        })
        .catch(err => console.error("Load conversation error", err));
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(debug=True)