from __future__ import annotations

from fastapi.responses import HTMLResponse


ADMIN_DASHBOARD_HTML = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>자판기 서버 관리자</title>
  <style>
    :root{--bg:#f3f4f6;--panel:#fff;--line:#d7dde5;--text:#111827;--muted:#6b7280;--soft:#f8fafc;--navy:#243041;--navy-soft:#edf2f7;--ok:#166534;--ok-bg:#f0fdf4;--warn:#92400e;--warn-bg:#fffbeb;--danger:#9f1239;--danger-bg:#fef2f2}
    *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:"Malgun Gothic","Segoe UI",sans-serif}
    .shell{max-width:1560px;margin:0 auto;padding:28px 20px 40px}.header{margin-bottom:18px}.title{margin:0;font-size:30px;font-weight:800}.subtitle{margin:8px 0 0;color:var(--muted);font-size:14px}
    .panel{background:var(--panel);border:1px solid var(--line);border-radius:18px}.controls{padding:14px;display:grid;gap:12px;margin-bottom:16px}.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.label{min-width:80px;color:var(--muted);font-size:13px;font-weight:700}.stamp{margin-left:auto;color:var(--muted);font-size:13px}
    button,select,input{font:inherit}button,select,input[type="date"],input[type="text"]{border:1px solid var(--line);background:#fff;color:var(--text);border-radius:10px;padding:10px 12px}button{cursor:pointer}.primary,.tab.active,.preset.active{background:var(--navy);color:#fff;border-color:var(--navy)}
    .tabs,.presets{display:flex;gap:8px;flex-wrap:wrap}.page{display:none}.page.active{display:block}.grid4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-bottom:14px}.grid2{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:14px;margin-bottom:14px}.stack{display:grid;gap:14px}
    .card{padding:18px}.k{color:var(--muted);font-size:13px;font-weight:700;margin-bottom:12px}.v{font-size:28px;font-weight:800}.c{margin-top:8px;color:var(--muted);font-size:12px}.head{padding:16px 18px 0}.head h2{margin:0;font-size:16px;font-weight:800}.sub{margin-top:5px;color:var(--muted);font-size:12px}.body{padding:14px 18px 18px}
    table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:10px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}th{background:var(--soft);color:var(--muted);font-weight:700}tbody tr:last-child td{border-bottom:0}
    .mono{font-family:Consolas,"Courier New",monospace;font-size:12px}.muted{color:var(--muted)}.empty{padding:30px 12px;text-align:center;color:var(--muted);font-size:13px;background:var(--soft);border-radius:14px;border:1px dashed var(--line)}
    .badge{display:inline-flex;align-items:center;padding:5px 9px;border-radius:999px;border:1px solid var(--line);background:var(--soft);font-size:12px;font-weight:700}.badge.ok{background:var(--ok-bg);color:var(--ok)}.badge.warn{background:var(--warn-bg);color:var(--warn)}.badge.danger{background:var(--danger-bg);color:var(--danger)}
    .bar{display:grid;gap:10px}.bar-row{display:grid;grid-template-columns:120px 1fr 92px;gap:12px;align-items:center}.track{height:12px;background:var(--navy-soft);border-radius:999px;overflow:hidden}.fill{height:100%;background:var(--navy)}
    .donut{display:grid;grid-template-columns:180px 1fr;gap:14px;align-items:center}.legend{display:grid;gap:8px;font-size:13px}.legend-item{display:flex;justify-content:space-between;gap:12px;padding-bottom:8px;border-bottom:1px solid var(--line)}.legend-item:last-child{border-bottom:0;padding-bottom:0}.legend-left{display:flex;gap:8px;align-items:center}.sw{width:10px;height:10px;border-radius:999px;flex:0 0 10px}
    .info{display:grid;gap:12px}.info-item{padding-bottom:10px;border-bottom:1px solid var(--line)}.info-item:last-child{border-bottom:0;padding-bottom:0}.info-key{font-size:12px;color:var(--muted);margin-bottom:4px}.info-value{font-size:15px;font-weight:700}
    .form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.form-stack{display:grid;gap:12px}.result{min-height:22px;font-size:13px;color:var(--muted)}
    @media (max-width:1180px){.grid4,.grid3,.form-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.grid2,.donut{grid-template-columns:1fr}}@media (max-width:760px){.shell{padding:18px 12px 28px}.grid4,.grid3,.form-grid{grid-template-columns:1fr}.bar-row{grid-template-columns:1fr}.stamp{margin-left:0;width:100%}}
  </style>
</head>
<body>
  <div class="shell">
    <header class="header">
      <h1 class="title">자판기 서버 관리자</h1>
      <p class="subtitle">통합 현황, 자판기별 상세, 원격 관리까지 한 번에 확인하는 서버 관리자 화면입니다.</p>
    </header>
    <section class="controls panel">
      <div class="row">
        <div class="label">화면</div>
        <div class="tabs">
          <button class="tab active" data-tab="overview">통합 현황</button>
          <button class="tab" data-tab="machine">자판기별 상세</button>
          <button class="tab" data-tab="remote">원격 관리</button>
        </div>
        <div id="updatedAt" class="stamp">불러오는 중...</div>
      </div>
      <div class="row">
        <div class="label">기간</div>
        <div class="presets">
          <button class="preset" data-range="today">오늘</button>
          <button class="preset active" data-range="7d">최근 7일</button>
          <button class="preset" data-range="30d">최근 30일</button>
          <button class="preset" data-range="all">전체</button>
        </div>
      </div>
      <div class="row">
        <div class="label">상세 날짜</div>
        <input id="startDate" type="date" />
        <span class="muted">~</span>
        <input id="endDate" type="date" />
        <button id="applyDateBtn" class="primary">적용</button>
        <button id="refreshBtn">새로고침</button>
      </div>
    </section>
    <main id="overviewPage" class="page active">
      <section class="grid4">
        <article class="panel card"><div class="k">등록 자판기 수</div><div id="kpiMachines" class="v">-</div><div class="c">서버에 등록된 자판기 수</div></article>
        <article class="panel card"><div class="k">총 매출</div><div id="kpiNetSales" class="v">-</div><div class="c">선택 기간 기준</div></article>
        <article class="panel card"><div class="k">총 판매 수량</div><div id="kpiUnits" class="v">-</div><div class="c">선택 기간 기준</div></article>
        <article class="panel card"><div class="k">활성 알림 수</div><div id="kpiAlerts" class="v">-</div><div class="c">저재고 / 품절</div></article>
      </section>
      <section class="grid2">
        <section class="panel"><div class="head"><h2>자판기별 매출 비교</h2><div class="sub">선택 기간 순매출 막대 그래프</div></div><div class="body"><div id="machineBar"></div></div></section>
        <section class="panel"><div class="head"><h2>상품 매출 구성</h2><div class="sub">선택 기간 상품별 매출 비중</div></div><div class="body"><div id="productDonut"></div></div></section>
      </section>
      <section class="grid2">
        <div class="stack">
          <section class="panel"><div class="head"><h2>자판기 상태</h2><div class="sub">실시간 잔액, 현금, 최근 이벤트</div></div><div class="body"><div id="machinesTable"></div></div></section>
          <section class="panel"><div class="head"><h2>자판기 일별 매출</h2><div class="sub">자판기별 일별 매출 합산</div></div><div class="body"><div id="machineDailyTable"></div></div></section>
          <section class="panel"><div class="head"><h2>자판기 월별 매출</h2><div class="sub">자판기별 월별 매출 합산</div></div><div class="body"><div id="machineMonthlyTable"></div></div></section>
        </div>
        <div class="stack">
          <section class="panel"><div class="head"><h2>상품 일별 매출</h2><div class="sub">상품별 일별 판매 통계</div></div><div class="body"><div id="productDailyTable"></div></div></section>
          <section class="panel"><div class="head"><h2>상품 월별 매출</h2><div class="sub">상품별 월별 판매 통계</div></div><div class="body"><div id="productMonthlyTable"></div></div></section>
        </div>
      </section>
      <section class="grid2">
        <div class="stack">
          <section class="panel"><div class="head"><h2>활성 알림</h2><div class="sub">재고 부족 / 품절 알림</div></div><div class="body"><div id="alertsTable"></div></div></section>
          <section class="panel"><div class="head"><h2>최근 이벤트</h2><div class="sub">최신 이벤트 20건</div></div><div class="body"><div id="eventsTable"></div></div></section>
        </div>
        <section class="panel"><div class="head"><h2>서버 동기화 상태</h2><div class="sub">서버 간 실시간 동기화 결과</div></div><div class="body"><div id="syncTable"></div></div></section>
      </section>
    </main>
    <main id="machinePage" class="page">
      <section class="panel" style="margin-bottom:14px"><div class="body"><div class="row"><div class="label">자판기 선택</div><select id="machineSelect"></select></div></div></section>
      <section class="grid3">
        <article class="panel card"><div class="k">선택 자판기 매출</div><div id="machineNetSales" class="v">-</div><div class="c">선택 기간 기준</div></article>
        <article class="panel card"><div class="k">선택 자판기 판매 수량</div><div id="machineUnits" class="v">-</div><div class="c">선택 기간 기준</div></article>
        <article class="panel card"><div class="k">선택 자판기 활성 알림</div><div id="machineAlertCount" class="v">-</div><div class="c">현재 경고 수</div></article>
      </section>
      <section class="grid2">
        <section class="panel"><div class="head"><h2>자판기 기본 정보</h2><div class="sub">현재 서버, 잔액, 최근 이벤트</div></div><div class="body"><div id="machineInfo"></div></div></section>
        <section class="panel"><div class="head"><h2>자판기 재고 비교</h2><div class="sub">상품별 현재 재고</div></div><div class="body"><div id="inventoryBar"></div></div></section>
      </section>
      <section class="grid2">
        <div class="stack">
          <section class="panel"><div class="head"><h2>상품 재고 상세</h2><div class="sub">최대 재고와 임계치 포함</div></div><div class="body"><div id="inventoryTable"></div></div></section>
          <section class="panel"><div class="head"><h2>자판기 최근 이벤트</h2><div class="sub">선택 자판기 최신 이벤트</div></div><div class="body"><div id="machineEventsTable"></div></div></section>
        </div>
        <div class="stack">
          <section class="panel"><div class="head"><h2>자판기 일별 매출</h2><div class="sub">선택 자판기 일별 합산</div></div><div class="body"><div id="machineDailyDetail"></div></div></section>
          <section class="panel"><div class="head"><h2>자판기 월별 매출</h2><div class="sub">선택 자판기 월별 합산</div></div><div class="body"><div id="machineMonthlyDetail"></div></div></section>
        </div>
      </section>
    </main>
    <main id="remotePage" class="page">
      <section class="form-grid">
        <section class="panel"><div class="head"><h2>음료 이름 원격 변경</h2><div class="sub">서버 관리자에서 특정 자판기 음료 이름을 변경합니다.</div></div><div class="body form-stack">
          <select id="remoteMachineSelect"></select>
          <select id="remoteProductSelect"></select>
          <input id="newProductName" type="text" placeholder="새 음료 이름 입력" />
          <button id="renameSubmit" class="primary">음료 이름 변경</button>
          <div id="renameResult" class="result"></div>
        </div></section>
        <section class="panel"><div class="head"><h2>담당 서버 원격 변경</h2><div class="sub">자판기 담당 서버를 원격으로 재할당합니다.</div></div><div class="body form-stack">
          <select id="reassignMachineSelect"></select>
          <select id="targetServerSelect">
            <option value="server1|http://127.0.0.1:8001">server1 (8001)</option>
            <option value="server2|http://127.0.0.1:8002">server2 (8002)</option>
          </select>
          <button id="reassignSubmit" class="primary">담당 서버 변경</button>
          <div id="reassignResult" class="result"></div>
        </div></section>
      </section>
      <section class="panel" style="margin-top:14px"><div class="head"><h2>원격 명령 상태</h2><div class="sub">대기 / 적용 / 실패 상태를 확인합니다.</div></div><div class="body"><div id="remoteCommandsTable"></div></div></section>
    </main>
  </div>
  <script>
    const state={tab:'overview',preset:'7d',startDate:'',endDate:'',machineId:'',remoteMachineId:'',reassignMachineId:'',machines:[],inventoryByMachine:{}};
    const palette=['#243041','#4b5563','#6b7280','#94a3b8','#cbd5e1','#e2e8f0'];
    const won=v=>`${Number(v||0).toLocaleString('ko-KR')}원`;
    const num=v=>`${Number(v||0).toLocaleString('ko-KR')}`;
    const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
    const localIso=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
    function day(offset=0){const d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()+offset);return localIso(d)}
    function setPreset(range){state.preset=range;if(range==='today'){state.startDate=day(0);state.endDate=day(0)}else if(range==='7d'){state.startDate=day(-6);state.endDate=day(0)}else if(range==='30d'){state.startDate=day(-29);state.endDate=day(0)}else{state.startDate='';state.endDate=''};startDate.value=state.startDate;endDate.value=state.endDate;document.querySelectorAll('.preset').forEach(b=>b.classList.toggle('active',b.dataset.range===range))}
    function setTab(tab){state.tab=tab;document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));overviewPage.classList.toggle('active',tab==='overview');machinePage.classList.toggle('active',tab==='machine');remotePage.classList.toggle('active',tab==='remote')}
    function query(params){const s=new URLSearchParams();Object.entries(params).forEach(([k,v])=>{if(v!==undefined&&v!==null&&v!=='')s.set(k,v)});const q=s.toString();return q?`?${q}`:''}
    async function j(url, options){const r=await fetch(url,{cache:'no-store',...options});if(!r.ok)throw new Error(await r.text()||`${r.status}`);return r.json()}
    function empty(msg){return `<div class="empty">${esc(msg)}</div>`}
    function table(cols,rows,msg='데이터가 없습니다.'){if(!rows||rows.length===0)return empty(msg);const head=cols.map(c=>`<th>${c.label}</th>`).join('');const body=rows.map(row=>`<tr>${cols.map(c=>`<td>${c.render(row)}</td>`).join('')}</tr>`).join('');return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`}
    function bar(rows,key,label,msg,fmt){if(!rows||!rows.length)return empty(msg);const max=Math.max(...rows.map(r=>Number(r[key]||0)),1);return `<div class="bar">${rows.map(r=>{const v=Number(r[key]||0);const w=Math.max(4,Math.round(v/max*100));return `<div class="bar-row"><div><strong>${esc(r[label])}</strong></div><div class="track"><div class="fill" style="width:${w}%"></div></div><div style="text-align:right">${fmt(v)}</div></div>`}).join('')}</div>`}
    function p2c(cx,cy,r,a){const rad=(a-90)*Math.PI/180;return {x:cx+r*Math.cos(rad),y:cy+r*Math.sin(rad)}}
    function arc(cx,cy,r,a0,a1){const s=p2c(cx,cy,r,a1);const e=p2c(cx,cy,r,a0);const large=a1-a0<=180?'0':'1';return `M ${s.x} ${s.y} A ${r} ${r} 0 ${large} 0 ${e.x} ${e.y}`}
    function donut(rows){if(!rows||!rows.length)return empty('기간 내 상품 매출 데이터가 없습니다.');const total=rows.reduce((s,r)=>s+Number(r.net_sales||0),0);if(!total)return empty('기간 내 상품 매출 데이터가 없습니다.');let a=0;const items=rows.slice(0,6).map((r,i)=>{const v=Number(r.net_sales||0);const p=v/total;const x={color:palette[i%palette.length],label:r.product_name,value:v,ratio:p,path:arc(100,100,72,a,a+p*360)};a+=p*360;return x});const svg=`<svg viewBox="0 0 200 200" width="180" height="180"><circle cx="100" cy="100" r="72" fill="none" stroke="#e5e7eb" stroke-width="24"></circle>${items.map(s=>`<path d="${s.path}" fill="none" stroke="${s.color}" stroke-width="24"></path>`).join('')}<circle cx="100" cy="100" r="48" fill="white"></circle><text x="100" y="94" text-anchor="middle" style="font-size:12px;fill:#6b7280;">총 매출</text><text x="100" y="114" text-anchor="middle" style="font-size:16px;font-weight:700;fill:#111827;">${num(total)}</text></svg>`;const legend=items.map(s=>`<div class="legend-item"><div class="legend-left"><span class="sw" style="background:${s.color}"></span><div><div><strong>${esc(s.label)}</strong></div><div class="muted">${Math.round(s.ratio*100)}%</div></div></div><div>${won(s.value)}</div></div>`).join('');return `<div class="donut"><div>${svg}</div><div class="legend">${legend}</div></div>`}
    const alertBadge=t=>t==='OUT_OF_STOCK'?'<span class="badge danger">품절</span>':t==='LOW_STOCK'?'<span class="badge warn">저재고</span>':`<span class="badge">${esc(t)}</span>`;
    const syncBadge=t=>t==='SYNCED'?'<span class="badge ok">동기화 완료</span>':t==='DUPLICATED'?'<span class="badge warn">중복 수신</span>':t==='APPLIED'?'<span class="badge ok">적용 완료</span>':t==='PENDING'?'<span class="badge warn">대기</span>':`<span class="badge danger">${esc(t)}</span>`;
    const eventMeta={
      INSERT:{label:'금액 투입',cls:'info'},
      SALE:{label:'판매 완료',cls:'ok'},
      STOCK_SALE:{label:'재고 차감',cls:'info'},
      REFUND:{label:'환불',cls:'warn'},
      DISPENSE_CHANGE:{label:'잔돈 배출',cls:'info'},
      COLLECT:{label:'현금 회수',cls:'warn'},
      REFILL_CASH:{label:'잔돈 보충',cls:'ok'},
      STOCK_REFILL:{label:'재고 보충',cls:'ok'},
      STOCK_OUT_OF_STOCK:{label:'품절 처리',cls:'danger'},
      STOCK_MANUAL_ADJUST:{label:'재고 수동 조정',cls:'warn'},
      ADMIN_PRODUCT_UPDATED:{label:'로컬 상품 수정',cls:'info'},
      REMOTE_PRODUCT_UPDATED:{label:'원격 상품 수정',cls:'warn'},
      REMOTE_COMMAND_ACK:{label:'원격 명령 적용',cls:'ok'},
      ADMIN_INVENTORY_SYNC:{label:'재고 동기화',cls:''},
      ADMIN_PRODUCT_REFILL_TO_MAX:{label:'최대 재고 보충',cls:'ok'},
      ADMIN_PRODUCT_STOCK_ADJUSTED:{label:'재고 조정 기록',cls:'warn'},
      ADMIN_CASH_REFILL_TO_MINIMUM:{label:'잔돈 기준치 보충',cls:'ok'},
      ADMIN_CASH_COLLECT:{label:'현금 수거 기록',cls:'warn'},
      ADMIN_PASSWORD_CHANGED:{label:'관리자 비밀번호 변경',cls:'warn'},
      ADMIN_SERVER_CONFIG_APPLIED:{label:'서버 설정 적용',cls:'ok'},
      SERVER_REASSIGNED:{label:'서버 재할당',cls:'warn'},
    };
    const commandMeta={
      RENAME_PRODUCT:{label:'음료 이름 변경',cls:'warn'},
      REASSIGN_SERVER:{label:'담당 서버 변경',cls:'warn'},
    };
    function eventBadge(t){const meta=eventMeta[t]||{label:t,cls:''};const cls=meta.cls?` ${meta.cls}`:'';return `<span class="badge${cls}">${esc(meta.label)}</span>`}
    function commandBadge(t){const meta=commandMeta[t]||{label:t,cls:''};const cls=meta.cls?` ${meta.cls}`:'';return `<span class="badge${cls}">${esc(meta.label)}</span>`}
    function machineInfoBlock(status){if(!status)return empty('자판기 정보를 찾을 수 없습니다.');return `<div class="info"><div class="info-item"><div class="info-key">자판기 ID</div><div class="info-value">${esc(status.machine_id)}</div></div><div class="info-item"><div class="info-key">담당 서버</div><div class="info-value">${esc(status.server_id||'-')}</div></div><div class="info-item"><div class="info-key">현재 잔액</div><div class="info-value">${won(status.current_balance)}</div></div><div class="info-item"><div class="info-key">누적 현금</div><div class="info-value">${won(status.total_cash_amount)}</div></div><div class="info-item"><div class="info-key">마지막 이벤트</div><div class="info-value">${eventBadge(status.last_event_type||'-')}</div><div class="muted mono">${esc(status.last_event_at||'-')}</div></div></div>`}
    async function ensureInventory(machineId){if(!machineId)return []; const rows=await j(`/api/v1/admin/machines/${encodeURIComponent(machineId)}/inventory`); state.inventoryByMachine[machineId]=rows; return rows}
    async function loadMachines(){const rows=await j('/api/v1/admin/machines');state.machines=rows;const fallback=rows[0]?.machine_id||'';state.machineId=rows.some(r=>r.machine_id===state.machineId)?state.machineId:fallback;state.remoteMachineId=rows.some(r=>r.machine_id===state.remoteMachineId)?state.remoteMachineId:state.machineId;state.reassignMachineId=rows.some(r=>r.machine_id===state.reassignMachineId)?state.reassignMachineId:state.machineId;const options=rows.map(r=>`<option value="${esc(r.machine_id)}">${esc(r.machine_id)} (${esc(r.server_id||'-')})</option>`).join('')||'<option value="">자판기 없음</option>';machineSelect.innerHTML=options;remoteMachineSelect.innerHTML=options;reassignMachineSelect.innerHTML=options;machineSelect.value=state.machineId;remoteMachineSelect.value=state.remoteMachineId;reassignMachineSelect.value=state.reassignMachineId}
    async function loadOverview(){const d=query({start_date:state.startDate,end_date:state.endDate});const [machines,mstats,pstats,mdaily,mmonthly,pdaily,pmonthly,alerts,sync,events]=await Promise.all([j('/api/v1/admin/machines'),j(`/api/v1/admin/stats/machines${d}`),j(`/api/v1/admin/stats/products${d}`),j(`/api/v1/admin/stats/machines/daily${d}`),j(`/api/v1/admin/stats/machines/monthly${d}`),j(`/api/v1/admin/stats/products/daily${d}`),j(`/api/v1/admin/stats/products/monthly${d}`),j('/api/v1/admin/alerts'),j('/api/v1/admin/sync-status'),j(`/api/v1/admin/events/recent${query({start_date:state.startDate,end_date:state.endDate,limit:20})}`)]);kpiMachines.textContent=num(machines.length);kpiNetSales.textContent=won(mstats.reduce((s,r)=>s+Number(r.net_sales||0),0));kpiUnits.textContent=num(mstats.reduce((s,r)=>s+Number(r.units_sold||0),0));kpiAlerts.textContent=num(alerts.length);machineBar.innerHTML=bar(mstats,'net_sales','machine_id','자판기 매출 데이터가 없습니다.',won);productDonut.innerHTML=donut(pstats);machinesTable.innerHTML=table([{label:'자판기',render:r=>`<strong>${esc(r.machine_id)}</strong><div class="muted">${esc(r.server_id||'-')}</div>`},{label:'현재 잔액',render:r=>won(r.current_balance)},{label:'누적 현금',render:r=>won(r.total_cash_amount)},{label:'마지막 이벤트',render:r=>`${eventBadge(r.last_event_type||'-')}<div class="muted mono">${esc(r.last_event_at||'-')}</div>`}],machines,'자판기 상태가 없습니다.');machineDailyTable.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'자판기',render:r=>esc(r.machine_id)},{label:'건수',render:r=>num(r.sales_count)},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],mdaily,'일별 자판기 매출이 없습니다.');machineMonthlyTable.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'자판기',render:r=>esc(r.machine_id)},{label:'건수',render:r=>num(r.sales_count)},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],mmonthly,'월별 자판기 매출이 없습니다.');productDailyTable.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'상품',render:r=>`<strong>${esc(r.product_name)}</strong><div class="muted mono">${esc(r.product_id)}</div>`},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],pdaily,'일별 상품 매출이 없습니다.');productMonthlyTable.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'상품',render:r=>`<strong>${esc(r.product_name)}</strong><div class="muted mono">${esc(r.product_id)}</div>`},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],pmonthly,'월별 상품 매출이 없습니다.');alertsTable.innerHTML=table([{label:'자판기',render:r=>esc(r.machine_id)},{label:'상품',render:r=>`<strong>${esc(r.product_name)}</strong><div class="muted mono">${esc(r.product_id)}</div>`},{label:'상태',render:r=>alertBadge(r.alert_type)},{label:'재고',render:r=>`${num(r.current_stock)} / 기준 ${num(r.threshold)}`}],alerts,'활성 알림이 없습니다.');syncTable.innerHTML=table([{label:'이벤트',render:r=>`<span class="mono">${esc(r.event_id)}</span>`},{label:'대상 서버',render:r=>esc(r.target_server)},{label:'상태',render:r=>syncBadge(r.status)},{label:'시각',render:r=>`<span class="mono">${esc(r.synced_at||'-')}</span>`}],sync.slice(0,20),'동기화 기록이 없습니다.');eventsTable.innerHTML=table([{label:'유형',render:r=>eventBadge(r.event_type)},{label:'자판기',render:r=>esc(r.machine_id)},{label:'발생 시각',render:r=>`<span class="mono">${esc(r.occurred_at)}</span>`},{label:'출처',render:r=>esc(r.source)}],events,'최근 이벤트가 없습니다.')}
    async function loadMachineDetail(){const id=state.machineId;if(!id){machineInfo.innerHTML=empty('선택 가능한 자판기가 없습니다.');return}const d=query({machine_id:id,start_date:state.startDate,end_date:state.endDate});const [machines,inventory,mdaily,mmonthly,events,alerts,mstats]=await Promise.all([j(`/api/v1/admin/machines${query({machine_id:id})}`),ensureInventory(id),j(`/api/v1/admin/stats/machines/daily${d}`),j(`/api/v1/admin/stats/machines/monthly${d}`),j(`/api/v1/admin/events/recent${query({machine_id:id,start_date:state.startDate,end_date:state.endDate,limit:20})}`),j(`/api/v1/admin/alerts${query({machine_id:id})}`),j(`/api/v1/admin/stats/machines${d}`)]);const info=machines[0]||null;const stat=mstats[0]||{net_sales:0,units_sold:0};machineNetSales.textContent=won(stat.net_sales||0);machineUnits.textContent=num(stat.units_sold||0);machineAlertCount.textContent=num(alerts.length);machineInfo.innerHTML=machineInfoBlock(info);inventoryBar.innerHTML=bar(inventory,'stock','product_name','재고 데이터가 없습니다.',num);inventoryTable.innerHTML=table([{label:'상품',render:r=>`<strong>${esc(r.product_name)}</strong><div class="muted mono">${esc(r.product_id)}</div>`},{label:'가격',render:r=>won(r.price)},{label:'재고',render:r=>num(r.stock)},{label:'최대재고',render:r=>num(r.max_stock)},{label:'임계치',render:r=>num(r.low_stock_threshold)}],inventory,'재고 데이터가 없습니다.');machineEventsTable.innerHTML=table([{label:'유형',render:r=>eventBadge(r.event_type)},{label:'시각',render:r=>`<span class="mono">${esc(r.occurred_at)}</span>`},{label:'출처',render:r=>esc(r.source)},{label:'이벤트 ID',render:r=>`<span class="mono">${esc(r.event_id)}</span>`}],events,'이벤트가 없습니다.');machineDailyDetail.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'건수',render:r=>num(r.sales_count)},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],mdaily,'일별 매출이 없습니다.');machineMonthlyDetail.innerHTML=table([{label:'기간',render:r=>esc(r.period)},{label:'건수',render:r=>num(r.sales_count)},{label:'판매수량',render:r=>num(r.units_sold)},{label:'매출',render:r=>won(r.net_sales)}],mmonthly,'월별 매출이 없습니다.');await loadRemoteProductOptions(state.remoteMachineId)}
    async function loadRemoteProductOptions(machineId){if(!machineId){remoteProductSelect.innerHTML='<option value="">상품 없음</option>';return}const inventory=await ensureInventory(machineId);remoteProductSelect.innerHTML=inventory.map(r=>`<option value="${esc(r.product_id)}">${esc(r.product_name)} (${esc(r.product_id)})</option>`).join('')||'<option value="">상품 없음</option>'}
    async function loadRemoteCommands(){const machineId=state.remoteMachineId||'';const rows=await j(`/api/v1/admin/remote-commands${query({machine_id:machineId,limit:50})}`);remoteCommandsTable.innerHTML=table([{label:'명령 ID',render:r=>`<span class="mono">${esc(r.command_id)}</span>`},{label:'자판기',render:r=>esc(r.machine_id)},{label:'유형',render:r=>commandBadge(r.command_type)},{label:'상태',render:r=>syncBadge(r.status)},{label:'발행 시각',render:r=>`<span class="mono">${esc(r.issued_at||'-')}</span>`},{label:'메시지',render:r=>esc(r.last_message||'')}],rows,'원격 명령 이력이 없습니다.')}
    async function renameProduct(){const machineId=state.remoteMachineId||remoteMachineSelect.value;const productId=remoteProductSelect.value;const newName=newProductName.value.trim();if(!machineId||!productId||!newName){renameResult.textContent='자판기, 상품, 새 이름을 모두 입력해야 합니다.';return}renameResult.textContent='요청 전송 중...';try{const res=await j(`/api/v1/admin/machines/${encodeURIComponent(machineId)}/products/${encodeURIComponent(productId)}/rename`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({new_name:newName,actor:'server_admin_ui'})});renameResult.textContent=`원격 이름 변경 명령 생성 완료: ${res.command_id}`;newProductName.value='';await loadAll()}catch(err){renameResult.textContent=`실패: ${err.message}`}}
    async function reassignServer(){const machineId=state.reassignMachineId||reassignMachineSelect.value;const raw=targetServerSelect.value;if(!machineId||!raw){reassignResult.textContent='대상 자판기와 서버를 선택해야 합니다.';return}const [serverId,apiUrl]=raw.split('|');reassignResult.textContent='요청 전송 중...';try{const res=await j(`/api/v1/admin/machines/${encodeURIComponent(machineId)}/reassign-server`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({new_server_id:serverId,new_server_api_base_url:apiUrl,actor:'server_admin_ui'})});reassignResult.textContent=`담당 서버 변경 명령 생성 완료: ${res.command_id}`;await loadAll()}catch(err){reassignResult.textContent=`실패: ${err.message}`}}
    async function loadAll(){updatedAt.textContent=`갱신 시각 ${new Date().toLocaleString('ko-KR')}`;await loadMachines();await loadOverview();await loadMachineDetail();await loadRemoteProductOptions(state.remoteMachineId);await loadRemoteCommands()}
    document.querySelectorAll('.preset').forEach(b=>b.addEventListener('click',async()=>{setPreset(b.dataset.range);await loadAll()}));
    document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
    applyDateBtn.addEventListener('click',async()=>{state.startDate=startDate.value;state.endDate=endDate.value;document.querySelectorAll('.preset').forEach(b=>b.classList.remove('active'));await loadAll()});
    refreshBtn.addEventListener('click',loadAll);
    machineSelect.addEventListener('change',async e=>{state.machineId=e.target.value;await loadMachineDetail()});
    remoteMachineSelect.addEventListener('change',async e=>{state.remoteMachineId=e.target.value;await loadRemoteProductOptions(state.remoteMachineId);await loadRemoteCommands()});
    reassignMachineSelect.addEventListener('change',async e=>{state.reassignMachineId=e.target.value;await loadRemoteCommands()});
    renameSubmit.addEventListener('click',renameProduct);
    reassignSubmit.addEventListener('click',reassignServer);
    setPreset('7d');
    setTab('overview');
    loadAll();
    setInterval(loadAll,15000);
  </script>
</body>
</html>
"""


def render_admin_dashboard() -> HTMLResponse:
    return HTMLResponse(content=ADMIN_DASHBOARD_HTML)
