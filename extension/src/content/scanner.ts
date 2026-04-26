const SCAN_DEBOUNCE_MS = 500;
let scanTimeout: any = null;

function scanPage() {
  const links = document.querySelectorAll('a[href]');
  links.forEach(link => {
    if (link.getAttribute('data-smarttrust-scanned')) return;
    
    const url = (link as HTMLAnchorElement).href;
    if (!url.startsWith('http')) return;

    link.setAttribute('data-smarttrust-scanned', 'pending');
    
    chrome.runtime.sendMessage({ type: 'SCAN_URL', url }, (verdict) => {
      applyVerdict(link as HTMLAnchorElement, verdict);
    });
  });
}

let overlay: HTMLElement | null = null;
let overlayTimeout: any = null;
let activeOverlayLink: HTMLAnchorElement | null = null;

chrome.runtime.onMessage.addListener((message) => {
  if (message.type === 'VERDICT_UPDATE') {
    const { url, verdict } = message;
    
    // Find all links with this URL and update them
    const links = document.querySelectorAll(`a[href="${url}"]`);
    links.forEach(link => {
      applyVerdict(link as HTMLAnchorElement, verdict);
    });

    // If overlay is showing this URL, update it live
    if (activeOverlayLink && activeOverlayLink.href === url) {
      showOverlay(activeOverlayLink, verdict);
    }
  }
});

function getOverlay(): HTMLElement {
  if (overlay) return overlay;

  const container = document.createElement('div');
  container.id = 'smarttrust-overlay-container';
  container.style.position = 'fixed';
  container.style.zIndex = '2147483647';
  container.style.pointerEvents = 'none';
  document.body.appendChild(container);

  const shadow = container.attachShadow({ mode: 'open' });
  const style = document.createElement('style');
  style.textContent = `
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
  `;
  shadow.appendChild(style);

  overlay = document.createElement('div');
  overlay.className = 'overlay';

  overlay.addEventListener('mouseenter', () => {
    if (overlayTimeout) {
      clearTimeout(overlayTimeout);
      overlayTimeout = null;
    }
  });

  overlay.addEventListener('mouseleave', () => {
    hideOverlay();
  });

  shadow.appendChild(overlay);

  return overlay;
}

function showOverlay(link: HTMLAnchorElement, verdict: any) {
  activeOverlayLink = link;
  const el = getOverlay();
  
  if (overlayTimeout) {
    clearTimeout(overlayTimeout);
    overlayTimeout = null;
  }

  const aiReport = verdict.ai_report;
  const validityScore = aiReport?.validity_score !== undefined ? `${Math.round(aiReport.validity_score * 100)}%` : 'N/A';
  const heuristicsScore = aiReport?.heuristics_score !== undefined ? `${Math.round(aiReport.heuristics_score * 100)}%` : 'N/A';
  const isPending = verdict.ai_status === 'pending';
  
  el.innerHTML = `
    <div class="header">
      <span class="verdict-badge" style="background: ${verdict.risk_color}20; color: ${verdict.risk_color}">
        ${verdict.verdict}
      </span>
      <div class="score-container">
        <span class="section-title" style="margin:0">Score</span>
        <span class="score-value" style="color: ${verdict.risk_color}">${verdict.score}</span>
      </div>
    </div>
    
    <div>
      <div class="section-title">AI Analysis</div>
      ${isPending ? `
        <div class="analysis-text" style="color: #8c8c8c; display: flex; align-items: center;">
          <div class="spinner"></div>
          AI is still analyzing this link...
        </div>
      ` : `
        <div class="score-row">
          <div class="score-item">
            <div class="score-label">Heuristic Ranking</div>
            <div class="score-val" style="color: ${verdict.risk_color}">${heuristicsScore}</div>
          </div>
          <div class="score-item">
            <div class="score-label">Validity Score</div>
            <div class="score-val" style="color: #10b981">${validityScore}</div>
          </div>
        </div>
        <div class="analysis-text">
          ${aiReport?.report_text || 'No AI analysis available for this link.'}
        </div>
      `}
    </div>

    <div class="footer">
      <span>Status: <span class="bold">${isPending ? 'PENDING' : 'READY'}</span></span>
      <span>Method: <span class="bold">${verdict.tier_used.toUpperCase()}</span></span>
    </div>

    ${verdict.reasons && verdict.reasons.length > 0 ? `
      <div class="section-title">Security Findings</div>
      <ul class="reasons-list">
        ${verdict.reasons.slice(0, 3).map((r: any) => `<li class="reason-item">${r.detail || r.code}</li>`).join('')}
      </ul>
    ` : ''}

    <button class="check-now-btn" id="check-now-btn">
      Check Now
    </button>
  `;

  const btn = el.querySelector('#check-now-btn') as HTMLButtonElement;
  if (btn) {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      btn.disabled = true;
      btn.innerHTML = '<div class="spinner" style="margin-right:8px"></div> Checking...';
      
      try {
        const newVerdict = await chrome.runtime.sendMessage({
          type: 'URGENT_SCAN_URL',
          url: link.href
        });
        
        if (newVerdict && activeOverlayLink === link) {
          applyVerdict(link, newVerdict);
          showOverlay(link, newVerdict);
        }
      } catch (err) {
        console.error('Urgent check failed', err);
        btn.disabled = false;
        btn.textContent = 'Check Now (Failed)';
      }
    });
  }

  el.style.left = '-1000px';
  el.style.top = '-1000px';
  el.style.display = 'block';
  el.classList.add('visible');
  
  const overlayHeight = el.offsetHeight || 200;
  const rect = link.getBoundingClientRect();
  const overlayWidth = 320;
  
  let left = rect.left + (rect.width / 2) - (overlayWidth / 2);
  let top = rect.bottom + 8;

  // Keep within viewport horizontally
  if (left < 10) left = 10;
  if (left + overlayWidth > window.innerWidth - 10) left = window.innerWidth - overlayWidth - 10;
  
  // If it would go off the bottom, show above the link
  if (top + overlayHeight > window.innerHeight - 10) { 
    top = rect.top - 8 - overlayHeight;
  }
  
  // Final safety check for top
  if (top < 10) top = 10;

  el.style.left = `${left}px`;
  el.style.top = `${top}px`;
}

function hideOverlay() {
  if (overlayTimeout) clearTimeout(overlayTimeout);
  
  overlayTimeout = setTimeout(() => {
    activeOverlayLink = null;
    if (overlay) {
      overlay.classList.remove('visible');
      setTimeout(() => {
        if (overlay && !overlay.classList.contains('visible')) {
          overlay.style.left = '-1000px';
        }
      }, 200);
    }
    overlayTimeout = null;
  }, 150); // Small delay to allow moving mouse to overlay
}

function applyVerdict(link: HTMLAnchorElement, verdict: any) {
  link.setAttribute('data-smarttrust-scanned', verdict.verdict);
  (link as any)._smarttrust_verdict = verdict;
  
  // Highlight link
  link.classList.add('smarttrust-highlight');
  link.style.boxShadow = `0 2px 0 0 ${verdict.risk_color}`;
  link.style.backgroundColor = `${verdict.risk_color}1a`; // 10% opacity
  
  // Add hover events if not already added
  if (!(link as any)._smarttrust_events_added) {
    link.addEventListener('mouseenter', () => {
      showOverlay(link, (link as any)._smarttrust_verdict);
    });
    link.addEventListener('mouseleave', hideOverlay);
    (link as any)._smarttrust_events_added = true;
  }
}

// Watch for dynamic changes
const observer = new MutationObserver(() => {
  if (scanTimeout) clearTimeout(scanTimeout);
  scanTimeout = setTimeout(scanPage, SCAN_DEBOUNCE_MS);
});

observer.observe(document.body, { childList: true, subtree: true });

// Initial scan
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', scanPage);
} else {
  scanPage();
}
