/* app.js - CinemaPulse VN Frontend Controller + Vanilla SVG Interactive Graph & Charts */

const NODE_COLORS = {
  Person: "#38bdf8",
  Artwork: "#f59e0b",
  Organization: "#10b981",
  AwardEvent: "#e879f9",
  NewsArticle: "#fb7185",
  Topic: "#94a3b8",
};

const NODE_LABELS_VI = {
  Person: "Nghệ sĩ",
  Artwork: "Tác phẩm",
  Organization: "Tổ chức",
  AwardEvent: "Giải thưởng",
  NewsArticle: "Bài báo mới",
};

const STATE = {
  overview: null,
  sna: null,
  evaluation: null,
  allSearchable: [],
};

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString("vi-VN");
}

function sentimentBadge(label, score) {
  const txt = label === "positive" ? "Tích cực" : label === "negative" ? "Tiêu cực" : "Trung tính";
  const cls = label === "positive" ? "badge-pos" : label === "negative" ? "badge-neg" : "badge-neu";
  const sStr = typeof score === "number" ? ` (${score >= 0 ? "+" : ""}${score.toFixed(2)})` : "";
  return `<span class="badge-inline ${cls}">${txt}${sStr}</span>`;
}

async function apiJson(url, opts = {}) {
  const resp = await fetch(url, opts);
  if (!resp.ok) {
    const errText = await resp.text();
    const err = new Error(`HTTP ${resp.status}: ${errText}`);
    err.status = resp.status;
    try {
      err.payload = JSON.parse(errText);
    } catch (_) {
      err.payload = null;
    }
    throw err;
  }
  return resp.json();
}

/* ==================== ACCESSIBLE TABS (modern-web-guidance) ==================== */
function initTabs() {
  const tablist = document.querySelector('[role="tablist"]');
  const tabs = Array.from(tablist.querySelectorAll('[role="tab"]'));
  const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

  function selectTab(tab, shouldFocus = false) {
    tabs.forEach((t) => {
      const selected = t === tab;
      t.setAttribute("aria-selected", selected ? "true" : "false");
      t.tabIndex = selected ? 0 : -1;
    });
    const targetId = tab.getAttribute("data-panel");
    panels.forEach((p) => {
      if (p.id === targetId) {
        p.removeAttribute("hidden");
        p.tabIndex = 0;
      } else {
        p.setAttribute("hidden", "until-found");
        p.removeAttribute("tabindex");
      }
    });
    tab.scrollIntoView({ block: "nearest", inline: "nearest", behavior: "smooth" });
    if (shouldFocus) tab.focus();
  }

  window.switchToTab = (tabId) => {
    const t = document.getElementById(tabId);
    if (t) selectTab(t, false);
  };

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectTab(tab, false));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        selectTab(tabs[(idx + 1) % tabs.length], true);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        selectTab(tabs[(idx - 1 + tabs.length) % tabs.length], true);
      } else if (e.key === "Home") {
        e.preventDefault();
        selectTab(tabs[0], true);
      } else if (e.key === "End") {
        e.preventDefault();
        selectTab(tabs[tabs.length - 1], true);
      }
    });
  });

  panels.forEach((panel) => {
    panel.addEventListener("beforematch", () => {
      const lblId = panel.getAttribute("aria-labelledby");
      const ownerTab = document.getElementById(lblId);
      if (ownerTab) selectTab(ownerTab, false);
    });
  });
}

/* ==================== INTERACTIVE SVG GRAPH RENDERER ==================== */
function renderInteractiveGraph(containerId, subgraph, onNodeClick) {
  const wrap = document.getElementById(containerId);
  if (!wrap) return;
  const rawNodes = (subgraph && subgraph.nodes) || [];
  const rawEdges = (subgraph && subgraph.edges) || [];
  if (!rawNodes.length) {
    wrap.innerHTML = `<div style="padding:2rem;text-align:center;color:var(--muted);">Chưa có đồ thị con để hiển thị.</div>`;
    return;
  }

  // Không gian tọa độ chuẩn rộng rãi (tránh bị co nhỏ khi tab đang hidden)
  const W = 860;
  const H = 520;
  const cx = W / 2;
  const cy = H / 2;

  const nodes = rawNodes.map((n) => {
    const isNews = n.label === "NewsArticle";
    const shortName = isNews
      ? "📰 " + (n.name.length > 16 ? n.name.slice(0, 15) + "…" : n.name)
      : n.name.length > 21
        ? n.name.slice(0, 19) + "…"
        : n.name;
    const r = n.is_seed ? 15 : isNews ? 8.5 : 10 + Math.min(5, Math.floor((n.in_degree || 0) / 30));
    const hw = Math.min(82, Math.max(44, shortName.length * 3.55 + 12));
    return { ...n, isNews, shortName, r, hw, hh: 24 };
  });

  const nodeMap = new Map(nodes.map((n) => [n.id, n]));
  const seeds = nodes.filter((n) => n.is_seed);
  const pathEdges = rawEdges.filter((e) => e.is_path_edge);
  const isLinearPath = seeds.length === 0 && pathEdges.length > 0 && nodes.length <= 8;

  const pos = {};
  if (isLinearPath) {
    const ordered = [];
    const seen = new Set();
    pathEdges.forEach((e) => {
      if (!seen.has(e.source) && nodeMap.has(e.source)) { ordered.push(nodeMap.get(e.source)); seen.add(e.source); }
      if (!seen.has(e.target) && nodeMap.has(e.target)) { ordered.push(nodeMap.get(e.target)); seen.add(e.target); }
    });
    nodes.forEach((n) => { if (!seen.has(n.id)) ordered.push(n); });
    const stepX = (W - 200) / Math.max(1, ordered.length - 1);
    ordered.forEach((n, idx) => {
      const waveY = ordered.length <= 2 ? 0 : (idx % 2 === 0 ? -36 : 36);
      pos[n.id] = {
        x: ordered.length === 1 ? cx : 100 + idx * stepX,
        y: cy + waveY,
      };
    });
  } else {
    // Phân tầng theo hop + xen kẽ bán kính tránh đè chữ ngang
    const hop1 = nodes.filter((n) => !n.is_seed && n.hop <= 1 && !n.isNews);
    const outer = nodes.filter((n) => !n.is_seed && (n.hop >= 2 || n.isNews));

    seeds.forEach((n, i) => {
      if (seeds.length === 1) {
        pos[n.id] = { x: cx, y: cy };
      } else {
        const ang = (2 * Math.PI * i) / seeds.length;
        const rx = seeds.length === 2 ? 132 : 108;
        const ry = seeds.length === 2 ? 0 : 72;
        pos[n.id] = { x: cx + Math.cos(ang) * rx, y: cy + Math.sin(ang) * ry };
      }
    });

    hop1.forEach((n, i) => {
      const ang = (2 * Math.PI * i) / Math.max(1, hop1.length) - Math.PI / 4;
      const stag = i % 2 === 0 ? 1.08 : 0.88;
      const rx = 225 * stag;
      const ry = 148 * stag;
      pos[n.id] = { x: cx + Math.cos(ang) * rx, y: cy + Math.sin(ang) * ry };
    });

    // Sắp xếp vòng ngoài theo góc trung bình các nút đã nối để hạn chế cắt chéo cạnh
    outer.forEach((n, i) => {
      const nbrAngles = [];
      rawEdges.forEach((e) => {
        const other = e.source === n.id ? pos[e.target] : e.target === n.id ? pos[e.source] : null;
        if (other) nbrAngles.push(Math.atan2(other.y - cy, other.x - cx));
      });
      const baseAng = nbrAngles.length
        ? nbrAngles.reduce((s, a) => s + a, 0) / nbrAngles.length + (i % 3 - 1) * 0.24
        : (2 * Math.PI * i) / Math.max(1, outer.length) + 0.3;
      const stag = i % 2 === 0 ? 1.03 : 0.92;
      pos[n.id] = { x: cx + Math.cos(baseAng) * 355 * stag, y: cy + Math.sin(baseAng) * 210 * stag };
    });
  }

  // Giải va chạm hộp nhãn hình chữ nhật (AABB) + chống dính nút (140 vòng)
  for (let step = 0; step < 140; step++) {
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const ni = nodes[i], nj = nodes[j];
        const u = pos[ni.id], v = pos[nj.id];
        let dx = u.x - v.x;
        let dy = u.y - v.y;
        if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) {
          dx = (i % 2 === 0 ? 1 : -1) * 2;
          dy = (j % 2 === 0 ? 1 : -1) * 2;
        }
        const reqX = ni.hw + nj.hw + 14;
        const reqY = ni.hh + nj.hh + 10;
        const ovX = reqX - Math.abs(dx);
        const ovY = reqY - Math.abs(dy);
        if (ovX > 0 && ovY > 0) {
          const wi = ni.is_seed ? 0.28 : 0.52;
          const wj = nj.is_seed ? 0.28 : 0.52;
          const norm = wi + wj;
          const f = 0.42;
          if (ovX / reqX < ovY / reqY) {
            const sx = (dx >= 0 ? 1 : -1) * ovX * f;
            u.x += (sx * wi) / norm;
            v.x -= (sx * wj) / norm;
          } else {
            const sy = (dy >= 0 ? 1 : -1) * ovY * f;
            u.y += (sy * wi) / norm;
            v.y -= (sy * wj) / norm;
          }
        }
      }
    }
    // Kẹp tất cả nút & nhãn lọt hẳn bên trong khung SVG
    nodes.forEach((n) => {
      const p = pos[n.id];
      const padX = Math.max(58, n.hw + 10);
      p.x = Math.max(padX, Math.min(W - padX, p.x));
      p.y = Math.max(28, Math.min(H - 34, p.y));
    });
  }

  // Lọc gọn cạnh nền trùng chiều (giữ toàn bộ cạnh path + cạnh nối seed, giảm mạng nhện giữa nút ngoài)
  const seedSet = new Set(seeds.map((s) => s.id));
  const seenUndirected = new Set();
  const displayEdges = [];
  rawEdges.forEach((e) => {
    if (!pos[e.source] || !pos[e.target] || e.source === e.target) return;
    if (e.is_path_edge) {
      displayEdges.push(e);
      return;
    }
    const pairKey = [e.source, e.target].sort().join("|") + "|" + e.rel_type;
    if (seenUndirected.has(pairKey)) return;
    seenUndirected.add(pairKey);
    const touchesSeed = seedSet.has(e.source) || seedSet.has(e.target);
    if (touchesSeed || displayEdges.length < 28) {
      displayEdges.push(e);
    }
  });

  const defsSvg = `
    <defs>
      <marker id="${containerId}-arrow-norm" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#64748b" fill-opacity="0.72" />
      </marker>
      <marker id="${containerId}-arrow-path" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
        <path d="M 0 1 L 9 5 L 0 9 z" fill="#f97316" />
      </marker>
      <filter id="${containerId}-glow" x="-30%" y="-30%" width="160%" height="160%">
        <feDropShadow dx="0" dy="1.5" stdDeviation="2.5" flood-color="#000000" flood-opacity="0.28"/>
      </filter>
    </defs>`;

  const seenPathLabels = new Set();
  const edgeSvg = displayEdges
    .map((e, idx) => {
      const a = pos[e.source], b = pos[e.target];
      const na = nodeMap.get(e.source), nb = nodeMap.get(e.target);
      const isPath = Boolean(e.is_path_edge);
      const touchesSeed = seedSet.has(e.source) || seedSet.has(e.target);
      const dx = b.x - a.x, dy = b.y - a.y;
      const dist = Math.hypot(dx, dy) || 1;
      const ux = dx / dist, uy = dy / dist;

      // Rút ngắn 2 đầu đường nối đúng mép hình tròn để mũi tên không đâm xuyên tâm nút
      const sx = a.x + ux * (na.r + 2);
      const sy = a.y + uy * (na.r + 2);
      const tx = b.x - ux * (nb.r + 5);
      const ty = b.y - uy * (nb.r + 5);

      // Cong nhẹ tránh đè cạnh song song
      const curveMag = isPath ? (idx % 2 === 0 ? -24 : 24) : (touchesSeed ? (idx % 2 === 0 ? 14 : -14) : 10);
      const qx = (sx + tx) / 2 - uy * curveMag;
      const qy = (sy + ty) / 2 + ux * curveMag;
      const midX = 0.25 * sx + 0.5 * qx + 0.25 * tx;
      const midY = 0.25 * sy + 0.5 * qy + 0.25 * ty;

      const stroke = isPath ? "#f97316" : e.rel_type === "MENTIONED_IN" ? "#fb7185" : "#64748b";
      const op = isPath ? "0.96" : touchesSeed ? "0.52" : "0.24";
      const sw = isPath ? "2.8" : touchesSeed ? "1.35" : "0.95";
      const dash = isPath ? 'stroke-dasharray="7,4"' : "";
      const marker = isPath ? `marker-end="url(#${containerId}-arrow-path)"` : (touchesSeed ? `marker-end="url(#${containerId}-arrow-norm)"` : "");

      const pairKey = [e.source, e.target].sort().join("|");
      let lbl = "";
      if (isPath && !seenPathLabels.has(pairKey)) {
        seenPathLabels.add(pairKey);
        const bw = Math.max(58, e.rel_type.length * 6.0 + 12);
        lbl = `
          <rect x="${(midX - bw / 2).toFixed(1)}" y="${(midY - 9).toFixed(1)}" width="${bw.toFixed(1)}" height="16" rx="4" fill="var(--surface)" fill-opacity="0.94" stroke="#f97316" stroke-width="0.9"/>
          <text x="${midX.toFixed(1)}" y="${(midY + 2.5).toFixed(1)}" fill="#f97316" font-size="9.5" text-anchor="middle" font-weight="700">${escHtml(e.rel_type)}</text>`;
      }

      return `<g class="svg-edge" data-src="${escHtml(e.source)}" data-tgt="${escHtml(e.target)}">
        <title>${escHtml(na.name)} --[${escHtml(e.rel_type)}]--> ${escHtml(nb.name)}: ${escHtml(e.evidence)}</title>
        <path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} Q ${qx.toFixed(1)} ${qy.toFixed(1)} ${tx.toFixed(1)} ${ty.toFixed(1)}" fill="none" stroke="${stroke}" stroke-opacity="${op}" stroke-width="${sw}" stroke-linecap="round" ${dash} ${marker}/>
        ${lbl}
      </g>`;
    })
    .join("");

  const nodeSvg = nodes
    .map((n) => {
      const p = pos[n.id];
      const color = NODE_COLORS[n.label] || "#94a3b8";
      const stroke = n.is_seed ? "#ffffff" : "var(--surface)";
      const pillW = Math.min(162, Math.max(58, n.shortName.length * 6.5 + 14));
      const labelY = p.y + n.r + 14;
      const halo = n.is_seed
        ? `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${n.r + 6}" fill="none" stroke="${color}" stroke-opacity="0.35" stroke-width="3"/>`
        : "";
      return `<g class="svg-node" data-nid="${escHtml(n.id)}" style="cursor:${n.isNews ? "default" : "pointer"};" filter="url(#${containerId}-glow)">
        <title>${escHtml(n.name)} [${escHtml(n.label)}] | k-Core=${n.k_core} | PageRank=${n.pagerank} | Tin báo=${n.news_mentions}</title>
        ${halo}
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${n.r}" fill="${color}" stroke="${stroke}" stroke-width="${n.is_seed ? 2.6 : 1.6}"/>
        <rect x="${(p.x - pillW / 2).toFixed(1)}" y="${(labelY - 10.5).toFixed(1)}" width="${pillW.toFixed(1)}" height="16.5" rx="4.5" fill="var(--surface)" fill-opacity="0.90" stroke="var(--border)" stroke-width="0.7"/>
        <text x="${p.x.toFixed(1)}" y="${(labelY + 1).toFixed(1)}" fill="var(--text)" font-size="${n.is_seed ? 11.2 : 10}" font-weight="${n.is_seed ? 700 : 600}" text-anchor="middle">${escHtml(n.shortName)}</text>
      </g>`;
    })
    .join("");

  wrap.innerHTML = `<svg width="100%" height="100%" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" style="display:block;">${defsSvg}${edgeSvg}${nodeSvg}</svg>`;

  // Hover nổi bật láng giềng 1-hop & làm mờ cạnh không liên quan
  const nodeEls = Array.from(wrap.querySelectorAll(".svg-node"));
  const edgeEls = Array.from(wrap.querySelectorAll(".svg-edge"));
  nodeEls.forEach((el) => {
    const nid = el.getAttribute("data-nid");
    el.addEventListener("mouseenter", () => {
      const nbrs = new Set([nid]);
      edgeEls.forEach((ed) => {
        const s = ed.getAttribute("data-src"), t = ed.getAttribute("data-tgt");
        if (s === nid || t === nid) {
          nbrs.add(s); nbrs.add(t);
          ed.classList.remove("is-dimmed");
        } else {
          ed.classList.add("is-dimmed");
        }
      });
      nodeEls.forEach((nd) => {
        nd.classList.toggle("is-dimmed", !nbrs.has(nd.getAttribute("data-nid")));
      });
    });
    el.addEventListener("mouseleave", () => {
      edgeEls.forEach((ed) => ed.classList.remove("is-dimmed"));
      nodeEls.forEach((nd) => nd.classList.remove("is-dimmed"));
    });
    if (onNodeClick) {
      el.addEventListener("click", () => {
        const nodeObj = nodes.find((x) => x.id === nid);
        if (nodeObj && nodeObj.label !== "NewsArticle") {
          onNodeClick(nid, nodeObj.name);
        }
      });
    }
  });
}

function renderLegend(elId) {
  const el = document.getElementById(elId);
  if (!el) return;
  el.innerHTML = Object.entries(NODE_LABELS_VI)
    .map(([k, v]) => `<span class="legend-item"><span class="legend-swatch" style="background:${NODE_COLORS[k]}"></span>${v}</span>`)
    .join("");
}

/* ==================== SVG CHARTS ==================== */
function renderHorizontalBarChart(containerId, items, labelKey, valueKey, colorHex, suffix = "") {
  const el = document.getElementById(containerId);
  if (!el || !items.length) return;
  const maxVal = Math.max(...items.map((x) => x[valueKey]), 1);
  el.innerHTML = items
    .map((it) => {
      const pct = Math.max(4, Math.round((it[valueKey] / maxVal) * 100));
      const meta = typeof it.avg_sentiment === "number" ? sentimentBadge(it.avg_sentiment >= 0.14 ? "positive" : it.avg_sentiment <= -0.14 ? "negative" : "neutral", it.avg_sentiment) : "";
      return `<div style="margin-bottom:0.5rem;">
        <div style="display:flex;justify-content:space-between;font-size:0.78rem;margin-bottom:0.18rem;">
          <span><strong>${escHtml(it[labelKey])}</strong></span>
          <span>${fmtNum(it[valueKey])}${suffix} ${meta}</span>
        </div>
        <div style="height:9px;background:var(--surface2);border-radius:999px;overflow:hidden;">
          <div style="height:100%;width:${pct}%;background:${colorHex};border-radius:999px;"></div>
        </div>
      </div>`;
    })
    .join("");
}

function renderCommunitySentimentChart(containerId, list) {
  const el = document.getElementById(containerId);
  if (!el || !list.length) return;
  const maxM = Math.max(...list.map((c) => c.total_mentions), 1);
  el.innerHTML = list
    .map((c) => {
      const wPct = Math.max(8, Math.round((c.total_mentions / maxM) * 100));
      const totE = Math.max(1, c.positive + c.neutral + c.negative);
      const pW = Math.round((c.positive / totE) * 100);
      const nW = Math.round((c.neutral / totE) * 100);
      const negW = Math.max(0, 100 - pW - nW);
      return `<div style="margin-bottom:0.65rem;">
        <div style="display:flex;justify-content:space-between;font-size:0.79rem;margin-bottom:0.2rem;">
          <span><strong>${escHtml(c.label)}</strong> <span class="muted">(${fmtNum(c.size)} đỉnh · ${c.active_entities_in_news} thực thể lên báo)</span></span>
          <span><strong>${c.total_mentions}</strong> lượt · ${sentimentBadge(c.avg_sentiment >= 0.14 ? "positive" : c.avg_sentiment <= -0.14 ? "negative" : "neutral", c.avg_sentiment)}</span>
        </div>
        <div style="height:12px;width:${wPct}%;display:flex;border-radius:999px;overflow:hidden;border:1px solid var(--border);">
          <div style="width:${pW}%;background:#10b981;" title="Tích cực: ${c.positive}"></div>
          <div style="width:${nW}%;background:#64748b;" title="Trung tính: ${c.neutral}"></div>
          <div style="width:${negW}%;background:#fb7185;" title="Tiêu cực: ${c.negative}"></div>
        </div>
      </div>`;
    })
    .join("");
}

/* ==================== TAB 1: PULSE ==================== */
async function loadOverview() {
  const ov = await apiJson("/api/overview");
  STATE.overview = ov;
  const k = ov.kpis;
  const s = ov.sentiment_summary;

  updateSlmBadges(ov.slm_status);

  document.getElementById("kpi-strip").innerHTML = `
    <div class="kpi-card">
      <span class="kpi-label">Đồ thị Tri thức Làm giàu</span>
      <span class="kpi-value">${fmtNum(k.full_kg_nodes)} / ${fmtNum(k.full_kg_edges)}</span>
      <span class="kpi-sub">${fmtNum(k.entity_nodes)} thực thể · ${k.relation_types} loại quan hệ</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Social Listening Báo chí VN</span>
      <span class="kpi-value">${fmtNum(k.news_articles)} bài</span>
      <span class="kpi-sub">${s.positive} tích cực · ${s.neutral} trung tính · ${s.negative} tiêu cực</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Thế giới nhỏ <span style="text-transform:none;">(Small-World σ)</span></span>
      <span class="kpi-value">σ = ${k.small_world_sigma}</span>
      <span class="kpi-sub">L = ${k.avg_path_L} bước · ${k.pct_within_6_hops}% cặp ≤ 6 hops</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Cộng đồng &amp; Hạt nhân</span>
      <span class="kpi-value">Q = ${k.louvain_q} | k=${k.k_core_max}</span>
      <span class="kpi-sub">Louvain Modularity · k-Max Core = ${k.k_core_max}</span>
    </div>
  `;

  document.getElementById("sentiment-pill-summary").textContent = `${s.positive} tích cực / ${s.negative} tiêu cực`;
  renderCommunitySentimentChart("chart-community-sentiment", ov.community_listening);
  renderHorizontalBarChart("chart-topics", ov.topics, "topic", "count", "#38bdf8", " bài");

  const topicSel = document.getElementById("filter-topic");
  topicSel.innerHTML = `<option value="all">Tất cả chủ đề (${ov.news_articles || k.news_articles})</option>` +
    ov.topics.map((t) => `<option value="${escHtml(t.topic)}">${escHtml(t.topic)} (${t.count})</option>`).join("");

  const tbody = document.querySelector("#table-buzz tbody");
  tbody.innerHTML = ov.trending_entities
    .map((b, i) => `<tr>
      <td data-label="#">${i + 1}</td>
      <th scope="row"><button type="button" class="link-btn buzz-inspect" data-id="${escHtml(b.id)}" data-name="${escHtml(b.name)}">${escHtml(b.name)}</button></th>
      <td data-label="Số tin">${b.news_mentions}</td>
      <td data-label="Buzz"><strong>${b.buzz_score}</strong></td>
      <td data-label="Cảm xúc">${sentimentBadge(b.sentiment_label, b.avg_sentiment)}</td>
      <td data-label="Cụm / k-Core">C${b.community} · k=${b.k_core}</td>
    </tr>`)
    .join("");

  tbody.querySelectorAll(".buzz-inspect").forEach((btn) => {
    btn.addEventListener("click", () => openEntityInExplorer(btn.dataset.id, btn.dataset.name));
  });
}

async function loadNewsFeed() {
  const topic = document.getElementById("filter-topic").value;
  const sent = document.getElementById("filter-sentiment").value;
  const q = document.getElementById("filter-news-q").value;
  const data = await apiJson(`/api/news?topic=${encodeURIComponent(topic)}&sentiment=${encodeURIComponent(sent)}&q=${encodeURIComponent(q)}&limit=50`);
  const wrap = document.getElementById("news-feed");
  if (!data.articles.length) {
    wrap.innerHTML = `<p class="muted" style="padding:1rem;">Không có bài báo nào khớp bộ lọc hiện tại.</p>`;
    return;
  }
  wrap.innerHTML = data.articles
    .map((a) => `
      <div class="news-item">
        <div class="news-meta">
          <span><strong>${escHtml(a.source)}</strong> · ${escHtml((a.published_at || "").slice(0, 10))}</span>
          <span>${sentimentBadge(a.sentiment_label, a.sentiment_score)}</span>
        </div>
        <a class="news-title" href="${escHtml(a.url)}" target="_blank" rel="noopener">${escHtml(a.title)}</a>
        <p class="muted" style="margin:0;">${escHtml((a.summary || "").slice(0, 155))}…</p>
        <div class="entity-chips">
          ${(a.topics || []).map((t) => `<span class="badge-inline">${escHtml(t)}</span>`).join("")}
          ${(a.entities || []).map((e) => `<button type="button" class="chip-btn news-ent-btn" data-id="${escHtml(e.id)}" data-name="${escHtml(e.name)}">${escHtml(e.name)}</button>`).join("")}
        </div>
      </div>
    `)
    .join("");

  wrap.querySelectorAll(".news-ent-btn").forEach((btn) => {
    btn.addEventListener("click", () => openEntityInExplorer(btn.dataset.id, btn.dataset.name));
  });
}

/* ==================== TAB 2: GRAPHRAG MULTI-HOP ==================== */
function renderGraphragEvidence(pathsList, newsList, subgraph) {
  const pathsBox = document.getElementById("graphrag-paths");
  if (pathsList && pathsList.length) {
    pathsBox.innerHTML = `<h3 class="subhead">Chuỗi suy luận đường đi Multi-hop</h3>` +
      pathsList
        .map((rp) => {
          const txt = rp.steps
            .map((s, i) => (i === 0 ? `<strong>${escHtml(s.from_name)}</strong> → <code>${escHtml(s.rel_type)}</code> → <strong>${escHtml(s.to_name)}</strong>` : `→ <code>${escHtml(s.rel_type)}</code> → <strong>${escHtml(s.to_name)}</strong>`))
            .join(" ");
          return `<div class="path-card">(${rp.hops} bước) ${txt}</div>`;
        })
        .join("");
  } else {
    pathsBox.innerHTML = "";
  }

  const newsMini = document.getElementById("graphrag-news");
  newsMini.innerHTML = `<h3 class="subhead">Bài báo dẫn chứng (${(newsList || []).length} tin)</h3>` +
    (newsList || [])
      .slice(0, 4)
      .map((a) => `<div class="news-item">
        <div class="news-meta"><span>${escHtml(a.source)} · ${escHtml(a.published_at.slice(0, 10))}</span>${sentimentBadge(a.sentiment_label, a.sentiment_score)}</div>
        <a class="news-title" href="${escHtml(a.url)}" target="_blank" rel="noopener">${escHtml(a.title)}</a>
      </div>`)
      .join("");

  renderLegend("legend-graphrag");
  if (subgraph) {
    renderInteractiveGraph("graphrag-svg-wrap", subgraph, openEntityInExplorer);
  }
}

function renderMarkdownLite(text) {
  return escHtml(text)
    .replace(/^###\s+(.+)$/gm, '<strong style="color:var(--accent);font-size:0.95em;">$1</strong>')
    .replace(/^##\s+(.+)$/gm, '<strong style="font-size:1.02em;">$1</strong>')
    .replace(/^---$/gm, '<hr style="border:none;border-top:1px solid var(--border);margin:0.45rem 0;">')
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>");
}

async function runGraphRAGQuery(questionText, allowFallback = false) {
  const q = (questionText || document.getElementById("graphrag-question").value).trim();
  if (!q) return;
  document.getElementById("graphrag-question").value = q;
  const maxHops = Number(document.getElementById("graphrag-hops").value || 2);
  const effort = document.getElementById("graphrag-effort").value || "none";

  if (STATE.graphragAbort) {
    STATE.graphragAbort.abort();
  }
  const ctrl = new AbortController();
  STATE.graphragAbort = ctrl;

  const meta = document.getElementById("graphrag-meta");
  const ansEl = document.getElementById("graphrag-answer");
  const thinkEl = document.getElementById("graphrag-thinking");

  meta.textContent = allowFallback
    ? "Đang tổng hợp Fallback theo xác nhận người dùng..."
    : `Đang truy xuất ${maxHops}-hop & nối SLM Local RTX 5060...`;
  meta.className = "badge-inline";

  try {
    const resp = await fetch("/api/graphrag/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, max_hops: maxHops, reasoning_effort: effort, allow_fallback: allowFallback }),
      signal: ctrl.signal,
    });
    if (!resp.ok) {
      const errText = await resp.text();
      const err = new Error(`HTTP ${resp.status}: ${errText}`);
      err.status = resp.status;
      try {
        err.payload = JSON.parse(errText);
      } catch (_) {
        err.payload = null;
      }
      throw err;
    }
    if (!resp.body) {
      throw new Error("Trình duyệt không hỗ trợ streaming response body.");
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buf = "";
    let rawAns = "";
    let rawThink = "";
    let activeModel = "XHToken/Spark-X2.6-1.7B";

    ansEl.innerHTML = '<span class="typing-cursor">▍</span>';
    thinkEl.textContent = "";

    const handleEvent = (ev) => {
      if (!ev || !ev.type) return;
      if (ev.type === "evidence") {
        activeModel = ev.model_name || activeModel;
        meta.textContent = `Đang stream từng chữ từ ${activeModel} (${maxHops}-hop)...`;
        renderGraphragEvidence(ev.reasoning_paths, ev.related_news, ev.subgraph);
      } else if (ev.type === "thinking_delta") {
        rawThink += ev.delta || "";
        thinkEl.textContent = rawThink;
      } else if (ev.type === "content_delta") {
        rawAns += ev.delta || "";
        ansEl.innerHTML = renderMarkdownLite(rawAns) + '<span class="typing-cursor">▍</span>';
      } else if (ev.type === "error") {
        throw new Error(ev.error || "Lỗi sinh văn bản từ SLM");
      } else if (ev.type === "done") {
        const isLive = ev.slm_mode === "live_colab_spark" || ev.slm_mode === "live_local_spark";
        const modeLabel = ev.slm_mode === "live_local_spark"
          ? `Local RTX GPU (${ev.model_name || activeModel})`
          : ev.slm_mode === "live_colab_spark"
            ? `Colab Live (${ev.model_name || activeModel})`
            : "Fallback (Người dùng đã đồng ý)";
        meta.textContent = `${modeLabel} · ${maxHops}-hop · ${ev.latency_ms} ms`;
        meta.className = `badge-inline ${isLive ? "badge-ok" : "badge-warn"}`;
        ansEl.innerHTML = renderMarkdownLite(rawAns || "Không nhận được nội dung trả lời.");
        thinkEl.textContent = rawThink || "Chế độ trả lời nhanh (không dùng <think> trace).";
      }
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const lines = buf.split("\n");
      buf = lines.pop() || "";
      for (const ln of lines) {
        const trimmed = ln.trim();
        if (!trimmed) continue;
        handleEvent(JSON.parse(trimmed));
      }
    }
    if (buf.trim()) {
      handleEvent(JSON.parse(buf.trim()));
    }
  } catch (err) {
    if (err && err.name === "AbortError") return;
    if (err.status === 503 && err.payload && err.payload.code === "SLM_UNAVAILABLE") {
      const p = err.payload;
      meta.textContent = `Yêu cầu bản hoàn chỉnh ${p.model_name || "SLM"} (Chưa kết nối)`;
      meta.className = "badge-inline badge-warn";
      document.getElementById("graphrag-answer").innerHTML = `
        <div class="audit-callout" style="border-left-color: var(--warn);">
          <strong>Chưa kết nối được bản hoàn chỉnh SLM ${escHtml(p.model_name)}!</strong><br>
          <span>${escHtml(p.message)}</span><br>
          <span class="muted">Chi tiết: ${escHtml(p.error || "")}</span>
          <div style="display:flex;flex-wrap:wrap;gap:0.5rem;margin-top:0.65rem;">
            <button type="button" id="btn-reconnect-colab" class="btn btn-primary">Tự bật Local SLM (RTX 5060)</button>
            <button type="button" id="btn-goto-slm-tab" class="btn btn-ghost">Cấu hình URL (Tab 5)</button>
            <button type="button" id="btn-consent-fallback" class="btn btn-ghost">Tôi đồng ý dùng tạm Fallback</button>
          </div>
        </div>`;
      document.getElementById("graphrag-thinking").textContent = "Chưa gọi được SLM. Chờ người dùng bật lại SLM hoặc xác nhận Fallback.";
      document.getElementById("btn-reconnect-colab")?.addEventListener("click", async (ev) => {
        const b = ev.currentTarget;
        b.disabled = true;
        b.textContent = "Đang bật Local SLM trên RTX 5060...";
        meta.textContent = "Đang nạp Spark-X2.6-1.7B lên GPU RTX 5060 (~2–5s)...";
        try {
          const st = await apiJson("/api/slm/reconnect?target=local", { method: "POST" });
          updateSlmBadges(st);
          if (st && st.connected) {
            await runGraphRAGQuery(q, false);
            return;
          }
          meta.textContent = "Chưa bật lại được SLM: " + (st?.message || "Lỗi kết nối");
        } catch (reErr) {
          meta.textContent = "Lỗi bật SLM: " + reErr.message;
        } finally {
          b.disabled = false;
          b.textContent = "Tự bật Local SLM (RTX 5060)";
        }
      });
      document.getElementById("btn-goto-slm-tab")?.addEventListener("click", () => window.switchToTab("tab-eval"));
      document.getElementById("btn-consent-fallback")?.addEventListener("click", () => runGraphRAGQuery(q, true));
      renderGraphragEvidence(p.reasoning_paths, p.related_news, p.subgraph);
      return;
    }
    meta.textContent = "Lỗi truy vấn: " + err.message;
  }
}

/* ==================== TAB 3: EXPLORER (PATHS & PROPAGATION) ==================== */
async function resolveEntityIdByInput(val) {
  const clean = (val || "").trim();
  const data = await apiJson(`/api/entity/search?q=${encodeURIComponent(clean)}&limit=5`);
  if (data.results && data.results.length) {
    return data.results[0].id;
  }
  return clean.toLowerCase().replace(/\s+/g, "_");
}

async function runFindPath(srcOverride, tgtOverride) {
  const sId = srcOverride || (await resolveEntityIdByInput(document.getElementById("path-src-input").value));
  const tId = tgtOverride || (await resolveEntityIdByInput(document.getElementById("path-tgt-input").value));
  const data = await apiJson(`/api/path?source=${encodeURIComponent(sId)}&target=${encodeURIComponent(tId)}&max_hops=4`);

  const box = document.getElementById("path-results-list");
  if (!data.found) {
    box.innerHTML = `<div class="path-card">Không tìm thấy đường đi trong phạm vi ≤ 4 bước giữa 2 thực thể.</div>`;
  } else {
    box.innerHTML = `<p style="margin:0.3rem 0;font-size:0.82rem;">Tìm thấy <strong>${data.paths.length}</strong> đường đi ngắn nhất (<strong>${data.shortest_hops} bước</strong>) từ <strong>${escHtml(data.source.name)}</strong> tới <strong>${escHtml(data.target.name)}</strong>:</p>` +
      data.paths
        .slice(0, 3)
        .map((rp) => {
          const line = rp.steps
            .map((s, idx) => (idx === 0 ? `<strong>${escHtml(s.from_name)}</strong> → <code>${escHtml(s.rel_type)}</code> → <strong>${escHtml(s.to_name)}</strong>` : `→ <code>${escHtml(s.rel_type)}</code> → <strong>${escHtml(s.to_name)}</strong>`))
            .join(" ");
          return `<div class="path-card">${line}</div>`;
        })
        .join("");
  }
  renderInteractiveGraph("path-svg-wrap", data.subgraph, openEntityInExplorer);
}

async function openEntityInExplorer(nodeId, displayName) {
  window.switchToTab("tab-explorer");
  if (displayName) document.getElementById("entity-inspect-input").value = displayName;
  const data = await apiJson(`/api/entity/${encodeURIComponent(nodeId)}?hops=2`);
  const e = data.entity;
  const prop = data.propagation;

  document.getElementById("entity-profile-stats").innerHTML = `
    <div class="mini-stat"><div class="ms-lbl">Thực thể</div><div class="ms-val" style="font-size:0.85rem;">${escHtml(e.name)}</div></div>
    <div class="mini-stat"><div class="ms-lbl">PageRank</div><div class="ms-val">${e.pagerank}</div></div>
    <div class="mini-stat"><div class="ms-lbl">k-Core / Cụm</div><div class="ms-val">k=${e.k_core} · C${e.community}</div></div>
    <div class="mini-stat"><div class="ms-lbl">Lan tỏa 1-hop</div><div class="ms-val">${prop.hop1_count}</div></div>
    <div class="mini-stat"><div class="ms-lbl">Lan tỏa 2-hop</div><div class="ms-val">${prop.hop2_count}</div></div>
    <div class="mini-stat"><div class="ms-lbl">Tin / Cảm xúc</div><div class="ms-val">${e.news_mentions} (${e.avg_sentiment >= 0 ? "+" : ""}${e.avg_sentiment.toFixed(2)})</div></div>
  `;
  renderInteractiveGraph("entity-svg-wrap", data.subgraph, openEntityInExplorer);
  document.getElementById("entity-related-news").innerHTML = data.related_news.length
    ? `<h3 class="subhead">Tin tức mới liên quan (${data.related_news.length})</h3>` +
      data.related_news
        .slice(0, 3)
        .map((a) => `<div class="news-item"><div class="news-meta"><span>${escHtml(a.source)} · ${escHtml(a.published_at.slice(0, 10))}</span>${sentimentBadge(a.sentiment_label, a.sentiment_score)}</div><a class="news-title" href="${escHtml(a.url)}" target="_blank" rel="noopener">${escHtml(a.title)}</a></div>`)
        .join("")
    : `<p class="muted">Thực thể chưa xuất hiện trong 180 bài báo đợt thu thập gần nhất.</p>`;
}

/* ==================== TAB 4: SNA (SMALL-WORLD, RANKING, CORES) ==================== */
async function loadSNA() {
  const sna = await apiJson("/api/sna");
  STATE.sna = sna;
  const mid = sna.midterm_core;
  const enr = sna.enriched_entity;
  const swMid = mid.small_world;
  const swEnr = enr.small_world;

  document.getElementById("sw-badge").textContent = `Đã chứng minh Thế giới nhỏ: σ = ${swEnr.small_world_sigma} >> 1`;
  document.querySelector("#table-small-world tbody").innerHTML = `
    <tr><th scope="row">Số đỉnh GCC (tỷ lệ mạng)</th><td data-label="Gốc">${fmtNum(swMid.gcc_nodes)} (${swMid.gcc_pct_of_graph}%)</td><td data-label="Làm giàu">${fmtNum(swEnr.gcc_nodes)} (${swEnr.gcc_pct_of_graph}%)</td><td data-label="ER">${fmtNum(swEnr.gcc_nodes)}</td></tr>
    <tr><th scope="row">Khoảng cách ngắn nhất TB (L)</th><td data-label="Gốc">${swMid.avg_shortest_path_length_L}</td><td data-label="Làm giàu"><strong>${swEnr.avg_shortest_path_length_L}</strong></td><td data-label="ER">${swEnr.L_rand_mean} ± ${swEnr.L_rand_std}</td></tr>
    <tr><th scope="row">Đường kính (Diameter D)</th><td data-label="Gốc">${swMid.diameter_D}</td><td data-label="Làm giàu">${swEnr.diameter_D}</td><td data-label="ER">—</td></tr>
    <tr><th scope="row">Tỷ lệ cặp trong ≤ 4 bước</th><td data-label="Gốc">${swMid.pct_within_4_hops}%</td><td data-label="Làm giàu"><strong>${swEnr.pct_within_4_hops}%</strong></td><td data-label="ER">—</td></tr>
    <tr><th scope="row">Tỷ lệ cặp trong ≤ 6 bước</th><td data-label="Gốc">${swMid.pct_within_6_hops}%</td><td data-label="Làm giàu"><strong>${swEnr.pct_within_6_hops}%</strong></td><td data-label="ER">—</td></tr>
    <tr><th scope="row">Hệ số phân cụm TB (C)</th><td data-label="Gốc">${swMid.avg_clustering_C}</td><td data-label="Làm giàu"><strong>${swEnr.avg_clustering_C}</strong></td><td data-label="ER">${swEnr.C_rand_mean} ± ${swEnr.C_rand_std}</td></tr>
    <tr><th scope="row">Tỷ số C/C_rand &amp; L/L_rand</th><td data-label="Gốc">${swMid.C_over_C_rand}x / ${swMid.L_over_L_rand}x</td><td data-label="Làm giàu">${swEnr.C_over_C_rand}x / ${swEnr.L_over_L_rand}x</td><td data-label="ER">1.0x / 1.0x</td></tr>
    <tr><th scope="row">Hệ số Thế giới nhỏ (σ)</th><td data-label="Gốc">${swMid.small_world_sigma}</td><td data-label="Làm giàu"><strong>${swEnr.small_world_sigma}</strong></td><td data-label="ER">≈ 1.0</td></tr>
  `;

  renderHorizontalBarChart("chart-small-world-hops", swEnr.hop_distribution.map((h) => ({ label: `Bước ${h.hop} (${fmtNum(h.pairs)} cặp)`, pct: h.pct })), "label", "pct", "#8b5cf6", "%");

  const cc = enr.communities_and_cores;
  document.getElementById("kcore-badge").textContent = `k_max = ${cc.k_core_max} (${cc.k_max_core_size} đỉnh lõi)`;
  const shells = cc.k_shell_distribution.filter((s) => s.k >= 10 || s.k === 0 || s.k === 1 || s.k === 5);
  renderHorizontalBarChart("chart-kcore-shells", cc.k_shell_distribution.slice(-10).reverse().map((s) => ({ label: `k-Core = ${s.k}`, nodes: s.nodes })), "label", "nodes", "#10b981", " đỉnh");

  // Spearman Matrix
  const sp = enr.ranking.spearman_correlation_matrix;
  const mNames = Object.keys(sp);
  document.querySelector("#table-spearman thead").innerHTML = `<tr><th>Độ đo</th>${mNames.map((m) => `<th>${escHtml(m)}</th>`).join("")}</tr>`;
  document.querySelector("#table-spearman tbody").innerHTML = mNames
    .map((m1) => `<tr><th scope="row">${escHtml(m1)}</th>${mNames.map((m2) => `<td data-label="${escHtml(m2)}">${sp[m1][m2]}</td>`).join("")}</tr>`)
    .join("");

  renderRankingTable("top20_pagerank");

  // Louvain & Brokers
  document.getElementById("modularity-compare").textContent = `Louvain Q = ${cc.louvain_modularity_q} | Greedy Q = ${cc.greedy_modularity_q}`;
  document.getElementById("louvain-summary-list").innerHTML = cc.top6_communities
    .map((cm) => `<div class="comm-card">
      <strong>Cụm C${cm.community_id} (${fmtNum(cm.size)} đỉnh · ${cm.pct_of_graph}%)</strong>
      <div class="muted" style="margin:0.2rem 0;">Hạt nhân: ${(cm.top_nuclei || []).slice(0, 3).map((x) => x.name).join(", ")}</div>
      <div class="muted">Tin báo chí: <strong>${cm.news_mentions}</strong> · Tổ chức: ${(cm.top_orgs || []).slice(0, 2).join(", ") || "Đa tổ chức"}</div>
    </div>`)
    .join("");

  document.querySelector("#table-brokers tbody").innerHTML = cc.top12_brokers
    .slice(0, 10)
    .map((b) => `<tr>
      <th scope="row"><button type="button" class="link-btn broker-btn" data-id="${escHtml(b.id)}" data-name="${escHtml(b.name)}">${escHtml(b.name)}</button></th>
      <td data-label="Số cụm nối">${b.communities_bridged}</td>
      <td data-label="Participation P">${b.participation_coeff}</td>
      <td data-label="Betweenness">${b.betweenness}</td>
      <td data-label="Broker Score"><strong>${b.broker_score}</strong></td>
    </tr>`)
    .join("");
  document.querySelectorAll(".broker-btn").forEach((b) => b.addEventListener("click", () => openEntityInExplorer(b.dataset.id, b.dataset.name)));
}

function renderRankingTable(metricKey) {
  if (!STATE.sna) return;
  const rows = STATE.sna.enriched_entity.ranking[metricKey] || [];
  const fieldMap = {
    top20_pagerank: "pagerank",
    top15_betweenness: "betweenness",
    top15_closeness: "closeness",
    top15_eigenvector: "eigenvector",
    top15_hits_authority: "authority",
    top15_hits_hub: "hub",
  };
  const valField = fieldMap[metricKey] || "pagerank";
  const tbody = document.querySelector("#table-sna-ranking tbody");
  tbody.innerHTML = rows
    .map((r) => `<tr>
      <td data-label="#">${r.rank}</td>
      <th scope="row"><button type="button" class="link-btn rank-btn" data-id="${escHtml(r.id)}" data-name="${escHtml(r.name)}">${escHtml(r.name)}</button></th>
      <td data-label="Điểm số"><strong>${r[valField]}</strong></td>
      <td data-label="Bậc vào">${r.in_degree}</td>
      <td data-label="k-Core">${r.k_core}</td>
      <td data-label="Cụm / Tin">C${r.community} · ${r.news_mentions} tin</td>
    </tr>`)
    .join("");
  tbody.querySelectorAll(".rank-btn").forEach((b) => b.addEventListener("click", () => openEntityInExplorer(b.dataset.id, b.dataset.name)));
}

/* ==================== TAB 5: EVALUATION & COLAB SLM ==================== */
function updateSlmBadges(status) {
  if (!status) return;
  const pill = document.getElementById("slm-pill");
  const txt = document.getElementById("slm-pill-text");
  const detail = document.getElementById("slm-detail-badge");
  const box = document.getElementById("slm-status-detail");
  const input = document.getElementById("slm-url-input");

  if (status.connected) {
    const isLocal = status.mode === "live_local_spark";
    pill.className = "status-pill status-live";
    txt.textContent = isLocal ? `Local RTX: ${status.model}` : `Colab Live: ${status.model}`;
    if (detail) {
      detail.textContent = `Đã kết nối (${status.gpu_name || (isLocal ? "Local GPU" : "Colab GPU")})`;
      detail.className = "badge-inline badge-ok";
    }
  } else {
    pill.className = "status-pill status-fallback";
    txt.textContent = "Cần bật SLM (Chưa kết nối)";
    if (detail) {
      detail.textContent = "Chưa kết nối SLM — Không tự động Fallback";
      detail.className = "badge-inline badge-warn";
    }
  }
  if (input && status.api_base && !input.value) input.value = status.api_base;
  if (box) {
    box.innerHTML = `<strong>Mô hình SLM:</strong> ${escHtml(status.model)} (${status.params_billion}B ≤ 9B tham số)<br>
      <strong>Chế độ hiện tại:</strong> <code>${escHtml(status.mode)}</code><br>
      <strong>Chi tiết:</strong> ${escHtml(status.message)}`;
  }
}

async function loadEvaluation() {
  const data = await apiJson("/api/evaluation");
  STATE.evaluation = data;
  const enr = data.enrichment;
  const qual = data.quality;
  const cmp = qual.before_vs_after_comparison;

  document.getElementById("integrity-badge").textContent = qual.schema_integrity_audit.all_checks_passed
    ? "0 Self-loops · 0 Dangling · 100% Hợp lệ"
    : "Cảnh báo toàn vẹn";

  document.querySelector("#table-before-after tbody").innerHTML = `
    <tr><th scope="row">Tổng số nút</th><td data-label="Giữa kỳ">${fmtNum(cmp.midterm_core.nodes)}</td><td data-label="Thực thể">${fmtNum(cmp.enriched_entity_graph.nodes)}</td><td data-label="Full KG"><strong>${fmtNum(cmp.full_knowledge_graph.nodes)}</strong></td></tr>
    <tr><th scope="row">Tổng số cạnh</th><td data-label="Giữa kỳ">${fmtNum(cmp.midterm_core.edges)}</td><td data-label="Thực thể">${fmtNum(cmp.enriched_entity_graph.edges)}</td><td data-label="Full KG"><strong>${fmtNum(cmp.full_knowledge_graph.edges)}</strong></td></tr>
    <tr><th scope="row">Đỉnh thực thể cô lập</th><td data-label="Giữa kỳ">${fmtNum(cmp.midterm_core.isolated_nodes)}</td><td data-label="Thực thể"><strong>${fmtNum(cmp.enriched_entity_graph.isolated_nodes)}</strong> (-${cmp.delta_entity_isolated_reduced})</td><td data-label="Full KG">${fmtNum(cmp.full_knowledge_graph.isolated_nodes)}</td></tr>
    <tr><th scope="row">Tỷ lệ kết nối</th><td data-label="Giữa kỳ">${cmp.midterm_core.connected_pct}%</td><td data-label="Thực thể">${cmp.enriched_entity_graph.connected_pct}%</td><td data-label="Full KG"><strong>${cmp.full_knowledge_graph.connected_pct}%</strong></td></tr>
    <tr><th scope="row">Số nhãn / Loại quan hệ</th><td data-label="Giữa kỳ">${cmp.midterm_core.node_labels} / ${cmp.midterm_core.relation_types}</td><td data-label="Thực thể">${cmp.enriched_entity_graph.node_labels} / ${cmp.enriched_entity_graph.relation_types}</td><td data-label="Full KG">${cmp.full_knowledge_graph.node_labels} / ${cmp.full_knowledge_graph.relation_types}</td></tr>
  `;

  const aud = qual.stratified_quality_audit;
  document.getElementById("audit-summary-box").innerHTML = `
    <strong>Kiểm định phân tầng kết hợp (${aud.combined_audit.total_sample_size} mẫu):</strong>
    ${aud.combined_audit.total_correct}/${aud.combined_audit.total_sample_size} khớp ngữ liệu gốc (<strong>${aud.combined_audit.overall_precision_pct}%</strong>) ·
    PABAK = <strong>${aud.enrichment_audit.pabak}</strong> · Balanced Cohen's κ = <strong>${aud.enrichment_audit.cohens_kappa}</strong> ·
    Đã hợp nhất <strong>${cmp.merged_duplicate_nodes}</strong> nút trùng biến thể và lọc <strong>${cmp.removed_noise_nodes}</strong> nút nhiễu <code>#</code>.
  `;

  const nm = enr.ner_metrics;
  document.getElementById("ner-macro-badge").textContent = `Accuracy ${(nm.accuracy * 100).toFixed(2)}% | Macro F1 ${(nm.macro_f1 * 100).toFixed(2)}%`;
  document.querySelector("#table-ner-metrics tbody").innerHTML = Object.entries(nm.per_class)
    .map(([cls, m]) => `<tr><th scope="row">${escHtml(cls)}</th><td data-label="Precision">${(m.precision * 100).toFixed(2)}%</td><td data-label="Recall">${(m.recall * 100).toFixed(2)}%</td><td data-label="F1"><strong>${(m.f1 * 100).toFixed(2)}%</strong></td><td data-label="Support">${m.support}</td></tr>`)
    .join("");

  const rm = enr.re_metrics;
  document.getElementById("re-macro-badge").textContent = `Accuracy ${(rm.accuracy * 100).toFixed(2)}% | Macro F1 ${(rm.macro_f1 * 100).toFixed(2)}%`;
  document.querySelector("#table-re-metrics tbody").innerHTML = Object.entries(rm.per_class)
    .map(([cls, m]) => `<tr><th scope="row">${escHtml(cls)}</th><td data-label="Precision">${(m.precision * 100).toFixed(2)}%</td><td data-label="Recall">${(m.recall * 100).toFixed(2)}%</td><td data-label="F1"><strong>${(m.f1 * 100).toFixed(2)}%</strong></td><td data-label="Support">${m.support}</td></tr>`)
    .join("");
}

/* ==================== INIT & EVENTS ==================== */
async function populateAutocomplete() {
  const res = await apiJson("/api/entity/search?q=&limit=50");
  const dl = document.getElementById("entity-datalist");
  dl.innerHTML = (res.results || []).map((r) => `<option value="${escHtml(r.name)}"></option>`).join("");
}

document.addEventListener("DOMContentLoaded", async () => {
  initTabs();

  // Theme toggle
  const btnTheme = document.getElementById("btn-theme-toggle");
  btnTheme.addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") ||
      (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    const next = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
  });

  // Filters
  document.getElementById("filter-topic").addEventListener("change", loadNewsFeed);
  document.getElementById("filter-sentiment").addEventListener("change", loadNewsFeed);
  document.getElementById("filter-news-q").addEventListener("input", () => {
    clearTimeout(window._qTimer);
    window._qTimer = setTimeout(loadNewsFeed, 220);
  });

  // Live refresh button
  document.getElementById("btn-refresh-news").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Đang thu thập RSS...";
    try {
      await apiJson("/api/news/refresh", { method: "POST" });
      await Promise.all([loadOverview(), loadNewsFeed(), loadEvaluation()]);
    } catch (err) {
      alert("Lỗi cập nhật tin: " + err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "↻ Cập nhật tin RSS";
    }
  });

  // GraphRAG events
  document.getElementById("graphrag-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runGraphRAGQuery();
  });
  document.querySelectorAll(".chip-btn[data-q]").forEach((btn) => {
    btn.addEventListener("click", () => runGraphRAGQuery(btn.dataset.q));
  });

  // Explorer events
  document.getElementById("btn-find-path").addEventListener("click", () => runFindPath());
  document.querySelectorAll(".path-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("path-src-input").value = btn.dataset.s;
      document.getElementById("path-tgt-input").value = btn.dataset.t;
      runFindPath(btn.dataset.s, btn.dataset.t);
    });
  });
  document.getElementById("btn-inspect-entity").addEventListener("click", async () => {
    const nid = await resolveEntityIdByInput(document.getElementById("entity-inspect-input").value);
    openEntityInExplorer(nid, document.getElementById("entity-inspect-input").value);
  });

  // SNA metric selector
  document.getElementById("select-ranking-metric").addEventListener("change", (e) => {
    renderRankingTable(e.target.value);
  });

  // SLM Colab URL config
  document.getElementById("slm-config-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = document.getElementById("slm-url-input").value;
    const status = await apiJson("/api/slm/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_base: url }),
    });
    updateSlmBadges(status);
    if (status && status.connected) {
      runGraphRAGQuery(undefined, false);
    }
  });

  // Load initial data in parallel
  await Promise.all([loadOverview(), loadNewsFeed(), loadSNA(), loadEvaluation(), populateAutocomplete()]);
  // Preload default examples in Tab 2 & Tab 3 silently (do not switch tab!)
  runGraphRAGQuery();
  runFindPath("hữu_châu", "doãn_quốc_đam");
  const initProf = await apiJson("/api/entity/ninh_dương_lan_ngọc?hops=2");
  if (initProf && initProf.entity) {
    document.getElementById("entity-profile-stats").innerHTML = `
      <div class="mini-stat"><div class="ms-lbl">Thực thể</div><div class="ms-val" style="font-size:0.85rem;">${escHtml(initProf.entity.name)}</div></div>
      <div class="mini-stat"><div class="ms-lbl">PageRank</div><div class="ms-val">${initProf.entity.pagerank}</div></div>
      <div class="mini-stat"><div class="ms-lbl">k-Core / Cụm</div><div class="ms-val">k=${initProf.entity.k_core} · C${initProf.entity.community}</div></div>
      <div class="mini-stat"><div class="ms-lbl">Lan tỏa 1-hop</div><div class="ms-val">${initProf.propagation.hop1_count}</div></div>
      <div class="mini-stat"><div class="ms-lbl">Lan tỏa 2-hop</div><div class="ms-val">${initProf.propagation.hop2_count}</div></div>
      <div class="mini-stat"><div class="ms-lbl">Tin / Cảm xúc</div><div class="ms-val">${initProf.entity.news_mentions} (+${initProf.entity.avg_sentiment.toFixed(2)})</div></div>
    `;
    renderInteractiveGraph("entity-svg-wrap", initProf.subgraph, openEntityInExplorer);
  }
});
