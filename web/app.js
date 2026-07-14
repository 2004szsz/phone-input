(() => {
  const statusEl = document.getElementById("status");
  const textEl = document.getElementById("text");
  const sendTextBtn = document.getElementById("sendText");
  const clearTextBtn = document.getElementById("clearText");
  const imageEl = document.getElementById("image");
  const sendImageBtn = document.getElementById("sendImage");
  const imgHint = document.getElementById("imgHint");
  const toastEl = document.getElementById("toast");
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");
  const clearHistoryBtn = document.getElementById("clearHistory");

  const MAX_BYTES = 2 * 1024 * 1024;
  const HISTORY_KEY = "phone_input_history_v1";
  const HISTORY_LIMIT = 50;

  let ws = null;
  let reconnectTimer = null;
  let pendingImage = null;
  let pendingTextForHistory = null;
  let pendingImageForHistory = null;

  function setConnected(ok) {
    statusEl.textContent = ok ? "已连接" : "未连接 · 重连中…";
    statusEl.className = "status " + (ok ? "on" : "off");
    sendTextBtn.disabled = !ok;
    sendImageBtn.disabled = !ok || !pendingImage;
  }

  function toast(msg) {
    toastEl.hidden = false;
    toastEl.textContent = msg;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => {
      toastEl.hidden = true;
    }, 3200);
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (_) {
      return [];
    }
  }

  function saveHistory(list) {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, HISTORY_LIMIT)));
  }

  function addHistory(entry) {
    const list = loadHistory();
    list.unshift(entry);
    saveHistory(list);
    renderHistory();
  }

  function formatTime(ts) {
    const d = new Date(ts);
    const hh = String(d.getHours()).padStart(2, "0");
    const mm = String(d.getMinutes()).padStart(2, "0");
    const ss = String(d.getSeconds()).padStart(2, "0");
    return `${hh}:${mm}:${ss}`;
  }

  function renderHistory() {
    const list = loadHistory();
    historyList.innerHTML = "";
    historyEmpty.hidden = list.length > 0;

    list.forEach((item, index) => {
      const li = document.createElement("li");
      const meta = document.createElement("div");
      meta.className = "history-meta";
      meta.innerHTML = `<span>${item.kind === "image" ? "图片" : "文字"}</span><span>${formatTime(item.ts)}</span>`;

      const body = document.createElement("div");
      body.className = "history-body";
      body.textContent = item.kind === "image"
        ? (item.name || "图片")
        : (item.content || "");

      const actions = document.createElement("div");
      actions.className = "history-actions";

      if (item.kind === "text") {
        const useBtn = document.createElement("button");
        useBtn.type = "button";
        useBtn.className = "btn-secondary";
        useBtn.textContent = "填入";
        useBtn.addEventListener("click", () => {
          textEl.value = item.content || "";
          textEl.focus();
          toast("已填入输入框");
        });

        const resendBtn = document.createElement("button");
        resendBtn.type = "button";
        resendBtn.textContent = "再发送";
        resendBtn.addEventListener("click", () => {
          if (!item.content || !item.content.trim()) return;
          pendingTextForHistory = item.content;
          sendJson({ type: "text", content: item.content });
        });

        actions.appendChild(useBtn);
        actions.appendChild(resendBtn);
      } else {
        const tip = document.createElement("p");
        tip.className = "hint";
        tip.textContent = "图片仅保留记录，请重新选择发送";
        actions.appendChild(tip);
      }

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn-secondary";
      delBtn.textContent = "删除";
      delBtn.addEventListener("click", () => {
        const next = loadHistory();
        next.splice(index, 1);
        saveHistory(next);
        renderHistory();
      });
      actions.appendChild(delBtn);

      li.appendChild(meta);
      li.appendChild(body);
      li.appendChild(actions);
      historyList.appendChild(li);
    });
  }

  function wsUrl() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${location.host}/ws`;
  }

  function connect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    ws = new WebSocket(wsUrl());

    ws.onopen = () => setConnected(true);

    ws.onclose = () => {
      setConnected(false);
      reconnectTimer = setTimeout(connect, 1500);
    };

    ws.onerror = () => {
      try { ws.close(); } catch (_) {}
    };

    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.type === "ok") {
          toast(data.notice || "已发送");
          if (pendingTextForHistory) {
            addHistory({
              kind: "text",
              content: pendingTextForHistory,
              ts: Date.now(),
            });
            pendingTextForHistory = null;
          }
          if (pendingImageForHistory) {
            addHistory({
              kind: "image",
              name: pendingImageForHistory,
              ts: Date.now(),
            });
            pendingImageForHistory = null;
          }
        } else if (data.type === "error") {
          toast(data.message || "发送失败");
          pendingTextForHistory = null;
          pendingImageForHistory = null;
        } else if (data.type === "pong") {
          // ignore
        }
      } catch (_) {
        toast("收到无法解析的响应");
      }
    };
  }

  function sendJson(obj) {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      toast("未连接");
      return;
    }
    ws.send(JSON.stringify(obj));
  }

  sendTextBtn.addEventListener("click", () => {
    const content = textEl.value;
    if (!content.trim()) {
      toast("请输入文字");
      return;
    }
    pendingTextForHistory = content;
    sendJson({ type: "text", content });
  });

  clearTextBtn.addEventListener("click", () => {
    textEl.value = "";
    textEl.focus();
    toast("已清空");
  });

  clearHistoryBtn.addEventListener("click", () => {
    saveHistory([]);
    renderHistory();
    toast("历史已清空");
  });

  function fileToCompressedDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("读取失败"));
      reader.onload = () => {
        const img = new Image();
        img.onload = () => {
          const canvas = document.createElement("canvas");
          let { width, height } = img;
          const maxSide = 1920;
          if (Math.max(width, height) > maxSide) {
            const scale = maxSide / Math.max(width, height);
            width = Math.round(width * scale);
            height = Math.round(height * scale);
          }
          canvas.width = width;
          canvas.height = height;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, width, height);

          let quality = 0.85;
          let dataUrl = canvas.toDataURL("image/jpeg", quality);
          while (dataUrl.length * 0.75 > MAX_BYTES && quality > 0.4) {
            quality -= 0.1;
            dataUrl = canvas.toDataURL("image/jpeg", quality);
          }
          if (dataUrl.length * 0.75 > MAX_BYTES) {
            reject(new Error("图片太大，请换一张较小的图"));
            return;
          }
          const base64 = dataUrl.split(",")[1];
          resolve({ base64, name: (file.name || "photo.jpg").replace(/\.\w+$/, ".jpg"), mime: "image/jpeg" });
        };
        img.onerror = () => reject(new Error("图片解码失败"));
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  imageEl.addEventListener("change", async () => {
    pendingImage = null;
    sendImageBtn.disabled = true;
    imgHint.textContent = "";
    const file = imageEl.files && imageEl.files[0];
    if (!file) return;
    try {
      imgHint.textContent = "压缩中…";
      pendingImage = await fileToCompressedDataUrl(file);
      imgHint.textContent = `已选: ${pendingImage.name}`;
      sendImageBtn.disabled = !ws || ws.readyState !== WebSocket.OPEN;
    } catch (err) {
      imgHint.textContent = err.message || "处理失败";
    }
  });

  sendImageBtn.addEventListener("click", () => {
    if (!pendingImage) {
      toast("请先选择图片");
      return;
    }
    pendingImageForHistory = pendingImage.name;
    sendJson({
      type: "image",
      name: pendingImage.name,
      mime: pendingImage.mime,
      data: pendingImage.base64,
    });
  });

  setInterval(() => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      sendJson({ type: "ping" });
    }
  }, 20000);

  setConnected(false);
  renderHistory();
  connect();
})();
