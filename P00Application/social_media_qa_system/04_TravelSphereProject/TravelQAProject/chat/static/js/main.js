class Selector {
    static CHAT = "chatbox";
    static FORM = "messageForm";
    static MESSAGE = "message";
    static STATUS = "requestStatus";
    static NEW_CHAT = "newConversationButton";
    static ANALYSIS = "shareButton";
    static MODEL = "modelButton";
    static MODEL_LIST = "modelSelection";
    static MODEL_ITEM = ".modelSelectionButton";
    static TALK = "talk";
    static PICTURE = "picture";
    static UPLOAD = "image-upload";
}


class Api {
    static RESPONSE = "/api/get_response/";
    static ANALYSIS = "/analysis/";
    static POST = "POST";
    static CONTENT_TYPE = "Content-Type";
    static JSON = "application/json";
    static CSRF_HEADER = "X-CSRFToken";
    static CSRF_META = "meta[name='csrf-token']";
    static INPUT_TYPE = "input_type";
    static MODEL = "model";
    static DATA = "data";
    static RESPONSE_KEY = "response";
    static MESSAGE = "message";
}


class InputType {
    static TEXT = "text_input";
    static SPEECH = "speech_input";
    static IMAGE = "image_input";
}


class ImageRule {
    static MAX_BYTES = 4 * 1024 * 1024;
    static TYPES = new Set(["image/png", "image/jpeg", "image/webp", "image/gif"]);
}


class ModelType {
    static RETRIEVAL = "retrieval_model";
    static MACHINE_LEARNING = "ml_model";
    static FINE_TUNING = "fine_tuning_model";
    static LABELS = new Map([
        [ModelType.RETRIEVAL, "检索"],
        [ModelType.MACHINE_LEARNING, "机器学习"],
        [ModelType.FINE_TUNING, "模型微调"],
    ]);
}


class ChatApp {
    constructor() {
        this.model = ModelType.RETRIEVAL;
        this.chat = document.getElementById(Selector.CHAT);
        this.form = document.getElementById(Selector.FORM);
        this.message = document.getElementById(Selector.MESSAGE);
        this.status = document.getElementById(Selector.STATUS);
        this.modelButton = document.getElementById(Selector.MODEL);
        this.modelList = document.getElementById(Selector.MODEL_LIST);
        this.upload = document.getElementById(Selector.UPLOAD);
        this.csrf = document.querySelector(Api.CSRF_META)?.content || "";
    }

    start() {
        this.form.addEventListener("submit", (event) => this.sendText(event));
        document.getElementById(Selector.NEW_CHAT).addEventListener("click", () => this.clear());
        document.getElementById(Selector.ANALYSIS).addEventListener("click", () => window.location.assign(Api.ANALYSIS));
        this.modelButton.addEventListener("click", () => this.toggleModels());
        document.querySelectorAll(Selector.MODEL_ITEM).forEach((button) => {
            button.addEventListener("click", () => this.selectModel(button.dataset.model));
        });
        document.getElementById(Selector.TALK).addEventListener("click", () => this.listen());
        document.getElementById(Selector.PICTURE).addEventListener("click", () => this.upload.click());
        this.upload.addEventListener("change", () => this.sendImage());
        this.updateModelLabel();
    }

    async sendText(event) {
        event.preventDefault();
        const text = this.message.value.trim();
        if (!text) {
            this.setStatus("请输入问题。", true);
            return;
        }
        this.addText(text, "user-message");
        this.message.value = "";
        await this.ask(InputType.TEXT, text);
        this.message.focus();
    }

    async sendImage() {
        const file = this.upload.files?.[0];
        if (!file) return;
        try {
            if (!ImageRule.TYPES.has(file.type)) throw new Error("仅支持 PNG、JPEG、WebP 或 GIF 图片。");
            if (file.size > ImageRule.MAX_BYTES) throw new Error("图片不能超过 4 MiB。");
            const data = await this.read(file);
            this.addImage(data);
            await this.ask(InputType.IMAGE, data);
        } catch (error) {
            this.setStatus(error.message || "图片处理失败。", true);
        } finally {
            this.upload.value = "";
        }
    }

    async ask(inputType, data) {
        this.setStatus("正在生成答案…");
        try {
            const response = await fetch(Api.RESPONSE, {
                method: Api.POST,
                headers: {
                    [Api.CONTENT_TYPE]: Api.JSON,
                    [Api.CSRF_HEADER]: this.csrf,
                },
                body: JSON.stringify({
                    [Api.INPUT_TYPE]: inputType,
                    [Api.MODEL]: this.model,
                    [Api.DATA]: data,
                }),
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload[Api.MESSAGE] || "请求失败");
            const answers = payload[Api.RESPONSE_KEY] || [];
            if (!answers.length) this.addText("没有找到相关答案，请换一种问法。", "bot-message");
            answers.forEach((answer) => this.addText(answer, "bot-message"));
            this.setStatus(`已返回 ${answers.length} 个答案。`);
        } catch (error) {
            this.setStatus(error.message || "请求失败，请稍后重试。", true);
        }
    }

    listen() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            this.setStatus("当前浏览器不支持语音识别。", true);
            return;
        }
        const recognition = new SpeechRecognition();
        recognition.lang = "zh-CN";
        recognition.interimResults = false;
        recognition.addEventListener("result", async (event) => {
            const text = event.results[0][0].transcript.trim();
            this.addText(text, "user-message");
            await this.ask(InputType.SPEECH, text);
        });
        recognition.addEventListener("error", (event) => this.setStatus(`语音识别失败：${event.error}`, true));
        this.setStatus("正在聆听…");
        recognition.start();
    }

    selectModel(model) {
        if (!ModelType.LABELS.has(model)) return;
        this.model = model;
        this.modelList.hidden = true;
        this.modelButton.setAttribute("aria-expanded", "false");
        this.updateModelLabel();
        this.setStatus(`已切换到${ModelType.LABELS.get(model)}模型。`);
    }

    toggleModels() {
        this.modelList.hidden = !this.modelList.hidden;
        this.modelButton.setAttribute("aria-expanded", String(!this.modelList.hidden));
    }

    updateModelLabel() {
        this.modelButton.textContent = `选择模型，当前模型：${ModelType.LABELS.get(this.model)}`;
    }

    addText(text, kind) {
        const item = document.createElement("div");
        item.className = `chat-message ${kind}`;
        item.textContent = text;
        this.chat.appendChild(item);
        this.scroll();
    }

    addImage(src) {
        const item = document.createElement("div");
        item.className = "chat-message user-message";
        const image = document.createElement("img");
        image.src = src;
        image.alt = "用户上传的旅游图片";
        image.className = "message-image";
        item.appendChild(image);
        this.chat.appendChild(item);
        this.scroll();
    }

    setStatus(text, isError = false) {
        this.status.textContent = text;
        this.status.classList.toggle("error", isError);
    }

    clear() {
        this.chat.replaceChildren();
        this.setStatus("已开始新对话。")
        this.message.focus();
    }

    scroll() {
        this.chat.scrollTop = this.chat.scrollHeight;
    }

    read(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.addEventListener("load", () => resolve(reader.result));
            reader.addEventListener("error", () => reject(new Error("图片读取失败")));
            reader.readAsDataURL(file);
        });
    }
}


class Bootstrap {
    static run() {
        new ChatApp().start();
    }
}


Bootstrap.run();
