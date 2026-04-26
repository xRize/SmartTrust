let b=null;function x(){document.querySelectorAll("a[href]").forEach(t=>{if(t.getAttribute("data-smarttrust-scanned"))return;const s=t.href;s.startsWith("http")&&(t.setAttribute("data-smarttrust-scanned","pending"),chrome.runtime.sendMessage({type:"SCAN_URL",url:s},o=>{v(t,o)}))})}let i=null,n=null,r=null;chrome.runtime.onMessage.addListener(e=>{if(e.type==="VERDICT_UPDATE"){const{url:t,verdict:s}=e;document.querySelectorAll(`a[href="${t}"]`).forEach(u=>{v(u,s)}),r&&r.href===t&&g(r,s)}});function $(){if(i)return i;const e=document.createElement("div");e.id="smarttrust-overlay-container",e.style.position="fixed",e.style.zIndex="2147483647",e.style.pointerEvents="none",document.body.appendChild(e);const t=e.attachShadow({mode:"open"}),s=document.createElement("style");return s.textContent=`
    .overlay {
      position: fixed;
      background: #ffffff;
      color: #1a1a1a;
      border-radius: 12px;
      box-shadow: 0 10px 25px rgba(0,0,0,0.15), 0 0 1px rgba(0,0,0,0.1);
      padding: 16px;
      width: 320px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      font-size: 14px;
      line-height: 1.5;
      pointer-events: auto;
      transition: opacity 0.2s, transform 0.2s;
      opacity: 0;
      transform: translateY(10px);
      border: 1px solid #f0f0f0;
      box-sizing: border-box;
    }
    .overlay.visible {
      opacity: 1;
      transform: translateY(0);
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid #f0f0f0;
    }
    .verdict-badge {
      font-weight: 700;
      text-transform: uppercase;
      font-size: 12px;
      padding: 4px 8px;
      border-radius: 6px;
      letter-spacing: 0.5px;
    }
    .score-container {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .score-value {
      font-weight: 600;
      font-size: 16px;
    }
    .section-title {
      font-size: 11px;
      text-transform: uppercase;
      color: #8c8c8c;
      font-weight: 700;
      margin-top: 12px;
      margin-bottom: 4px;
      letter-spacing: 0.5px;
    }
    .analysis-text {
      color: #4a4a4a;
      font-style: italic;
      font-size: 13px;
    }
    .reasons-list {
      margin: 4px 0 0 0;
      padding-left: 18px;
      color: #4a4a4a;
      font-size: 12px;
    }
    .reason-item {
      margin-bottom: 2px;
    }
    .footer {
      display: flex;
      justify-content: space-between;
      margin-top: 12px;
      padding-top: 8px;
      border-top: 1px solid #f0f0f0;
      font-size: 11px;
      color: #8c8c8c;
    }
    .bold { font-weight: 600; color: #4a4a4a; }
    .spinner {
      width: 12px;
      height: 12px;
      border: 2px solid #f0f0f0;
      border-top: 2px solid #3498db;
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
      display: inline-block;
      margin-right: 6px;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
    .score-row {
      display: flex;
      gap: 16px;
      margin-bottom: 8px;
      padding-bottom: 8px;
      border-bottom: 1px solid #f0f0f0;
    }
    .score-item {
      flex: 1;
    }
    .score-label {
      font-size: 9px;
      text-transform: uppercase;
      color: #8c8c8c;
      font-weight: 700;
      margin-bottom: 2px;
    }
    .score-val {
      font-size: 14px;
      font-weight: 700;
    }
    .check-now-btn {
      margin-top: 12px;
      width: 100%;
      padding: 8px;
      background: #3498db;
      color: white;
      border: none;
      border-radius: 6px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s;
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 8px;
    }
    .check-now-btn:hover {
      background: #2980b9;
    }
    .check-now-btn:disabled {
      background: #bdc3c7;
      cursor: not-allowed;
    }
  `,t.appendChild(s),i=document.createElement("div"),i.className="overlay",i.addEventListener("mouseenter",()=>{n&&(clearTimeout(n),n=null)}),i.addEventListener("mouseleave",()=>{w()}),t.appendChild(i),i}function g(e,t){r=e;const s=$();n&&(clearTimeout(n),n=null);const o=t.ai_report,u=(o==null?void 0:o.validity_score)!==void 0?`${Math.round(o.validity_score*100)}%`:"N/A",_=(o==null?void 0:o.heuristics_score)!==void 0?`${Math.round(o.heuristics_score*100)}%`:"N/A",y=t.ai_status==="pending";s.innerHTML=`
    <div class="header">
      <span class="verdict-badge" style="background: ${t.risk_color}20; color: ${t.risk_color}">
        ${t.verdict}
      </span>
      <div class="score-container">
        <span class="section-title" style="margin:0">Score</span>
        <span class="score-value" style="color: ${t.risk_color}">${t.score}</span>
      </div>
    </div>
    
    <div>
      <div class="section-title">AI Analysis</div>
      ${y?`
        <div class="analysis-text" style="color: #8c8c8c; display: flex; align-items: center;">
          <div class="spinner"></div>
          AI is still analyzing this link...
        </div>
      `:`
        <div class="score-row">
          <div class="score-item">
            <div class="score-label">Heuristic Ranking</div>
            <div class="score-val" style="color: ${t.risk_color}">${_}</div>
          </div>
          <div class="score-item">
            <div class="score-label">Validity Score</div>
            <div class="score-val" style="color: #10b981">${u}</div>
          </div>
        </div>
        <div class="analysis-text">
          ${(o==null?void 0:o.report_text)||"No AI analysis available for this link."}
        </div>
      `}
    </div>

    <div class="footer">
      <span>Status: <span class="bold">${y?"PENDING":"READY"}</span></span>
      <span>Method: <span class="bold">${t.tier_used.toUpperCase()}</span></span>
    </div>

    ${t.reasons&&t.reasons.length>0?`
      <div class="section-title">Security Findings</div>
      <ul class="reasons-list">
        ${t.reasons.slice(0,3).map(d=>`<li class="reason-item">${d.detail||d.code}</li>`).join("")}
      </ul>
    `:""}

    <button class="check-now-btn" id="check-now-btn">
      Check Now
    </button>
  `;const a=s.querySelector("#check-now-btn");a&&a.addEventListener("click",async d=>{d.preventDefault(),d.stopPropagation(),a.disabled=!0,a.innerHTML='<div class="spinner" style="margin-right:8px"></div> Checking...';try{const p=await chrome.runtime.sendMessage({type:"URGENT_SCAN_URL",url:e.href});p&&r===e&&(v(e,p),g(e,p))}catch(p){console.error("Urgent check failed",p),a.disabled=!1,a.textContent="Check Now (Failed)"}}),s.style.left="-1000px",s.style.top="-1000px",s.style.display="block",s.classList.add("visible");const h=s.offsetHeight||200,f=e.getBoundingClientRect(),m=320;let l=f.left+f.width/2-m/2,c=f.bottom+8;l<10&&(l=10),l+m>window.innerWidth-10&&(l=window.innerWidth-m-10),c+h>window.innerHeight-10&&(c=f.top-8-h),c<10&&(c=10),s.style.left=`${l}px`,s.style.top=`${c}px`}function w(){n&&clearTimeout(n),n=setTimeout(()=>{r=null,i&&(i.classList.remove("visible"),setTimeout(()=>{i&&!i.classList.contains("visible")&&(i.style.left="-1000px")},200)),n=null},150)}function v(e,t){e.setAttribute("data-smarttrust-scanned",t.verdict),e._smarttrust_verdict=t,e.classList.add("smarttrust-highlight"),e.style.boxShadow=`0 2px 0 0 ${t.risk_color}`,e.style.backgroundColor=`${t.risk_color}1a`,e._smarttrust_events_added||(e.addEventListener("mouseenter",()=>{g(e,e._smarttrust_verdict)}),e.addEventListener("mouseleave",w),e._smarttrust_events_added=!0)}const E=new MutationObserver(()=>{b&&clearTimeout(b),b=setTimeout(x,500)});E.observe(document.body,{childList:!0,subtree:!0});document.readyState==="loading"?document.addEventListener("DOMContentLoaded",x):x();
