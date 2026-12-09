(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("ask-form"), input = $("question"), micBtn = $("mic");
  const voiceMode = $("voice-mode"), status = $("status");
  const wrap = $("answer-wrap"), asked = $("asked"), answerEl = $("answer");
  const listenBtn = $("listen"), stopBtn = $("stop");
  const sourcesEl = $("sources"), sourceList = $("source-list"), attributionEl = $("attribution");
  const welcome = $("welcome");
  const overlay = $("listening"), liveText = $("live-transcript");
  const wave = document.querySelector(".narrator .wave");

  function setPlaying(on) {
    stopBtn.hidden = !on;
    listenBtn.hidden = on || !answerText;
    if (wave) wave.classList.toggle("playing", on);
  }

  let answerText = "";
  let busy = false;

  voiceMode.checked = localStorage.getItem("voiceMode") === "1";
  voiceMode.addEventListener("change", () => localStorage.setItem("voiceMode", voiceMode.checked ? "1" : "0"));

  // ---------- Rendering ----------
  const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function render(md, streaming) {
    const blocks = md.trim().split(/\n{2,}/);
    const html = blocks.map((b) => {
      let t = escapeHtml(b.trim());
      t = t.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
           .replace(/(^|[^*])\*(?!\s)(.+?)\*/g, "$1<em>$2</em>")
           .replace(/\[(\d+)\]/g, "<sup>$1</sup>")
           .replace(/\n/g, "<br>");
      if (t.startsWith("&gt;")) return `<blockquote>${t.replace(/^&gt;\s?/gm, "")}</blockquote>`;
      return `<p>${t}</p>`;
    }).join("");
    answerEl.innerHTML = html + (streaming ? '<span class="cursor" aria-hidden="true"></span>' : "");
  }

  function renderSources({ sources, attribution }) {
    sourceList.innerHTML = "";
    for (const s of sources) {
      const li = document.createElement("li");
      const work = s.work ? `${s.work} — ` : "";
      li.innerHTML = `${escapeHtml(work)}<a href="${encodeURI(s.url)}" rel="noopener" target="_blank">${escapeHtml(s.title)}</a> (${escapeHtml(s.license)})`;
      sourceList.appendChild(li);
    }
    attributionEl.textContent = attribution.length ? `Attribution: ${attribution.join("; ")}` : "";
    sourcesEl.hidden = false;
  }

  // ---------- Speech output ----------
  const synth = window.speechSynthesis;
  let calmVoice = null;
  let spokenUpTo = 0;
  let speakingLive = false;

  function pickVoice() {
    if (!synth) return;
    const voices = synth.getVoices().filter((v) => v.lang.startsWith("en"));
    // Prefer a deep, unhurried male voice; Indian English first.
    const prefer = [/Rishi/i, /en-IN.*(male)?/i, /Daniel|Arthur|Google UK English Male/i, /en-GB/i];
    for (const rule of prefer) {
      const v = voices.find((v) => rule.test(v.lang) || rule.test(v.name));
      if (v) { calmVoice = v; return; }
    }
    calmVoice = voices[0] || null;
  }
  if (synth) { pickVoice(); synth.onvoiceschanged = pickVoice; }

  const forSpeech = (t) => t.replace(/\[\d+\]/g, "").replace(/[*_>#]/g, "").replace(/\s+/g, " ").trim();

  // Speak sentence by sentence, slowly, with a short silence between sentences.
  const PAUSE_MS = 650;
  let queue = [];
  let speakingNow = false;

  function speakNext() {
    if (!queue.length) {
      speakingNow = false;
      setPlaying(false);
      return;
    }
    speakingNow = true;
    const u = new SpeechSynthesisUtterance(queue.shift());
    if (calmVoice) u.voice = calmVoice;
    u.rate = 0.78;
    u.pitch = 0.8;
    u.onend = () => setTimeout(() => { if (speakingNow) speakNext(); }, PAUSE_MS);
    setPlaying(true);
    synth.speak(u);
  }

  function speak(text) {
    if (!synth || !text) return;
    const sentences = forSpeech(text).match(/[^.!?…]+[.!?…]+["”’)]?|[^.!?…]+$/g) || [];
    queue.push(...sentences.map((x) => x.trim()).filter(Boolean));
    if (!speakingNow) speakNext();
  }

  // Speak complete sentences while the answer is still streaming.
  function speakNewSentences(final) {
    const rest = answerText.slice(spokenUpTo);
    const match = final ? rest : (rest.match(/^[\s\S]*[.!?…]["”’)]?(?=\s)/) || [""])[0];
    if (match.trim()) { speak(match); spokenUpTo += match.length; }
  }

  function stopSpeaking() {
    speakingLive = false;
    queue = [];
    speakingNow = false;
    if (audio) { audio.pause(); audio = null; }
    if (synth) synth.cancel();
    setPlaying(false);
  }

  // ---------- Server voice (OpenAI TTS), with browser fallback ----------
  let serverVoice = false;
  let audio = null;
  fetch("/api/voice").then((r) => r.json()).then((d) => { serverVoice = !!d.server_voice; }).catch(() => {});

  async function speakAnswer() {
    if (!answerText) return;
    if (!serverVoice) { speak(answerText); return; }
    setPlaying(true);
    status.textContent = "Preparing voice…";
    try {
      const res = await fetch("/api/speak", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: answerText.slice(0, 1500) }),
      });
      if (!res.ok) throw new Error();
      const url = URL.createObjectURL(await res.blob());
      audio = new Audio(url);
      audio.onended = () => { URL.revokeObjectURL(url); setPlaying(false); };
      status.textContent = "";
      await audio.play();
    } catch {
      status.textContent = "";
      speak(answerText);  // fall back to the browser voice
    }
  }

  listenBtn.addEventListener("click", () => { stopSpeaking(); speakAnswer(); });
  stopBtn.addEventListener("click", stopSpeaking);

  // ---------- Speech input ----------
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognizer = null;
  if (Recognition) {
    micBtn.hidden = false;
    recognizer = new Recognition();
    recognizer.lang = "en-US";
    recognizer.interimResults = true;
    recognizer.onresult = (e) => {
      const transcript = Array.from(e.results).map((r) => r[0].transcript).join("");
      input.value = transcript;
      liveText.textContent = `“${transcript}”`;
      if (e.results[e.results.length - 1].isFinal) {
        voiceMode.checked = true;
        localStorage.setItem("voiceMode", "1");
        ask(transcript);
      }
    };
    recognizer.onstart = () => {
      micBtn.classList.add("listening");
      liveText.textContent = "Speak your question";
      overlay.hidden = false;
    };
    recognizer.onend = () => { micBtn.classList.remove("listening"); overlay.hidden = true; };
    $("cancel-listen").addEventListener("click", () => { recognizer.abort(); overlay.hidden = true; });
    $("done-listen").addEventListener("click", () => recognizer.stop());
    recognizer.onerror = (e) => { overlay.hidden = true; status.textContent = e.error === "not-allowed" ? "Microphone access was blocked." : ""; };
    micBtn.addEventListener("click", () => {
      stopSpeaking();
      if (micBtn.classList.contains("listening")) recognizer.stop(); else recognizer.start();
    });
  }

  // ---------- Asking ----------
  async function ask(question) {
    question = question.trim();
    if (!question || busy) return;
    busy = true;
    stopSpeaking();
    welcome.hidden = true;
    wrap.hidden = false;
    wrap.style.animation = "none"; void wrap.offsetWidth; wrap.style.animation = "";
    asked.textContent = question;
    wrap.scrollIntoView({ behavior: "smooth", block: "start" });
    answerText = ""; spokenUpTo = 0;
    speakingLive = voiceMode.checked && !!synth;
    render("", true);
    sourcesEl.hidden = true; sourcesEl.open = false;
    listenBtn.hidden = true;
    status.textContent = "Contemplating…";

    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        const msg = res.status === 429 ? err.detail : "Please ask in a few words (up to 500 characters).";
        throw new Error(msg || "Something went wrong.");
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buf.indexOf("\n\n")) !== -1) {
          const raw = buf.slice(0, idx); buf = buf.slice(idx + 2);
          const event = (raw.match(/^event: (.*)$/m) || [])[1];
          const data = JSON.parse((raw.match(/^data: (.*)$/m) || [, "null"])[1]);
          if (event === "token") {
            if (!answerText) status.textContent = "";
            answerText += data;
            render(answerText, true);
            if (speakingLive && !serverVoice) speakNewSentences(false);
          } else if (event === "sources") {
            renderSources(data);
          } else if (event === "error") {
            throw new Error(data);
          }
        }
      }
      render(answerText, false);
      if (answerText.trim()) growTree();
      if (speakingLive && serverVoice) speakAnswer();
      else if (speakingLive) speakNewSentences(true);
      else listenBtn.hidden = !(synth || serverVoice);
    } catch (err) {
      render(answerText, false);
      status.textContent = err.message;
    } finally {
      busy = false;
      if (status.textContent === "Contemplating…") status.textContent = "";
    }
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
  document.querySelectorAll(".suggestions button").forEach((b) =>
    b.addEventListener("click", () => { input.value = b.textContent; ask(b.textContent); }));

  // ---------- Growing tree ----------
  // Bare at first; every answered question opens another quarter of the leaves.
  // Growth is kept in this browser only (localStorage), so a returning reader finds their tree.
  const treeBg = document.querySelector(".tree-bg");
  const growthEl = $("growth");
  const STAGES = 4;
  let stage = Math.min(STAGES, parseInt(localStorage.getItem("treeStage") || "0", 10) || 0);
  if (treeBg) {
    const tips = [[350,394],[368,370],[440,326],[476,312],[534,380],[574,374],[1100,397],[1078,373],[1018,319],[986,305],
      [911,378],[873,374],[576,288],[600,266],[702,240],[734,238],[874,281],[848,259],[390,400],[470,350],[560,410],
      [1060,405],[990,345],[885,410],[610,300],[720,270],[840,295],[520,470],[930,460],[700,380],[750,370],[650,420],[800,420]];
    const greens = ["#7C8A55", "#94A063", "#A9A35E", "#C2A45A", "#6F7F4E"];
    let seed = 7;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const ns = "http://www.w3.org/2000/svg";
    const g = document.getElementById("leaves");
    tips.forEach(([x, y]) => {
      for (let i = 0; i < 6; i++) {
        const a = rnd() * Math.PI * 2, d = 6 + rnd() * 30;
        const leaf = document.createElementNS(ns, "ellipse");
        leaf.setAttribute("cx", (x + Math.cos(a) * d).toFixed(1));
        leaf.setAttribute("cy", (y + Math.sin(a) * d * 0.8).toFixed(1));
        leaf.setAttribute("rx", (6 + rnd() * 4).toFixed(1));
        leaf.setAttribute("ry", (3 + rnd() * 1.6).toFixed(1));
        leaf.setAttribute("fill", greens[Math.floor(rnd() * greens.length)]);
        leaf.classList.add("leaf");
        leaf.dataset.s = String(1 + Math.floor(rnd() * STAGES));
        leaf.style.setProperty("--r", `${Math.round(rnd() * 180)}deg`);
        leaf.style.setProperty("--d", `${(rnd() * 1.4).toFixed(2)}s`);
        g.appendChild(leaf);
      }
    });
  }
  function showTree(animate) {
    if (!treeBg) return;
    treeBg.dataset.stage = String(stage);
    if (!animate) treeBg.classList.add("still");
    treeBg.querySelectorAll(".leaf").forEach((l) => l.classList.toggle("on", Number(l.dataset.s) <= stage));
    if (!animate) requestAnimationFrame(() => requestAnimationFrame(() => treeBg.classList.remove("still")));
  }
  showTree(false);
  function growTree() {
    if (stage >= STAGES) return;
    stage += 1;
    localStorage.setItem("treeStage", String(stage));
    showTree(true);
    const words = ["", "A first bud opens.", "New leaves are unfolding.", "Your tree is filling out.", "Your tree is in full leaf."];
    growthEl.textContent = words[stage];
    growthEl.classList.add("show");
    setTimeout(() => growthEl.classList.remove("show"), 5000);
  }
  // ---------- Live demo ----------
  const demo = document.querySelector(".demo");
  if (demo) {
    let step = 0;
    const show = (n) => { step = n; demo.dataset.step = String(n); };
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let timer = reduced ? null : setInterval(() => show((step + 1) % 3), 3500);
    demo.querySelectorAll(".dots button").forEach((b, i) =>
      b.addEventListener("click", () => { clearInterval(timer); show(i); }));
  }

  // "Ask a question" links focus the question box.
  document.querySelectorAll(".js-focus-ask").forEach((a) =>
    a.addEventListener("click", () => setTimeout(() => input.focus({ preventScroll: true }), 400)));
})();
