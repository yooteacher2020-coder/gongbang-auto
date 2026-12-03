/* 모아원 이용권 장치 (모든 공방 공용)
   - 공방마다 무료 2번
   - 이용권 코드(MOA-...)를 넣으면 코드에 적힌 횟수만큼 더 쓸 수 있음 (유효기간 있음)
   - 운영자(설정에 GitHub 토큰이 있는 기기)는 횟수 제한 없음
   사용:  if(!(await MOA.use('drama'))) return;   // 만들기 버튼 누를 때
   v1: 기기(브라우저)에 기록하는 방식. 나중에 결제 서버를 붙이면 MOA.check만 바꾸면 됨 */
(function(){
  const FREE = 2;
  const SALT = 'moa-one|yoo|2026';
  const BUY_URL = 'https://kmong.com/';            // 크몽 상품이 올라가면 이 주소만 바꾸기
  const NAMES = {shorts:'쇼츠공방', maeum:'마음공방', drama:'반전드라마 공방', chansong:'찬송공방'};
  const g = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };
  const s = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };

  function hash(str){ let h = 0x811c9dc5; for (let i = 0; i < str.length; i++){ h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(36).toUpperCase().padStart(7, '0').slice(-5); }
  /* 코드 모양: MOA-030-2701-AB12-XXXXX  (횟수 030, 2027년 1월까지, 일련번호, 확인값) */
  function parse(code){
    const m = String(code || '').toUpperCase().replace(/\s+/g, '').match(/^MOA-(\d{3})-(\d{4})-([A-Z0-9]{4})-([A-Z0-9]{5})$/);
    if (!m) return null;
    if (hash(SALT + m[1] + m[2] + m[3]) !== m[4]) return null;
    const credits = +m[1], yy = 2000 + +m[2].slice(0, 2), mm = +m[2].slice(2);
    if (!credits || mm < 1 || mm > 12) return null;
    const until = new Date(yy, mm, 1);                 // 그 달 말일까지
    return {code: m[0], credits, until, serial: m[3]};
  }
  function make(credits, yymm, serial){
    const c = String(credits).padStart(3, '0'), sr = (serial || Math.random().toString(36).slice(2, 6)).toUpperCase().padEnd(4, 'X').slice(0, 4);
    return `MOA-${c}-${yymm}-${sr}-${hash(SALT + c + yymm + sr)}`;
  }
  const owner = () => !!(g('sg_gh', '') || g('mh_gh', '') || g('moa_owner', false));
  function passes(){ return g('moa_passes', []).map(p => ({...p, until: new Date(p.until)})); }
  function left(){
    const now = new Date();
    return passes().filter(p => p.until > now).reduce((a, p) => a + Math.max(0, p.credits - (p.used || 0)), 0);
  }
  function freeLeft(tool){ return Math.max(0, FREE - (g('moa_used_' + tool, 0))); }
  function addCode(code){
    const p = parse(code); if (!p) return {ok: false, msg: '코드가 맞지 않아요. 받은 코드를 그대로 붙여넣어 주세요.'};
    if (p.until <= new Date()) return {ok: false, msg: '기간이 지난 코드예요.'};
    const list = g('moa_passes', []);
    if (list.some(x => x.code === p.code) || g('moa_spent', []).includes(p.code)) return {ok: false, msg: '이미 넣은 코드예요.'};
    list.push({code: p.code, credits: p.credits, used: 0, until: p.until.toISOString()}); s('moa_passes', list);
    return {ok: true, msg: `이용권이 들어왔어요! ${p.credits}번 더 만들 수 있어요.`};
  }
  function spend(){
    const now = new Date(), list = g('moa_passes', []);
    const i = list.findIndex(p => new Date(p.until) > now && (p.used || 0) < p.credits);
    if (i < 0) return false;
    list[i].used = (list[i].used || 0) + 1;
    if (list[i].used >= list[i].credits){ const sp = g('moa_spent', []); sp.push(list[i].code); s('moa_spent', sp); }
    s('moa_passes', list); return true;
  }
  function status(tool){
    if (owner()) return {owner: true, text: '운영자 · 제한 없음'};
    const f = freeLeft(tool), c = left();
    return {free: f, credits: c, text: c ? `이용권 ${c}번 남음` : (f ? `무료 ${f}번 남음` : '무료 사용 끝')};
  }
  async function use(tool){
    if (owner()) return true;
    if (freeLeft(tool) > 0){ s('moa_used_' + tool, g('moa_used_' + tool, 0) + 1); return true; }
    if (spend()) return true;
    return showPay(tool);
  }
  /* 무료가 끝났을 때 뜨는 창 */
  function showPay(tool){
    return new Promise(res => {
      const w = document.createElement('div');
      w.innerHTML = `<div style="position:fixed;inset:0;background:rgba(10,10,20,.55);z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px;font-family:'Noto Sans KR',system-ui,sans-serif">
        <div style="background:#fff;color:#18181f;border-radius:18px;max-width:420px;width:100%;padding:24px 22px;box-shadow:0 20px 60px rgba(0,0,0,.3)">
          <div style="font-size:20px;font-weight:900;margin-bottom:6px">무료 ${FREE}번을 다 쓰셨어요</div>
          <div style="font-size:15px;line-height:1.6;color:#4a4a55;margin-bottom:16px">${NAMES[tool] || '모아원'}을 계속 쓰시려면 <b>이용권 코드</b>를 넣어 주세요.<br>이용권 하나로 네 공방을 모두 쓸 수 있어요.</div>
          <input id="moaCode" placeholder="MOA-030-2701-…" style="width:100%;box-sizing:border-box;font-size:17px;padding:12px;border:2px solid #e3e1da;border-radius:10px;margin-bottom:8px;text-transform:uppercase">
          <div id="moaMsg" style="font-size:14px;min-height:20px;color:#e8361f;margin-bottom:10px"></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button id="moaOk" style="flex:1;min-width:120px;font-size:16px;font-weight:700;padding:12px;border:0;border-radius:10px;background:#18181f;color:#fff;cursor:pointer">코드 넣기</button>
            <a href="${BUY_URL}" target="_blank" rel="noopener" style="flex:1;min-width:120px;text-align:center;font-size:16px;font-weight:700;padding:12px;border-radius:10px;background:#ffd23f;color:#18181f;text-decoration:none">이용권 사러 가기</a>
          </div>
          <button id="moaNo" style="margin-top:10px;width:100%;font-size:14px;padding:8px;border:0;background:none;color:#6b6a72;cursor:pointer">닫기</button>
        </div></div>`;
      document.body.appendChild(w);
      const done = v => { w.remove(); res(v); };
      w.querySelector('#moaNo').onclick = () => done(false);
      w.querySelector('#moaOk').onclick = () => {
        const r = addCode(w.querySelector('#moaCode').value);
        const m = w.querySelector('#moaMsg'); m.style.color = r.ok ? '#1f9d57' : '#e8361f'; m.textContent = r.msg;
        if (r.ok && spend()) setTimeout(() => done(true), 900);
      };
    });
  }
  window.MOA = {use, status, addCode, left, freeLeft, owner, make, parse, FREE, BUY_URL, NAMES,
    setOwner(v){ s('moa_owner', !!v); }};
})();
