
(function(){
  var deck=document.getElementById('deck');
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var progress=document.getElementById('progress');
  var pageInfo=document.getElementById('pageInfo');
  var secInfo=document.getElementById('secInfo');
  var microbar=document.getElementById('microbar');
  var notesPanel=document.getElementById('notes');
  var notesTxt=document.getElementById('notesTxt');
  var overview=document.getElementById('overview');
  var ovGrid=document.getElementById('ovGrid');
  var help=document.getElementById('help');
  var hint=document.getElementById('hint');
  var demo=document.getElementById('demo');
  var cur=0,notesOn=false,ovOpen=false,helpOpen=false,demoOpen=false,mbTimer=null;

  var SEC=(window.DECK_CONFIG&&window.DECK_CONFIG.SEC)||[];

  function scale(){
    var s=Math.min(window.innerWidth/1280,window.innerHeight/720);
    deck.style.setProperty('--s',s);
    var r=deck.getBoundingClientRect();
    var full=(r.width>=window.innerWidth-2&&r.height>=window.innerHeight-2);
    pageInfo.style.opacity=full?'0':'1';
    secInfo.style.opacity=full?'0':'1';
  }
  window.addEventListener('resize',scale);scale();

  function show(i){
    cur=(i+slides.length)%slides.length;
    slides.forEach(function(sl,k){sl.classList.toggle('active',k===cur)});
    render();
  }
  function render(){
    progress.style.width=((cur+1)/slides.length*100)+'%';
    pageInfo.textContent=(cur+1)+' / '+slides.length;
    secInfo.textContent=SEC[cur]||'';
    notesTxt.textContent=slides[cur].getAttribute('data-notes')||'';
    if(notesOn&&!notesTxt.textContent){closeNotes();}
    maybeType();
    try{history.replaceState(null,'','#'+(cur+1));}catch(e){}
  }

  function toggleNotes(){notesOn=!notesOn;notesPanel.classList.toggle('open',notesOn);}
  function closeNotes(){notesOn=false;notesPanel.classList.remove('open');}
  function toggleFs(){if(document.fullscreenElement){document.exitFullscreen()}else{document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen()}}

  // ---- 打字机（P6 代码框）----
  var twTimers={};
  function clearTw(){for(var k in twTimers){if(twTimers[k])clearInterval(twTimers[k]);}twTimers={};}
  function typeEl(el){
    if(!el)return;
    clearTw();
    var text=el.getAttribute('data-text')||el.textContent;
    el.setAttribute('data-text',text);
    el.textContent='';
    var span=document.createElement('span');span.className='caret';el.appendChild(span);
    var i=0;
    var t=setInterval(function(){
      if(i<text.length){el.insertBefore(document.createTextNode(text.charAt(i)),span);i++;}
      else{clearInterval(t);}
    },55);
    twTimers[el]=t;
  }
  function maybeType(){
    var sl=slides[cur];
    if(!sl||!sl.querySelector('#p6stage')){clearTw();return;}
    var ap=sl.querySelector('#p6stage .panel.active');
    var cb=ap?ap.querySelector('.codebox.tw'):null;
    if(cb)typeEl(cb);
  }

  // ---- P6 坏/好 Prompt 切换 ----
  [].forEach.call(document.querySelectorAll('.ptab'),function(b){
    b.addEventListener('click',function(e){
      e.stopPropagation();
      [].forEach.call(document.querySelectorAll('.ptab'),function(x){x.classList.remove('active')});
      b.classList.add('active');
      var tab=b.getAttribute('data-tab');
      [].forEach.call(document.querySelectorAll('#p6stage .panel'),function(p){p.classList.toggle('active',p.getAttribute('data-panel')===tab)});
      var cb=document.querySelector('#p6stage .panel.active .codebox.tw');
      if(cb)typeEl(cb);
    });
  });

  // ---- 顶部进度线（仅展示，不响应点击）----

  // ---- 底部悬停浮现微胶囊 ----
  function showMbar(){clearTimeout(mbTimer);microbar.classList.add('show');}
  function hideMbarSoon(){clearTimeout(mbTimer);mbTimer=setTimeout(function(){microbar.classList.remove('show');},2000);}
  window.addEventListener('mousemove',function(e){
    if(e.clientY>=window.innerHeight-36){showMbar();}else{hideMbarSoon();}
  });
  microbar.addEventListener('mouseenter',showMbar);
  microbar.addEventListener('mouseleave',hideMbarSoon);

  // ---- 总览网格（G）----
  function openOverview(){
    ovOpen=true;overview.classList.add('open');
    ovGrid.innerHTML='';
    var sf=250/1280;
    slides.forEach(function(sl,k){
      var th=document.createElement('div');th.className='thumb';
      var inner=sl.cloneNode(true);
      inner.classList.remove('active');
      inner.style.position='relative';inner.style.inset='auto';
      inner.style.opacity='1';inner.style.visibility='visible';
      inner.style.width='1280px';inner.style.height='720px';
      inner.style.transform='scale('+sf+')';
      inner.style.transformOrigin='top left';
      var num=document.createElement('span');num.className='num';num.textContent=k+1;
      th.appendChild(inner);th.appendChild(num);
      th.onclick=function(){closeOverview();show(k);};
      ovGrid.appendChild(th);
    });
  }
  function closeOverview(){ovOpen=false;overview.classList.remove('open');}
  overview.addEventListener('click',function(e){if(e.target===overview||e.target.id==='ovTitle')closeOverview();});

  // ---- 帮助（?）----
  function openHelp(){helpOpen=true;help.classList.add('open');}
  function closeHelp(){helpOpen=false;help.classList.remove('open');}
  help.addEventListener('click',function(e){if(e.target===help)closeHelp();});

  // ---- 伪终端 Demo（D）----
  var DEMO_LINES=[
    {t:'agent> 任务：为订单模块新增查询接口',c:'in'},
    {t:'agent> 读取项目上下文（AGENTS.md / ARCHITECTURE.md）…',c:'in'},
    {t:'✓ 已加载：编码规范 · 架构说明 · 测试指南',c:'ok'},
    {t:'agent> grep -rn "OrderService" src/order/',c:'in'},
    {t:'✓ 定位 OrderService（src/order/service.py）',c:'ok'},
    {t:'agent> 设计方案：GET /orders/{id}/detail',c:'out'},
    {t:'agent> 修改代码：src/order/service.py',c:'in'},
    {t:'agent> 补充测试：tests/order/test_query.py',c:'in'},
    {t:'agent> pytest tests/order/ -q',c:'in'},
    {t:'✓ 14 passed, 0 failed',c:'ok'},
    {t:'agent> [Feedback] 边界条件：订单不存在 → 已补充判断',c:'out'},
    {t:'✓ 完成：修改 2 个文件，测试通过，范围可控',c:'ok'}
  ];
  var demoT=null;
  function demoReset(){var b=document.getElementById('termBody');b.innerHTML='';}
  function runDemo(){
    clearTimeout(demoT);demoReset();
    var body=document.getElementById('termBody');
    var li=0;
    function next(){
      if(li>=DEMO_LINES.length)return;
      var it=DEMO_LINES[li++];
      var div=document.createElement('div');div.className='tl '+it.c;
      body.appendChild(div);
      if(it.c==='in'){
        var caret=document.createElement('span');caret.className='caret';div.appendChild(caret);
        var i=0;
        (function step(){
          if(i<it.t.length){
            div.insertBefore(document.createTextNode(it.t.charAt(i)),caret);
            i++;demoT=setTimeout(step,26);
          }else{
            div.removeChild(caret);
            demoT=setTimeout(next,200);
          }
          body.scrollTop=body.scrollHeight;
        })();
      }else{
        div.textContent=it.t;
        body.scrollTop=body.scrollHeight;
        demoT=setTimeout(next,it.c==='ok'?340:240);
      }
    }
    next();
  }
  function openDemo(){demoOpen=true;demo.classList.add('open');runDemo();}
  function closeDemo(){demoOpen=false;demo.classList.remove('open');clearTimeout(demoT);clearTw();}
  demo.addEventListener('click',function(e){if(e.target===demo)closeDemo();});
  document.getElementById('demoReplay').onclick=function(){runDemo();};

  // ---- 键盘 ----
  document.addEventListener('keydown',function(e){
    if(helpOpen){if(e.key==='Escape')closeHelp();return;}
    if(ovOpen){if(e.key==='Escape'||e.key==='g'||e.key==='G')closeOverview();return;}
    if(demoOpen){if(e.key==='Escape'||e.key==='d'||e.key==='D')closeDemo();return;}
    if(e.key==='Escape'){if(notesOn){closeNotes();}return;}
    if(e.key==='ArrowRight'||e.key==='PageDown'||e.key===' '){e.preventDefault();show(cur+1);}
    else if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();show(cur-1);}
    else if(e.key==='Home'){show(0);}
    else if(e.key==='End'){show(slides.length-1);}
    else if(e.key==='n'||e.key==='N'){toggleNotes();}
    else if(e.key==='f'||e.key==='F'){toggleFs();}
    else if(e.key==='g'||e.key==='G'){openOverview();}
    else if(e.key==='d'||e.key==='D'){openDemo();}
    else if(e.key==='?'||e.key==='h'||e.key==='H'){openHelp();}
  });

  // ---- 微胶囊按钮 ----
  document.getElementById('mbDemo').onclick=function(){if(demoOpen){closeDemo();}else{openDemo();}hideMbarSoon();};
  document.getElementById('mbNotes').onclick=function(){toggleNotes();hideMbarSoon();};
  document.getElementById('mbFs').onclick=function(){toggleFs();hideMbarSoon();};

  // ---- 首次提示 5 秒后淡出 ----
  hint.classList.add('show');
  setTimeout(function(){hint.classList.remove('show');},5000);

  var h=parseInt((location.hash||'').replace('#',''),10);
  show(isNaN(h)?0:(h-1));
})();
