# -*- coding: utf-8 -*-
"""六块交互动效页生成器：archify 拓扑 + huashu-motion 时间轴，同一张内联 SVG。"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = r"C:\Users\Aorus\Desktop\Knowledge\Work\中艺AI大赛\Output\技术复盘知识包\内容"

TPL = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ ｜ 交互动效</title>
<style>
:root{--paper:#f8fafb;--ink:#152b3a;--muted:#617380;--line:#dbe3eb;--light:#f1f5fc;
--blue:#165df3;--green:#1d8d76;--orange:#e88842;--purple:#7256c6;
--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
*{margin:0;padding:0;box-sizing:border-box}
html,body{height:100%}
body{background:var(--paper);color:var(--ink);display:flex;flex-direction:column;overflow:hidden;
font:14.5px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}
.bar{display:flex;align-items:baseline;gap:14px;padding:13px 24px;background:#fff;border-bottom:1px solid var(--line)}
.bar .k{font-family:var(--mono);font-size:10px;letter-spacing:.16em;color:var(--blue);white-space:nowrap}
.bar h1{font-size:15px;font-weight:700}
.bar .btn{font:inherit;font-size:12.5px;color:var(--muted);background:#fff;border:1px solid var(--line);
border-radius:6px;padding:5px 13px;cursor:pointer;transition:.18s}
.bar .btn:hover{color:var(--blue);border-color:var(--blue)}
.bar .r{margin-left:auto;font-family:var(--mono);font-size:10.5px;color:#8b9aa8}
.app{flex:1;display:grid;grid-template-columns:1fr 366px;min-height:0}
.left{position:relative;display:flex;align-items:center;justify-content:center;padding:16px;min-width:0}
#svg{width:100%;height:100%;max-width:1180px}
.nd{cursor:pointer}
.nd rect{fill:#fff;stroke:#c9d6e2;stroke-width:1.3;transition:stroke .25s,fill .25s}
.nd text{fill:var(--ink);font-size:11px;font-weight:600;pointer-events:none}
.nd .sub{font-size:9px;font-weight:400;fill:var(--muted)}
.nd:hover rect{stroke:var(--blue);stroke-width:1.8}
.nd.sel rect{stroke:var(--blue);stroke-width:2;fill:#f3f7ff}
.nd.dim{opacity:.28}
.eg{fill:none;stroke:#c2cfdd;stroke-width:1.3}
.eg.up{stroke:#1d8d76}
.eglbl{font-size:9px;fill:#8b9aa8}
.eglbl.up{fill:#1d8d76}
.bd{fill:none;stroke-width:1;stroke-dasharray:5 4;opacity:0;transition:opacity .55s}
.bd-lb{font-family:var(--mono);font-size:9px;letter-spacing:.12em;opacity:0;transition:opacity .55s}
.side{border-left:1px solid var(--line);background:#fff;overflow-y:auto;padding:20px 22px 36px}
.side::-webkit-scrollbar{width:8px}
.side::-webkit-scrollbar-thumb{background:#dde5ee;border-radius:8px}
.side .lead{font-size:13.2px;color:var(--muted);line-height:1.76;margin-bottom:14px}
.side .lead b{color:var(--ink)}
.kpi{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:var(--line);
border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-bottom:15px}
.kpi div{background:#fff;padding:11px 13px}
.kpi .n{font-family:var(--mono);font-size:20px;font-weight:700;letter-spacing:-.02em}
.kpi .l{font-size:10.5px;color:var(--muted);margin-top:2px}
.sec{margin-bottom:13px}
.sec .t{font-family:var(--mono);font-size:9.5px;letter-spacing:.14em;color:var(--blue);margin-bottom:4px}
.sec .v{font-size:13px;line-height:1.7}
.sec .v.mut{color:var(--muted)}
.gap{background:#fff8f0;border:1px solid #f0d0ae;border-radius:8px;padding:11px 13px}
.gap .t{font-size:10px;letter-spacing:.12em;color:var(--orange);font-family:var(--mono);margin-bottom:3px}
.gap p{font-size:12.4px;color:#7a5636;line-height:1.66}
.hint{position:absolute;left:50%;transform:translateX(-50%);bottom:8px;
font-family:var(--mono);font-size:10.5px;color:#9aa9b8;white-space:nowrap}
@media(max-width:980px){.app{grid-template-columns:1fr;grid-template-rows:1fr auto}
.side{border-left:none;border-top:1px solid var(--line);max-height:38vh}}
</style>
</head>
<body>
<div class="bar">
  <span class="k">__NO__</span><h1>__TITLE__</h1>
  <button class="btn" id="replay">重播动效</button>
  <button class="btn" id="fit">全部展开</button>
  <span class="r">拓扑 × 时间轴 · 悬停看依赖 · 点击看详情</span>
</div>
<div class="app">
  <div class="left"><svg id="svg" viewBox="0 0 1120 700" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hint">悬停节点看它牵连谁 · 点击看这一层的详情 · 空格重播</div></div>
  <aside class="side" id="side"></aside>
</div>
<script>
var DATA = __DATA__;
(function(){
'use strict';
var NS='http://www.w3.org/2000/svg';
var svg=document.getElementById('svg'), side=document.getElementById('side');
var G=DATA.groups, N=DATA.nodes, E=DATA.edges, COL=DATA.colors;
function el(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}

var gB=el('g',{}),gE=el('g',{}),gN=el('g',{});
svg.appendChild(gB);svg.appendChild(gE);svg.appendChild(gN);

/* 分组虚线框 */
G.forEach(function(g,i){
  var r=el('rect',{x:g.x,y:g.y,width:g.w,height:g.h,rx:8,class:'bd'});
  r.setAttribute('stroke',COL[i%COL.length]+'55');
  r.style.transitionDelay=(i*80)+'ms';gB.appendChild(r);
  var t=el('text',{x:g.x+10,y:g.y-7,class:'bd-lb'});
  t.setAttribute('fill',COL[i%COL.length]);
  t.textContent=g.label;t.style.transitionDelay=(i*80+100)+'ms';gB.appendChild(t);
});

var byId={};N.forEach(function(n){byId[n.id]=n;});
/* 边 */
var edges=[];
E.forEach(function(e){
  var A=byId[e[0]],B=byId[e[1]];if(!A||!B)return;
  var ax=A.x+A.w/2,ay=A.y+A.h/2,bx=B.x+B.w/2,by=B.y+B.h/2,up=(B.y<A.y-10),d;
  if(Math.abs(A.y-B.y)<10){d='M'+(A.x+A.w)+','+ay+' L'+(B.x-5)+','+by;}
  else if(up){d='M'+ax+','+A.y+' L'+ax+','+(A.y-26)+' L'+bx+','+(A.y-26)+' L'+bx+','+(B.y+B.h+5);}
  else{d='M'+ax+','+(A.y+A.h)+' L'+ax+','+(A.y+A.h+26)+' L'+bx+','+(A.y+A.h+26)+' L'+bx+','+(B.y-5);}
  var p=el('path',{d:d,class:'eg'+(up?' up':''),'marker-end':'url(#ar'+(up?'2':'1')+')'});
  gE.appendChild(p);
  var len=p.getTotalLength();edges.push({p:p,len:len});
  if(e[2]){
    var t=el('text',{x:(ax+bx)/2-14,y:up?A.y-32:A.y+A.h+34,class:'eglbl'+(up?' up':'')});
    t.textContent=e[2];t.style.opacity=0;t.style.transition='opacity .4s';
    gE.appendChild(t);edges[edges.length-1].t=t;
  }
});
var defs=el('defs',{});
defs.innerHTML='<marker id="ar1" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'+
 '<path d="M0,0.8 L7,4 L0,7.2" fill="none" stroke="#c2cfdd" stroke-width="1.2"/></marker>'+
 '<marker id="ar2" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'+
 '<path d="M0,0.8 L7,4 L0,7.2" fill="none" stroke="#1d8d76" stroke-width="1.2"/></marker>';
svg.insertBefore(defs,svg.firstChild);

var nodes=[];
N.forEach(function(n,i){
  var g=el('g',{class:'nd','data-id':n.id});
  g.appendChild(el('rect',{x:n.x,y:n.y,width:n.w,height:n.h,rx:7}));
  var t=el('text',{x:n.x+12,y:n.y+21});t.textContent=n.lb;
  var s=el('text',{x:n.x+12,y:n.y+37,class:'sub'});s.textContent=n.sb||'';
  g.appendChild(t);g.appendChild(s);gN.appendChild(g);nodes.push({g:g,n:n});
  g.style.opacity=0;g.style.transform='translateY(9px)';
  g.style.transition='opacity .45s cubic-bezier(.2,.8,.2,1),transform .45s cubic-bezier(.2,.8,.2,1)';
  g.style.transitionDelay=(380+i*45)+'ms';
});

function play(){
  nodes.forEach(function(o){o.g.style.opacity=0;o.g.style.transform='translateY(9px)';});
  Array.prototype.forEach.call(gB.children,function(c){c.style.opacity=0;});
  edges.forEach(function(e){e.p.style.transition='none';e.p.style.strokeDashoffset=e.len;if(e.t)e.t.style.opacity=0;});
  void svg.getBoundingClientRect();
  requestAnimationFrame(function(){
    Array.prototype.forEach.call(gB.children,function(c){c.style.opacity=1;});
    nodes.forEach(function(o){o.g.style.opacity=1;o.g.style.transform='none';});
    edges.forEach(function(e,i){setTimeout(function(){
      e.p.style.transition='stroke-dashoffset .55s cubic-bezier(.2,.8,.2,1)';
      e.p.style.strokeDashoffset=0;
      if(e.t)setTimeout(function(){e.t.style.opacity=1;},160);
    },240+i*55);});
  });
}
play();

var outM={},inM={};
E.forEach(function(e){(outM[e[0]]=outM[e[0]]||[]).push(e[1]);(inM[e[1]]=inM[e[1]]||[]).push(e[0]);});
function down(id){var seen={},st=[id];while(st.length){var c=st.pop();
 (outM[c]||[]).forEach(function(x){if(!seen[x]){seen[x]=1;st.push(x);}});}return seen;}
function clr(){nodes.forEach(function(o){o.g.classList.remove('dim');});}

nodes.forEach(function(o){
  o.g.addEventListener('mouseenter',function(){
    clr();var ds=down(o.n.id);
    nodes.forEach(function(x){if(x.n.id!==o.n.id&&!ds[x.n.id])x.g.classList.add('dim');});
  });
  o.g.addEventListener('mouseleave',clr);
  o.g.addEventListener('click',function(){
    nodes.forEach(function(x){x.g.classList.remove('sel');});o.g.classList.add('sel');
    var g=G.filter(function(z){return z.id===o.n.g;})[0]||G[0];
    side.innerHTML='<div class="lead"><b>'+o.n.lb+'</b>　'+(o.n.sb||'')+'<br>所属：'+g.label+'</div>'+
      (g.kpi?'<div class="kpi">'+g.kpi.map(function(k){
        return '<div><div class="n">'+k[0]+'</div><div class="l">'+k[1]+'</div></div>';}).join('')+'</div>':'')+
      g.fields.map(function(f){return '<div class="sec"><div class="t">'+f[0]+'</div><div class="v">'+f[1]+'</div></div>';}).join('')+
      (g.gap?'<div class="gap"><div class="t">'+g.gapTitle+'</div><p>'+g.gap+'</p></div>':'')+
      '<div style="height:14px"></div>'+
      '<div class="sec"><div class="t">上游</div><div class="v mut">'+
        ((inM[o.n.id]||[]).map(function(x){return byId[x]?byId[x].lb:'';}).filter(Boolean).join(' · ')||'无（起点）')+'</div></div>'+
      '<div class="sec"><div class="t">下游</div><div class="v mut">'+
        ((outM[o.n.id]||[]).map(function(x){return byId[x]?byId[x].lb:'';}).filter(Boolean).join(' · ')||'无（终点）')+'</div></div>';
    side.scrollTop=0;
  });
});
document.getElementById('replay').onclick=play;
document.getElementById('fit').onclick=function(){
  nodes.forEach(function(o){o.g.classList.remove('dim');o.g.classList.remove('sel');
    o.g.style.opacity=1;o.g.style.transform='none';});
  Array.prototype.forEach.call(gB.children,function(c){c.style.opacity=1;});
  edges.forEach(function(e){e.p.style.transition='none';e.p.style.strokeDashoffset=0;if(e.t)e.t.style.opacity=1;});
};
document.addEventListener('keydown',function(e){if(e.code==='Space'){e.preventDefault();play();}});
setTimeout(function(){var f=document.querySelector('.nd');if(f)f.dispatchEvent(new Event('click'));},800);
})();
</script>
</body></html>'''

C = ['#165df3', '#1d8d76', '#e88842', '#7256c6']


def node(i, x, y, lb, sb, w=170, h=52):
    return {"id": i, "x": x, "y": y, "w": w, "h": h, "lb": lb, "sb": sb}


BLOCKS = [
    dict(dir="1-技术架构", no="BLOCK 01 · 技术架构", title="四层结构：上层不做完，下层不启动", groups=[
        {"id": "g1", "label": "第一层 · 诊断", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["99→94", "场景去重"], ["2 天", "分档耗时"]],
         "fields": [["进入条件", "部门已报场景说明书与业务链路图"],
                    ["核心动作", "按单据与处理动作去重；业务价值与实施难度两维打分；四象限分档"],
                    ["产出物", "94 个场景总表、A/B/C/D 四档清单"]],
         "gapTitle": "已知缺口", "gap": "两维仍靠人判断。同一类场景不同部门自评尺度差异很大，有人报 3 天、有人报 3 小时。"},
        {"id": "g2", "label": "第二层 · 训练", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["43 份", "作业"], ["4.45 / 3.60", "理解 / 落地"]],
         "fields": [["进入条件", "诊断层已产出入选清单"],
                    ["核心动作", "五阶课程；现场造物秀当天产出；作业四维打分后分层"],
                    ["产出物", "43 份作业的分层名单、每人卡点与辅导方向"]],
         "gapTitle": "已知缺口", "gap": "Day1 至 Day4 没有逐页讲解稿，PPT 内无演讲者备注。换老师讲不出来。"},
        {"id": "g3", "label": "第三层 · 建造", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["8 件", "可运行作品"], ["4 件", "进 20 强"]],
         "fields": [["进入条件", "场景已通过三问，判定为定型"],
                    ["核心动作", "三问核单据；每场辅导以当场运行收尾；交件前跑 18 项检查"],
                    ["产出物", "8 件可运行作品、演示录屏、交付检查记录"]],
         "gapTitle": "已知缺口", "gap": "5 件作品未指定第二人接手；6 件缺演示录屏。"},
        {"id": "g4", "label": "第四层 · 资产", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["8 + 8", "工具 + 方法"], ["12 条", "判断"]],
         "fields": [["进入条件", "评审结束，作品与数据齐备"],
                    ["核心动作", "从评审抽方法；从工具抽组件；从失败抽判断，每条判断必须写失效条件"],
                    ["产出物", "8 件工具、8 套方法、12 条判断、4 套评分体系"]],
         "gapTitle": "已知缺口", "gap": "8 件工具中 2 件未经第二次使用，复用前需重新验证。"},
    ], nodes=[
        node("n11", 140, 70, "场景填报", "99 条 · 15 部门"), node("n12", 356, 70, "去重分类", "按单据与动作"),
        node("n13", 572, 70, "两维打分", "价值 × 难度"), node("n14", 788, 70, "四象限分档", "A B C D"),
        node("n21", 140, 232, "五阶课程", "Day1–Day5"), node("n22", 356, 232, "现场造物秀", "当天产出"),
        node("n23", 572, 232, "作业四维评估", "43 份打分"), node("n24", 788, 232, "分层名单", "S A B C"),
        node("n31", 140, 394, "三问核单据", "单据 · 在岗 · 签收"), node("n32", 356, 394, "当场运行收尾", "不看截图"),
        node("n33", 572, 394, "18 项检查", "安全一票标注"), node("n34", 788, 394, "可运行作品", "8 件"),
        node("n41", 140, 556, "8 件工具", "三种形态"), node("n42", 356, 556, "8 套方法", "带调用条件"),
        node("n43", 572, 556, "12 条判断", "带失效条件"), node("n44", 788, 556, "4 套评分", "对象不同"),
    ], edges=[("n11", "n12"), ("n12", "n13"), ("n13", "n14"),
              ("n21", "n22"), ("n22", "n23"), ("n23", "n24"),
              ("n31", "n32"), ("n32", "n33"), ("n33", "n34"),
              ("n41", "n42"), ("n42", "n43"), ("n43", "n44"),
              ("n13", "n22", "只教入选"), ("n23", "n32", "按层配强度"), ("n33", "n42", "评审抽方法")]),

    dict(dir="2-技术知识", no="BLOCK 02 · 技术知识", title="卡点不在算法，在四类工程约束", groups=[
        {"id": "g1", "label": "四类卡点 · 流程被逐段掐住", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["4 类", "卡点"], ["100 → 20%", "留存"]],
         "fields": [["观察", "一条流程走进企业，沿路被四处夹住，越往后流过去的越少"],
                    ["动作", "开课前 3 天做权限预检；立项时确认取数方式；工具做不到就改设计"],
                    ["边界", "四类卡点各需不同解法，混为一谈会用错力气"]],
         "gapTitle": "注意", "gap": "业务判断类卡点无法用工具替代，只能给判据，不能给答案。"},
        {"id": "g2", "label": "三类交付缺陷 · 成因不同，检查方式不同", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["15 件", "安全"], ["7 + 9 件", "完整性 + 可复现"]],
         "fields": [["观察", "安全 15 件、完整性 7 件、可复现 9 件"],
                    ["动作", "收件前跑 18 项检查；安全项一票标注，不合格不进评审"],
                    ["边界", "三类不能合并成一次「看一眼」"]],
         "gapTitle": "注意", "gap": "仅内部演示、不对外提交时，安全类可简化，另两类仍需保留。"},
        {"id": "g3", "label": "结构性偏差 · 技术强、业务弱", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["84 : 9", "96 号技术 : 业务"], ["67 : 3", "116 号技术 : 实效"]],
         "fields": [["观察", "技术是当事人自己能练的；业务验证要回业务部门配合，费时且见效慢"],
                    ["动作", "业务验证前置到第一场辅导，与「能不能跑」同等重要"],
                    ["边界", "员工兼岗参赛时成立；专职开发者偏差会缩小"]],
         "gapTitle": "注意", "gap": "只推「能运行」，业务验证必然被推迟。"},
        {"id": "g4", "label": "可复现三条件 · 缺一条即不成立", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["3 条", "条件"], ["3 件", "本次缺项"]],
         "fields": [["条件一", "路径集中在配置区，换人只改配置不改代码"],
                    ["条件二", "依赖说明齐备，列出软件、版本、安装方式"],
                    ["条件三", "检查人在干净环境按说明能装一遍"]],
         "gapTitle": "注意", "gap": "本次 74、140、96 三件均缺第二或第三条。"},
    ], nodes=[
        node("k1", 140, 70, "账号权限", "要登录 / 要开权限"), node("k2", 356, 70, "数据可得", "数据在另一张表"),
        node("k3", 572, 70, "工具能力", "系统做不到"), node("k4", 788, 70, "业务判断", "看情况 / 凭经验"),
        node("d1", 246, 232, "安全类缺陷", "15 件"), node("d2", 462, 232, "完整性缺陷", "7 件"),
        node("d3", 678, 232, "可复现缺陷", "9 件"),
        node("e1", 246, 394, "96 号", "技术 84 / 业务 9"), node("e2", 462, 394, "116 号", "技术 67 / 实效 3"),
        node("e3", 678, 394, "150 号", "技术 79 / 周期未跑"),
        node("c1", 140, 556, "路径集中", "配置区"), node("c2", 356, 556, "依赖齐备", "版本与安装"),
        node("c3", 572, 556, "能装起来", "干净环境验证"),
    ], edges=[("k1", "k2"), ("k2", "k3"), ("k3", "k4"),
              ("k4", "d1", "落到交付"), ("d1", "d2"), ("d2", "d3"),
              ("d2", "e1", "同时暴露"), ("e1", "e2"), ("e2", "e3"),
              ("e2", "c1", "因此要三条件"), ("c1", "c2"), ("c2", "c3")]),

    dict(dir="3-方法论", no="BLOCK 03 · 方法论", title="判据优先于工具：三问、三档、四套评分", groups=[
        {"id": "g1", "label": "三问定场景 · 答不全不投入", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["3 问", "必答"], ["2 个", "本次未提交"]],
         "fields": [["问一", "这件事用的真实单据长什么样，要看到实际文件"],
                    ["问二", "现在由哪个岗位在做，多久做一次"],
                    ["问三", "做完由谁签收，签收时看什么"]],
         "gapTitle": "处置", "gap": "任一问答不出，标未定型，第二周上报项目组，由项目组决定砍掉、合并或换人。"},
        {"id": "g2", "label": "三档定型", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["定型", "三问全有"], ["未定型", "两问以上缺"]],
         "fields": [["定型", "三问全有答案，进入辅导"],
                    ["半定型", "一到两问不完整，补齐后进入"],
                    ["未定型", "两个以上无答案，上报"]],
         "gapTitle": "注意", "gap": "本次 2 个未定型场景未上报，拖到截止自然消失，未走退出流程。"},
        {"id": "g3", "label": "四套评分 · 对象不同方法不同", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["4 套", "体系"], ["49 件", "作品评分"]],
         "fields": [["场景二维", "业务价值 25 · 实施难度 25，输出四象限分档"],
                    ["作业四维", "理解 / 应用 / 落地 / 效能 各 5 分，输出四层分层"],
                    ["作品六维 + 技术五项", "各 100 分，输出名次与单项奖候选"]],
         "gapTitle": "注意", "gap": "五维分档边界由事后反推得出，新项目首次使用需按实际校准。"},
        {"id": "g4", "label": "授奖双条件", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["2 条", "同时满足"], ["9 分", "96 号业务价值"]],
         "fields": [["条件一", "技术分排序第一"],
                    ["条件二", "六维其余五项不低于下限：10 / 6 / 8 / 6 / 4"],
                    ["实际", "本次获奖作品技术分排第四；技术分排第三的作品因业务价值 9 分无资格"]],
         "gapTitle": "注意", "gap": "只设单一综合奖、不设单项奖时不适用。"},
    ], nodes=[
        node("q1", 140, 70, "有真实单据", "看到实际文件"), node("q2", 356, 70, "知道在岗人", "岗位与频次"),
        node("q3", 572, 70, "知道签收人", "签收标准"),
        node("t1", 140, 232, "定型", "三问全有答案"), node("t2", 356, 232, "半定型", "一到两问缺"),
        node("t3", 572, 232, "未定型", "上报项目组"),
        node("s1", 140, 394, "场景二维", "25 + 25"), node("s2", 356, 394, "作业四维", "各 5 分"),
        node("s3", 572, 394, "作品六维", "100 分"), node("s4", 788, 394, "技术五项", "100 分"),
        node("r1", 356, 556, "技术分第一", "条件一"), node("r2", 572, 556, "五项不低于下限", "10 / 6 / 8 / 6 / 4"),
    ], edges=[("q1", "q2", "答得出"), ("q2", "q3"), ("q3", "t1", "全有答案"),
              ("q3", "t3", "答不出"), ("t1", "t2"), ("t2", "t3"),
              ("t1", "s1", "进入辅导"), ("s1", "s2"), ("s2", "s3"), ("s3", "s4"),
              ("s3", "r1", "评审后"), ("r1", "r2")]),

    dict(dir="4-实现路径", no="BLOCK 04 · 实现路径", title="五阶段、三门槛、两回环、一回流", groups=[
        {"id": "g1", "label": "五阶段", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["5 段", "推进"], ["78 天", "全程"]],
         "fields": [["阶段一 诊断", "去重分类、两维打分、四象限分档 → 94 个场景总表"],
                    ["阶段二 训练", "五阶课程、作业四维分层 → 43 份分层名单"],
                    ["阶段三至五", "建造 8 件作品 → 评审 49 件 → 回流 8 工具 8 方法 12 判断"]],
         "gapTitle": "注意", "gap": "9 月 14 日至 10 月 16 日中段记录不全，部分周会未留录音。"},
        {"id": "g2", "label": "三处门槛 · 不通过就停在该处", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["3 道", "门槛"], ["不通过", "不进入下一段"]],
         "fields": [["门槛一 · 诊断后", "有真实单据？看不到实际文件就不启动，标未定型"],
                    ["门槛二 · 建造前", "三问答全？单据、在岗人、签收人三项都要有答案"],
                    ["门槛三 · 评审前", "安全项合格？明文凭据、密钥下发、默认口令、越权访问"]],
         "gapTitle": "处置", "gap": "停在该处不是失败，是把资源从做不成的场景挪到做得成的场景。"},
        {"id": "g3", "label": "两回环 · 失败怎么回去", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["2 条", "回环"], ["4 件", "返工后进决赛"]],
         "fields": [["回环一 跑不通", "当场无法运行则返工并重演，不记为完成"],
                    ["回环二 不合格", "交付检查不过则退回整改后复检"],
                    ["案例", "116、74 号因当场跑不通各返工两轮，返工后进决赛并获奖"]],
         "gapTitle": "注意", "gap": "问题不在阶段之间流动，在当前阶段处理完。"},
        {"id": "g4", "label": "一回流 · 怎么变成下次的资产", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["1 条", "回流"], ["4 套", "评分表复用"]],
         "fields": [["动作", "评审结束抽方法，回流为下一年的评分表与判断清单"],
                    ["产出", "8 件工具、8 套方法、12 条判断、4 套评分体系"],
                    ["必要性", "没有这条回流，第五阶段不存在，下一次仍从零开始"]],
         "gapTitle": "注意", "gap": "回流方向是下一年，不是本年内反复。"},
    ], nodes=[
        node("p1", 100, 70, "一 诊断", "94 个场景"), node("p2", 288, 70, "二 训练", "43 份作业"),
        node("p3", 476, 70, "三 建造", "8 件作品"), node("p4", 664, 70, "四 评审", "49 件评分"),
        node("p5", 852, 70, "五 回流", "8/8/12"),
        node("g1", 100, 232, "门槛一", "有真实单据"), node("g2", 288, 232, "门槛二", "三问答全"),
        node("g3", 664, 232, "门槛三", "安全项合格"),
        node("l1", 288, 394, "回环一", "跑不通 → 返工重演"), node("l2", 476, 394, "回环二", "不合格 → 退回复检"),
        node("f1", 100, 556, "回流", "评分表与判断回流下一年"),
    ], edges=[("p1", "p2"), ("p2", "p3"), ("p3", "p4"), ("p4", "p5"),
              ("p1", "g1", "停"), ("g1", "g2", "通过"), ("g2", "g3", "通过"),
              ("p3", "l1", "跑不通"), ("p4", "l2", "不合格"),
              ("l1", "p2", "回到训练")]),


    dict(dir="5-运营与工具", no="BLOCK 05 · 运营与工具", title="八件工具分三种形态，课程材料配四类", groups=[
        {"id": "g1", "label": "形态一 · 评分表（判据写死，可复核）", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["94 个", "场景分档"], ["49 件", "作品评分"]],
         "fields": [["工具", "场景二维矩阵、作品六维评分、技术五项评审"],
                    ["输入", "场景清单、作品包"],
                    ["输出", "四象限分档表、逐件评分与排序、技术分与授奖候选"]],
         "gapTitle": "局限", "gap": "判据错了，工具只是把错误更快地算出来。"},
        {"id": "g2", "label": "形态二 · 计算器（输入出结果，不需判断）", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["1 个", "场景求解"], ["6 人", "分润测算"]],
         "fields": [["工具", "配平引擎、结算权重模型"],
                    ["输入", "工序与节拍；工作类型与人天"],
                    ["输出", "线平衡最优解；权重表、分润与敏感性"]],
         "gapTitle": "局限", "gap": "两件工具未经第二次使用，复用前需重新验证。"},
        {"id": "g3", "label": "形态三 · 清单与脚本（逐项打勾，批量处理）", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["18 项", "交付检查"], ["59 份", "听记扫描"]],
         "fields": [["工具", "交付检查清单、听记扫描"],
                    ["输入", "作品包；录音与听记"],
                    ["输出", "缺件与安全问题清单；按天工时与去重结果"]],
         "gapTitle": "局限", "gap": "交付检查清单为本次新拟，尚未执行。"},
        {"id": "g4", "label": "课程与运营辅助材料", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["5 天", "五阶课程"], ["6 件", "作战包"]],
         "fields": [["材料一", "五阶课程：从基础到交付"],
                    ["材料二", "作战包 6 件：现场发给学员"],
                    ["材料三", "9 部门模板库（真实单据样例）+ 橙皮书中英双版"]],
         "gapTitle": "局限", "gap": "Day1 至 Day4 无逐页讲稿，材料齐但讲不出来。"},
    ], nodes=[
        node("s1", 140, 70, "场景二维矩阵", "94 个场景"), node("s2", 356, 70, "作品六维评分", "49 件"),
        node("s3", 572, 70, "技术五项评审", "49 件"),
        node("c1", 140, 232, "配平引擎", "1 个场景"), node("c2", 356, 232, "结算权重模型", "6 人"),
        node("l1", 140, 394, "交付检查清单", "18 项 · 未执行"), node("l2", 356, 394, "听记扫描", "59 份"),
        node("k1", 140, 556, "五阶课程", "5 天"), node("k2", 356, 556, "作战包", "6 件"),
        node("k3", 572, 556, "部门模板库", "9 份"), node("k4", 788, 556, "橙皮书", "中英双版"),
    ], edges=[("s1", "s2"), ("s2", "s3"),
              ("c1", "c2"),
              ("l1", "l2"),
              ("s2", "c1", "评分后结算"), ("c2", "l1", "结算后核对"),
              ("l1", "k1", "配套发放"), ("k1", "k2"), ("k2", "k3"), ("k3", "k4")]),

    dict(dir="6-最佳实践", no="BLOCK 06 · 最佳实践", title="十二条判断：四项齐全才算方法", groups=[
        {"id": "g1", "label": "一条判断的四项 · 缺一项即降为经验", "x": 90, "y": 56, "w": 960, "h": 86,
         "kpi": [["4 项", "齐全"], ["12 条", "判断"]],
         "fields": [["判断内容", "一句话说清这条判断主张什么"],
                    ["依据", "数据或案例，能指到具体作品与具体行为"],
                    ["适用边界 + 失效条件", "什么情况下成立、什么情况下不成立"]],
         "gapTitle": "注意", "gap": "只写「要注意」的条目一律不收，因为它无法被检验，也无法交给下一个人。"},
        {"id": "g2", "label": "判断能不能用的三条件", "x": 90, "y": 218, "w": 960, "h": 86,
         "kpi": [["3 条", "条件"], ["缺一", "不是方法"]],
         "fields": [["条件一", "写清在什么情况下成立"],
                    ["条件二", "写清在什么情况下不成立"],
                    ["条件三", "写清照做时第一步做什么"]],
         "gapTitle": "注意", "gap": "三项只有一项或两项的，是经验，不是方法。"},
        {"id": "g3", "label": "十二条判断 · 按用途分三组", "x": 90, "y": 380, "w": 960, "h": 86,
         "kpi": [["12 条", "判断"], ["样本量", "1"]],
         "fields": [["推进类 J-01 至 J-03", "三问定型、首周定型、可交付四条件"],
                    ["交付类 J-04 至 J-08", "验证前置、以演代评、路径早讲、三类缺陷分查、工时全收"],
                    ["评估类 J-09 至 J-12", "价值只报能算的、技术分不定奖、二维与多维分工、代做边界"]],
         "gapTitle": "注意", "gap": "样本量为 1。全部来自一个客户、一次赛事，不是行业结论。"},
        {"id": "g4", "label": "三条没做到", "x": 90, "y": 542, "w": 960, "h": 86,
         "kpi": [["12–15 人天", "补讲稿"], ["7 件", "勾选却无文件"]],
         "fields": [["讲稿与演示环境", "Day1 至 Day4 无逐页讲解稿，下一场仍需同一人主讲"],
                    ["收件无人核对", "带教能提醒但没有拒收权，7 件勾选已附而包内无文件"],
                    ["价值底表缺失", "28 万、843 小时等数字均为客户自报，未核原始记录"]],
         "gapTitle": "注意", "gap": "这三条是本次最实的缺口，也是下一次最先要补的。"},
    ], nodes=[
        node("j1", 140, 70, "判断内容", "一句话说清"), node("j2", 356, 70, "依据", "数据或案例"),
        node("j3", 572, 70, "适用边界", "什么情况下成立"), node("j4", 788, 70, "失效条件", "什么情况下不成立"),
        node("c1", 140, 232, "成立条件", "写清"), node("c2", 356, 232, "失效条件", "写清"),
        node("c3", 572, 232, "第一步", "照做时先做什么"),
        node("g1", 140, 394, "推进类", "J-01 至 J-03"), node("g2", 356, 394, "交付类", "J-04 至 J-08"),
        node("g3", 572, 394, "评估类", "J-09 至 J-12"),
        node("x1", 140, 556, "讲稿未补", "12–15 人天"), node("x2", 356, 556, "收件无人核", "7 件无文件"),
        node("x3", 572, 556, "价值底表缺", "客户自报"),
    ], edges=[("j1", "j2"), ("j2", "j3"), ("j3", "j4"),
              ("j4", "c1", "四项齐全后"), ("c1", "c2"), ("c2", "c3"),
              ("c3", "g1", "可用"), ("g1", "g2"), ("g2", "g3"),
              ("g3", "x1", "仍缺"), ("x1", "x2"), ("x2", "x3")]),
]

for b in BLOCKS:
    data = {"groups": b["groups"], "colors": C,
            "nodes": b["nodes"],
            "edges": [[e[0], e[1], e[2] if len(e) > 2 else ""] for e in b["edges"]]}
    html = (TPL.replace("__DATA__", json.dumps(data, ensure_ascii=False))
               .replace("__NO__", b["no"]).replace("__TITLE__", b["title"]))
    p = os.path.join(D, b["dir"], "交互动效.html")
    io.open(p, "w", encoding="utf-8").write(html)
    print("  %-14s %-46s %5.1f KB  %d 节点 / %d 边" %
          (b["dir"], b["title"][:22], os.path.getsize(p) / 1024, len(b["nodes"]), len(b["edges"])))
