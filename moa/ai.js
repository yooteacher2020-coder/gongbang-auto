/* 모아원 공용 AI(Gemini) 도우미 — 키는 쇼츠공방과 같은 곳(sg_key)에 저장 */
(function(){
  const API = 'https://generativelanguage.googleapis.com/v1beta/';
  const g = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };
  const s = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  let models = null;
  const key = () => g('sg_key', '');
  function setKey(t){ t = String(t || '').trim(); const m = t.match(/AIza[0-9A-Za-z_\-]{30,}|AQ\.[0-9A-Za-z_\-.]{10,}/); const k = m ? m[0] : t; s('sg_key', k); models = null; return k; }
  async function call(path, body){
    const r = await fetch(API + path, {method: body ? 'POST' : 'GET', headers: {'Content-Type': 'application/json', 'x-goog-api-key': key()}, body: body ? JSON.stringify(body) : undefined});
    const j = await r.json().catch(() => ({}));
    if (!r.ok){ const e = new Error((j.error && j.error.message) || ('HTTP ' + r.status)); e.status = r.status; throw e; }
    return j;
  }
  const ver = n => { const m = n.match(/(\d+(?:\.\d+)?)/); return m ? parseFloat(m[1]) : 0; };
  async function list(){
    if (models) return models;
    const j = await call('models?pageSize=1000'), off = g('ai_bad_models', []);
    const bad = /(tts|image|audio|live|embed|vision|thinking|computer|robotics|veo|imagen|learnlm|gemma|aqa|native)/i;
    models = (j.models || []).filter(m => (m.supportedGenerationMethods || []).includes('generateContent')).map(m => m.name.replace('models/', ''))
      .filter(n => /^gemini-/.test(n) && !bad.test(n) && !off.includes(n))
      .sort((a, b) => { const sc = n => ver(n) * 100 + (/flash/.test(n) ? 6 : /pro/.test(n) ? 3 : 4) - (/lite/.test(n) ? 4 : 0) - (/preview|exp/.test(n) ? 2 : 0); return sc(b) - sc(a); });
    return models;
  }
  function think(m){ if (/gemini-2\.5-flash/.test(m)) return {thinkingBudget: 0}; if (/gemini-2\.5-pro/.test(m)) return {thinkingBudget: 128}; if (/gemini-[3-9]/.test(m)) return {thinkingLevel: 'low'}; return null; }
  /* 글을 받아 JSON으로 돌려줌. 한 모델이 안 되면 다음 모델로 */
  async function json(prompt, opt = {}){
    if (!key()) throw new Error('NO_KEY');
    let ms = await list(); const ok = g('moa_okModel', ''); if (ok && ms.includes(ok)) ms = [ok, ...ms.filter(x => x !== ok)];
    let last;
    for (const m of ms.slice(0, 6)){
      const gc = {responseMimeType: 'application/json', temperature: opt.temperature ?? 0.9, maxOutputTokens: opt.max || 32000};
      const tc = think(m); if (tc) gc.thinkingConfig = tc;
      try {
        let j;
        try { j = await call(`models/${m}:generateContent`, {contents: [{role: 'user', parts: [{text: prompt}]}], generationConfig: gc}); }
        catch (e){ if (e.status === 400 && /think/i.test(e.message || '') && gc.thinkingConfig){ delete gc.thinkingConfig; j = await call(`models/${m}:generateContent`, {contents: [{role: 'user', parts: [{text: prompt}]}], generationConfig: gc}); } else throw e; }
        const txt = ((j.candidates || [])[0]?.content?.parts || []).map(p => p.text || '').join('');
        const out = parse(txt); if (!out) throw new Error('AI 답이 중간에 끊겼어요');
        s('moa_okModel', m); return out;
      } catch (e){
        last = e; const msg = String(e.message || '');
        if (/API key not valid|API_KEY_INVALID|SERVICE_DISABLED|not been used|referer/i.test(msg)) throw e;
        if (/no longer available|not found|not supported|deprecated|retired/i.test(msg) || e.status === 404){ const b = g('ai_bad_models', []); b.push(m); s('ai_bad_models', b); }
      }
    }
    throw last || new Error('사용할 수 있는 모델이 없어요');
  }
  function parse(t){
    t = String(t || '').trim().replace(/^```(?:json)?/i, '').replace(/```$/, '').trim();
    try { return JSON.parse(t); } catch (e) {}
    const a = t.indexOf('{'), b = t.lastIndexOf('}'); if (a >= 0 && b > a){ try { return JSON.parse(t.slice(a, b + 1)); } catch (e) {} }
    return null;
  }
  function friendly(e){
    const m = String(e && e.message || e);
    if (m === 'NO_KEY') return 'AI 키가 없어요. 아래 "AI 키 없이 만들기"를 쓰거나, 모아원 첫 화면에서 무료 키를 넣어 주세요.';
    if (/API key not valid|API_KEY_INVALID/i.test(m)) return 'AI 키가 맞지 않아요. 키 전체를 다시 복사해 넣어 주세요.';
    if (/quota|RESOURCE_EXHAUSTED|429/i.test(m)) return '오늘 무료 사용량을 다 썼어요. 잠시 뒤 다시 하거나 "AI 키 없이 만들기"를 써 주세요.';
    if (/Failed to fetch|NetworkError/i.test(m)) return '인터넷 연결을 확인해 주세요.';
    return 'AI 오류: ' + m.slice(0, 140);
  }
  async function copy(t){ try { await navigator.clipboard.writeText(t); return true; } catch (e) { const a = document.createElement('textarea'); a.value = t; document.body.appendChild(a); a.select(); try { document.execCommand('copy'); } catch (_) {} a.remove(); return true; } }
  function download(name, text){ const b = new Blob([text], {type: 'text/plain;charset=utf-8'}); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); }
  window.AI = {key, setKey, json, parse, friendly, copy, download, get: g, set: s};
})();
