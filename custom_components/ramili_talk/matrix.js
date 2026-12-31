// SPDX-License-Identifier: MIT
// Admin-only overview. All recipient identifiers and camera credentials stay on the server.
const kinds = {
  ring:["Вызов","Call","phone-ring-outline","teal"],
  cry:["Плач","Crying","baby-face-outline","rose"],
  motion:["Движение","Motion","motion-sensor","blue"],
  sound:["Звук","Sound","waveform",""],
  battery:["Низкий заряд","Low battery","battery-low","orange"],
  critical:["Критический заряд","Critical battery","battery-alert-variant-outline","red"],
  connectivity:["Связь","Connection","access-point-network","blue"],
  climate:["Микроклимат","Climate","thermometer","teal"]
};
const esc = v => String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const buildQuery = new URL(import.meta.url).search;
const {ic}=await import("./matrix-icons.js"+buildQuery);
const box=(i,color="")=>`<span class="iconbox ${color}">${ic(i)}</span>`;
const ebox=k=>box(kinds[k][2],kinds[k][3]);
const arrow=ic("chevron-right",17,"arr");
const img=id=>`<img alt="" src="/ramili_talk/${id}.svg${esc(buildQuery)}">`;
const btn=(act,html,cls="",aria="",extra="")=>`<button type="button" class="${cls}" data-do="${esc(act)}" ${aria?'aria-label="'+esc(aria)+'"':""} ${extra}>${html}</button>`;
const hint=s=>s?`<span class="hint">${esc(s)}</span>`:"";
const note=s=>`<div class="note">${esc(s)}</div>`;
const row=(act,name,i="",sub="",value="",status="")=>btn(act,`${i}<span class="grow">${esc(name)}${hint(sub)}</span>${status||'<span class="value">'+esc(value)+'</span>'}${arrow}`,"row");
const action=(act,title,i,cls="secondary")=>btn(act,(i?ic(i,19):"")+esc(title),cls);
const colours=["off","bell","voice"], icons=["bell-off-outline","bell-outline","account-voice"];
const badge=(n,limited=false)=>`<span class="micon ${colours[n]}${limited?" limited":""}">${ic(icons[n])}</span>`;
const cameraPages=["monitor_timers","monitor_climate","monitor_status"];
const detector={motion:"motion",cry:"crying",sound:"sound"};
const opt=(act,title,selected,sub="",icon="")=>btn(act,
  icon+'<span class="grow">'+esc(title)+hint(sub)+'</span><span class="radio">'+(selected?ic("check",16):"")+'</span>',
  "option","",`aria-pressed="${selected}"`);
const wait=ms=>new Promise(ok=>setTimeout(ok,ms));
const remaining=p=>Math.max(0,Math.ceil(p.pause_until-Date.now()/1000));
const timer=p=>Math.floor(remaining(p)/60)+":"+String(remaining(p)%60).padStart(2,"0");
const count=(p,i)=>`<span data-time="${i}">${timer(p)}</span>`;
const detailKeys=["talk","journal","routing","quiet","phones","phone","camera_list","appearance",
  "readiness","events","android","ios","voice"];

export class Dashboard {
  constructor(editor) {
    this.editor=editor;
    this.t=editor.t.bind(editor);
    this.name=k=>kinds[k][editor.ru?0:1];
    this.modeNames=editor.ru?["Выключено","Только уведомление","С голосом"]:["Off","Notification only","With speech"];
    this.reasons={
      disabled:this.t("Отключено","Disabled"),
      unavailable:this.t("Телефон недоступен","Phone unavailable"),
      home:this.t("HA не видит владельца дома","Owner not detected at home"),
      mode:this.t("Телефон не выбран","Phone not selected"),
      off:this.t("Доставка отключена для всех","Delivery off for everyone"),
      pause:this.t("Активна пауза","Paused"),
      night:this.t("Ночной режим","Quiet hours"),
      interval:this.t("Интервал повтора","Repeat interval"),
      no_checks:this.t("Контроль не настроен","Monitoring not configured"),
      camera:this.t("Камера исключена","Camera excluded"),
      sensor:this.t("Обнаружение выключено","Detection off"),
      unknown:this.t("Датчик недоступен","Detector unavailable")
    };
    this.host=document.createElement("div");
    this.host.hidden=true;
    this.root=this.host.attachShadow({mode:"open"});
    this.root.innerHTML='<link rel="stylesheet" href="/ramili_talk/matrix.css'+esc(buildQuery)+'"><main></main><dialog aria-labelledby="heading"></dialog><div class="feedback" role="status"></div>';
    const link=this.root.querySelector("link");
    this.css=new Promise((ok,fail)=>{link.onload=ok;link.onerror=fail;});
    this.main=this.root.querySelector("main");
    this.main.addEventListener("toggle",e=>{
      if(e.target.matches("details.bulk"))this.bulkOpen=e.target.open;
    },true);
    this.dialog=this.root.querySelector("dialog");
    this.dialog.oncancel=e=>{e.preventDefault();if(!this.saving)this.dismiss()};
    this.dialog.onclick=e=>{
      if(e.target!==this.dialog||this.saving)return;
      const r=this.dialog.getBoundingClientRect();
      if(e.clientY<r.top||e.clientX<r.left||e.clientX>r.right||e.clientY>r.bottom)this.dismiss();
    };
    this.root.addEventListener("click",e=>{
      // A nested click must not trigger the surrounding editor.
      e.stopPropagation();
      const b=e.target.closest("button[data-do]");
      if(b&&!b.disabled&&!this.saving)void this.act(...b.dataset.do.split(" "));
    });
    this.root.addEventListener("change",e=>{
      const field=e.target.dataset.pick;
      if(["index","camera","kind"].includes(field)){
        this.view[field]=field==="index"?Number(e.target.value):e.target.value;
        this.showSheet();
      }
    });
    this.resize=new ResizeObserver(()=>this.arrange());
    this.first=0;
    this.generation=0;
    this.editor.ui.append(this.host);
  }
  update(ha) {
    this.host.toggleAttribute("dark",ha.themes?.darkMode??matchMedia("(prefers-color-scheme:dark)").matches);
    if(this.host.hidden||!this.data)return;
    const state=ha.states[this.data.entity];
    if(state!==this.selectorState){
      this.selectorState=state;
      if(state?.state!==this.data.mode)this.nextRead=0;
    }
    const sensors=this.sensorStates();
    if(sensors!==this.sensors&&!this.saving){
      this.render();
      if(["preview","cell","phone"].includes(this.view?.type))this.showSheet();
    }
  }
  sensorStates(){
    return this.data.cameras.flatMap(cam=>[...Object.values(detector),"nightlight","battery","privacy"].map(key=>
      this.ha.states[this.panel[cam.model]?.[key]]?.state)).join("|");
  }
  get ha(){return this.editor.ha}
  async show(){
    const generation=++this.generation;
    this.update(this.ha);
    let result;
    for(let i=0;i<4;i++){
      try{
        result=await Promise.all([this.ha.callWS({type:"ramili_talk/matrix"}),this.ha.callWS({type:"ramili_talk/panel"}),this.css]);
        break;
      }catch(err){if(i===3)throw err;await wait(380)}
      if(generation!==this.generation)return;
    }
    if(generation!==this.generation||this.editor.closed)return;
    [this.data,this.panel]=result;
    this.host.inert=false;
    this.selectorState=this.ha.states[this.data.entity];
    this.host.hidden=false;
    this.editor.ui.classList.add("overview");
    this.editor.ui.setAttribute("aria-label",this.t("Настройки Ramili","Ramili settings"));
    this.render();
    this.host.scrollTop=this.savedTop??0;
    clearInterval(this.pulse);
    this.pulse=setInterval(()=>this.tick(),1000);
    if(this.editor.notice)this.toast(this.editor.notice);
    this.editor.notice=null;
  }
  hide(){
    this.generation++;
    if(!this.host.hidden)this.savedTop=this.host.scrollTop;
    this.dismiss();
    this.host.hidden=true;
    this.editor.ui.classList.remove("overview");
    clearInterval(this.pulse);
    this.resize.disconnect();
    this.root.querySelector(".feedback").textContent="";
  }
  tick(){
    if(this.host.hidden||this.editor.closed||this.host.inert)return;
    this.root.querySelectorAll("[data-time]").forEach(el=>{
      const p=this.data.phones[el.dataset.time]; if(p)el.textContent=timer(p);
    });
    if(!this.reading&&!this.saving&&!document.hidden&&Date.now()>this.nextRead)void this.refresh();
  }
  async refresh(){
    const generation=this.generation;
    this.reading=true;
    try{
      const data=await this.ha.callWS({type:"ramili_talk/matrix"});
      const changed=data.revision!==this.data.revision;
      const panel=changed?await this.ha.callWS({type:"ramili_talk/panel"}):this.panel;
      if(generation!==this.generation||this.saving||this.host.inert)return;
      if(JSON.stringify(data)!==JSON.stringify(this.data)){
        if(changed&&this.view){
          this.dismiss();
          this.toast(this.t("Настройки изменились. Обзор обновлён.","Settings changed. Overview refreshed."));
        }
        this.data=data;
        this.panel=panel;
        this.render();
        if(this.view)this.showSheet();
      }
    }catch{
      if(generation===this.generation)this.toast(this.t("Нет связи. Данные могут устареть.","Offline. Data may be outdated."));
    }finally{
      if(generation===this.generation)this.nextRead=Date.now()+6000;
      this.reading=false;
    }
  }
  toast(text){
    const el=this.dialog.open?this.dialog.querySelector(".feedback"):this.root.lastElementChild;
    el.textContent=text;
    clearTimeout(this.timeout);
    this.timeout=setTimeout(()=>el.textContent="",3500);
  }
  time(p){
    return new Intl.DateTimeFormat(this.editor.ru?"ru-RU":"en-GB",{hour:"2-digit",minute:"2-digit",timeZone:this.ha.config?.time_zone}).format(p.pause_until*1000);
  }
  banner(){
    const {phones,night}=this.data,t=this.t;
    let html=phones.map((p,i)=>remaining(p)?`<div class="banner">${ic("pause-circle-outline",25)}
      <div class="grow"><b>${esc(p.label)} · ${t("Пауза","Paused")} ${count(p,i)}</b>
      ${hint(t("Движение и звук до ","Motion and sound until ")+this.time(p))}</div>
      ${btn("resume "+i,t("Возобновить","Resume"))}</div>`:"").join("");
    if(night.active)html+='<div class="banner night">'+ic("weather-night")+'<span class="grow">'+t("Ночной режим до ","Quiet hours until ")+esc(night.end)+'</span>'+btn("detail quiet",t("Изменить","Edit"))+'</div>';
    return html;
  }
  reason(k,p,cam){
    const block=p.blocked[k];
    if(block==="mode"&&this.data.mode===this.data.options[0])return "off";
    if(["disabled","home","mode","unavailable"].includes(block))return block;
    if(cam){
      if(cam.blocked?.[k])return "camera";
      const specific=p.camera_blocks?.[cam.model]?.[k]||block;
      if(specific)return specific;
      if(detector[k]){
        const state=this.ha.states[this.panel[cam.model]?.[detector[k]]]?.state;
        if(state!=="on")return state==="off"?"sensor":"unknown";
      }
      return null;
    }
    if(block||!detector[k])return block;
    const reasons=this.data.cameras.map(c=>this.reason(k,p,c));
    return reasons.every(Boolean)?reasons.find(r=>r!=="camera")||"camera":null;
  }
  cell(k,p,index){
    const why=this.reason(k,p),n=this.data.enabled[k]?p.modes[k]:0;
    return btn("cell "+k+" "+index,badge(n,n&&why&&why!=="off"),"state",
      [this.name(k),p.label,this.modeNames[n],n?this.reasons[why]:""].filter(Boolean).join(" · "));
  }
  cameraPanel(){
    const {cameras}=this.data,t=this.t;
    let index=cameras.findIndex(c=>c.model===this.selectedCamera);
    if(index<0)index=0;
    const cam=cameras[index];
    if(!cam)return action("detail camera_list",t("Подключить камеру","Connect a camera"),"plus");
    this.selectedCamera=cam.model;
    const tabs=cameras.map((c,i)=>{
      const battery=this.ha.states[this.panel[c.model]?.battery]?.state;
      const active=i===index;
      return btn("camera "+i,img(c.model.startsWith("RV100")?"rv":"vrc")+
        '<span class="camName">'+esc(c.label)+'</span>'+hint(c.model+(/^\d+$/.test(battery)?" · "+battery+" %":""))+
        (active?'<span class="chosen">'+ic("check",14)+'</span>':""),"cam","",'aria-pressed="'+active+'"');
    }).join("");
    const links=[
      [t("Таймеры","Timers"),"timer-outline","orange"],
      [t("Микроклимат","Climate"),"thermometer","teal"],
      [t("Связь и питание","Connection and power"),"access-point-network","blue"]
    ].map(([label,icon,color],i)=>row("shortcut "+index+" "+cameraPages[i],label,box(icon,color))).join("");
    return '<div class="panelhead"><h2>'+t("Камеры","Cameras")+'</h2>'+
      action("detail appearance",t("Названия и вкладка","Names and view"),"pencil-outline","action")+'</div>'+
      '<div class="camList" role="group" aria-label="'+t("Выбор камеры","Choose camera")+'">'+tabs+'</div>'+
      '<div class="cameraOptions" role="group" aria-label="'+esc(cam.label)+'">'+links+'</div>'+
      row("detail camera_list",t("Подключённые камеры","Camera assignments"),box("link-variant","slate"));
  }
  bulkSettings(){
    const t=this.t;
    return '<details class="bulk"'+(this.bulkOpen?' open':'')+'><summary>'+
      ic("tune-variant",19)+'<span class="grow">'+t("Несколько событий сразу","Edit multiple events")+'</span>'+
      ic("chevron-down",17,"arr")+'</summary><div class="bulkChoices">'+
      action("detail events",t("События","Events"),"bell-ring-outline","bulkItem")+
      action("detail android",t("Каналы Android","Android channels"),"android","bulkItem")+
      action("detail ios",t("Звуки и приоритеты iPhone","iPhone sounds and priorities"),"apple","bulkItem")+
      action("detail voice",t("Голос на Android","Android speech"),"account-voice","bulkItem")+
      '</div></details>';
  }
  render(){
    const {phones,night,mode,enabled}=this.data,t=this.t;
    this.sensors=this.sensorStates();
    this.nextRead=Date.now()+6000;
    this.keys=Object.keys(kinds).filter(k=>Object.hasOwn(enabled,k));
    const grid=`<div class="flow">
      <div class="gridrow gridhead"><div class="pinned"><span class="eventlabel">${t("Событие","Event")}</span>
        <div class="pager" hidden>${btn("prev",ic("chevron-left"),"",t("Назад","Previous"))}<span></span>${btn("next",ic("chevron-right"),"",t("Далее","Next"))}</div></div>
        ${phones.map((p,i)=>btn("phone "+i,ic("cellphone",14)+"<span>"+esc(p.label)+"</span>","",p.label)).join("")}</div>
      ${this.keys.map(k=>'<div class="gridrow">'+btn("event "+k,ebox(k)+"<span>"+this.name(k)+"</span>"+arrow,"id")+
        phones.map((p,i)=>this.cell(k,p,i)).join("")+'</div>').join("")}
      </div><div class="legend">${[2,1,0].map(n=>'<span class="key">'+ic(icons[n],17,colours[n])+[t("Выкл.","Off"),t("Без голоса","No speech"),t("С голосом","Speech")][n]+'</span>').join("")}</div>`;
    this.main.innerHTML=`<header class="hero">
      <div class="brand"><span class="logo">${ic("baby-face-outline",24)}</span>Ramili</div>
      <h1>${t("Настройки","Settings")}</h1>${img("dream")}
      ${btn("close",ic("close"),"exit",t("Закрыть","Close"))}</header>
      ${this.banner()}
      <div class="layout">
       <section class="card matrix">
        <div class="panelhead"><h2>${t("Уведомления","Alerts")}</h2>
         ${phones.length?action("preview",t("Кому придёт?","Who gets it?"),"eye-outline","action"):""}</div>
        ${phones.length?btn("recipients",t("Получатели","Recipients")+'<span class="pill" aria-live="polite">'+ic("account-group-outline",17)+esc(this.editor.modeLabel(mode))+ic("chevron-right",16)+'</span>',"recipient line")+
          (mode===this.data.options[0]?'<p class="deliveryOff">'+t("Доставка выключена. В таблице — сохранённые настройки.","Delivery is off. The table shows saved settings.")+'</p>':"")+grid:
          hint(t("Добавьте телефон, чтобы выбрать события и настроить доставку.","Add a phone to choose events and delivery settings."))+
          action("detail phones",t("Добавить телефон","Add a phone"),"cellphone-plus")}
        ${phones.length?this.bulkSettings():""}
       </section>
       <aside class="side"><section class="card compact"><h2>${t("Режимы","Modes")}</h2>
        ${phones.length?row("pause",t("Пауза уведомлений","Pause alerts"),box("pause-circle-outline","orange"),t("Движение и звук","Motion and sound")):""}
        ${row("detail quiet",t("Ночной режим","Quiet hours"),box("weather-night"),t("Пауза для движения и звука по расписанию","Pause motion and sound on a schedule"),night.enabled?night.start+" – "+night.end:t("Выкл.","Off"))}
       </section>
       <section class="card cameraPanel">${this.cameraPanel()}</section></aside>
       <section class="card compact more"><h2>${t("Дополнительно","More")}</h2>
        ${row("detail talk",t("Рация и громкость","Talkback and volume"),box("microphone-outline","teal"))}
        ${phones.length?row("detail phones",t("Телефоны и пользователи","Phones and owners"),box("cellphone","blue")):""}
        ${row("detail journal",t("Журнал событий","Event log"),box("history","slate"))}
        ${row("detail readiness",t("Проверка и тесты","Checks and tests"),box("clipboard-check-outline","teal"))}
       </section></div>`;
    this.resize.disconnect();
    const flow=this.main.querySelector(".flow");
    if(flow){
      if(flow.querySelector(".limited"))this.main.querySelector(".legend").insertAdjacentHTML("beforeend",
        '<span class="limitKey">'+t("Сейчас не придёт","Currently skipped")+'</span>');
      this.resize.observe(flow);this.arrange();
    }
  }
  arrange(){
    const flow=this.main.querySelector(".flow");
    if(!flow||!flow.clientWidth)return;
    const w=flow.clientWidth,n=this.data.phones.length;
    this.fit=Math.min(n,Math.max(2,Math.floor((w-169)/78)));
    const cw=this.fit<=2?Math.min(w*.21,112):(w-Math.max(166,w*.36))/this.fit;
    flow.style.setProperty("--cw",cw+"px");
    flow.style.setProperty("--fixed",w-this.fit*cw+"px");
    flow.style.setProperty("--total",n);
    const pager=flow.querySelector(".pager");
    pager.hidden=this.fit===n;
    flow.querySelector(".eventlabel").hidden=!pager.hidden;
    this.first=Math.max(0,Math.min(this.first,n-this.fit));
    flow.onscroll=()=>{
      this.first=Math.min(n-this.fit,Math.max(0,Math.round(flow.scrollLeft/cw)));
      pager.querySelector("span").textContent=(this.first+1)+"–"+(this.first+this.fit)+this.t(" из "," of ")+n;
      pager.firstElementChild.disabled=!this.first;
      pager.lastElementChild.disabled=this.first===n-this.fit;
    };
    flow.scrollLeft=this.first*cw;
    flow.onscroll();
  }
  dismiss(){
    this.view=this.previous=null;
    this.dialog.close();
    this.dialog.replaceChildren();
  }
  showSheet(){
    const {type,index,kind}=this.view,{phones,cameras,enabled}=this.data;
    const p=phones[index],t=this.t;
    let title="",sub="",body="";
    const handset=(key,label,items,selected)=>'<label>'+esc(label)+'<span class="select"><select data-pick="'+key+'">'+
      items.map(([id,name])=>`<option value="${esc(id)}" ${selected===id?"selected":""}>${esc(name)}</option>`).join("")+
      '</select>'+ic("chevron-down",16)+'</span></label>';
    const phoneSelect=()=>handset("index",t("Телефон","Phone"),phones.map((p,i)=>[i,p.label]),index);
    if(type==="recipients"){
      title=t("Получатели","Recipients");
      sub=t("Общий режим для всех камер","Shared by all cameras");
      const {options,mode}=this.data;
      const selected=this.view.choice??options.indexOf(mode);
      const labels=[t("Остановить все уведомления","Stop all notifications"),
        t("Если владелец телефона дома","When the phone owner is home"),
        t("С учётом настроек каждого события","Subject to individual event settings")];
      const symbols=["bell-off-outline","home-outline","account-group-outline"];
      body=options.map((value,i)=>opt("pick "+i,this.editor.modeLabel(value),selected===i,
        labels[i],box(symbols[i]||"cellphone",["slate","teal","blue"][i]))).join("");
      if(selected>=0)body+=btn("apply",ic("check",18)+t("Сохранить","Save"),"primary","",mode===options[selected]?"disabled":"");
      else body+=note(t("Режим пока недоступен","Delivery mode currently unavailable"));
    }else if(type==="cell"){
      title=this.name(kind);
      sub=p.label;
      const why=this.reason(kind,p);
      if(why)body+=note(this.reasons[why]||t("Отправка недоступна","Delivery unavailable"));
      if(why==="pause")body+=action("resume "+index,t("Завершить паузу","End pause"),"play");
      if(why==="night")body+=action("detail quiet",t("Ночной режим","Quiet hours"),"weather-night");
      if(["mode","home","off"].includes(why))body+=action("recipients",t("Получатели","Recipients"),"account-group-outline");
      if(enabled[kind]&&why!=="unavailable"){
        const descriptions=[t("Не уведомлять об этом событии","Do not send this event"),
          t("Звук зависит от настроек телефона","Sound follows phone settings"),
          t("Отдельная озвучка может быть слышна при вибрации","Speech may play even in vibrate mode")];
        body+=(p.android?[2,1,0]:[1,0]).map(n=>opt("set "+kind+" "+index+" "+n,this.modeNames[n],
          n===p.modes[kind],descriptions[n],badge(n))).join("");
        body+=hint(t("Выбор сохраняется сразу для этого телефона.","Changes save immediately for this phone."));
      }else if(!enabled[kind])body+=note(t("Сначала включите событие в его настройках.","Enable this event in its settings first."));
      body+=row("event "+kind,t("Настройки события","Event settings"),ebox(kind));
      body+=action("preview "+kind+" "+index,t("Кому придёт?","Who gets it?"),"eye-outline");
    }else if(type==="phone"){
      title=p.label;
      sub=p.eligible?t("Входит в список получателей","Included in delivery mode"):t("Вне списка получателей","Excluded by delivery mode");
      body+=row("pause "+index,t("Пауза уведомлений","Pause alerts"),box("pause-circle-outline","orange"),remaining(p)?t("До ","Until ")+this.time(p):t("Движение и звук","Motion and sound"));
      body+=this.keys.map(k=>{
        const n=enabled[k]?p.modes[k]:0,why=this.reason(k,p);
        return row("cell "+k+" "+index,this.name(k),ebox(k),this.reasons[why]||this.modeNames[n],"",badge(n,n&&why));
      }).join("");
      body+=action("detail phone "+index,t("Язык и исключения","Language and exceptions"),"tune");
    }else if(type==="pause"){
      title=t("Пауза уведомлений","Pause alerts");
      sub=t("Для всех камер","All cameras");
      body=note(t("Приостановятся только движение и звук на выбранном телефоне. Вызовы и плач останутся по вашим настройкам.",
        "Only motion and sound on this phone will pause. Calls and crying keep their current settings."));
      body+='<div class="singlePick">'+phoneSelect()+'</div>';
      if(remaining(p))body+='<div class="note alert">'+t("До ","Until ")+this.time(p)+" · "+count(p,index)+action("resume "+index,t("Возобновить","Resume"),"play")+'</div>';
      body+='<div class="chips">'+[15,30,60].map(n=>btn("duration "+n,n+t(" мин"," min"),"","",`aria-pressed="${this.view.minutes===n}"`)).join("")+'</div>';
      body+=action("start "+index+" "+this.view.minutes,t("Пауза на ","Pause for ")+this.view.minutes+t(" мин"," min"),"pause","primary");
      if(remaining(p))body+=hint(t("Более длинная пауза сохраняется.","A longer existing pause is preserved."));
    }else if(type==="preview"){
      title=t("Кому придёт сейчас?","Who would be notified?");
      sub=t("Без отправки, озвучки и запроса снимка","No alert, speech or snapshot request");
      const sources=cameras.filter(c=>!["critical","battery"].includes(kind)||c.model.startsWith("VRC400"));
      const cam=sources.find(c=>c.model===this.view.camera)||sources[0];
      const why=phone=>cam?this.reason(kind,phone,cam):"camera";
      body='<div class="bigselect">'+handset("kind",t("Событие","Event"),this.keys.map(k=>[k,this.name(k)]),kind)+
        handset("camera",t("Камера","Camera"),sources.map(c=>[c.model,c.label]),cam?.model)+'</div>';
      body+='<div class="deliveryList">'+phones.map((phone,i)=>{
        const reason=why(phone);
        return btn("choose "+i,badge(reason?0:phone.modes[kind])+'<span class="grow">'+esc(phone.label)+hint(this.reasons[reason]||this.modeNames[phone.modes[kind]])+'</span><span class="value">'+
          (reason?t("Не придёт","Skipped"):t("Придёт","Included"))+'</span><span class="radio">'+(index===i?ic("check",14):"")+'</span>',"row delivery","",`aria-pressed="${i===index}"`);
      }).join("")+'</div>';
      if(!why(p))body+='<h3>'+t("Пример · ","Example · ")+esc(p.label)+'</h3>';
      const mapping=this.panel[cam?.model]||{};
      const privacy=this.ha.states[mapping.privacy];
      const platform=this.editor.mediaPlatform(p);
      const media=platform&&privacy?.state==="off"&&!privacy.attributes?.restored;
      const video=this.ha.states[mapping.camera];
      const snapshot=media&&video&&!["off","unavailable","unknown"].includes(video.state)&&!video.attributes?.restored;
      const light=this.ha.states[mapping.nightlight];
      const labels={camera:this.editor.cameraButton(platform),light:t("Ночник","Night light"),pause:t("Пауза 15 мин","Pause 15 min")};
      const selected=cam?.buttons?.[kind]??(cam?.actions?.includes(kind)?Object.keys(labels):[]);
      const actions=Object.keys(labels).filter(k=>media&&selected.includes(k)&&
        (k!=="light"||(light?.state==="off"&&!light.attributes?.restored)));
      const pushTitle=kind==="connectivity"?[t("Видеоняни","Baby monitors"),cam?.label].filter(Boolean).join(" · "):cam?.label;
      const pushMessage=kind==="connectivity"?t("Камера недоступна.","Camera unavailable."):this.name(kind);
      if(why(p)==="no_checks"&&cam&&["climate","connectivity"].includes(kind)){
        const climate=kind==="climate";
        body+=action("checkSetup "+cameras.indexOf(cam),climate?t("Настроить микроклимат","Set up climate alerts"):
          t("Настроить связь и питание","Set up connection and power alerts"),"tune");
      }else if(why(p)==="sensor"){
        body+=note(t("Включите обнаружение на карточке камеры под видео.","Turn on detection below the video on the camera card."));
      }else if(why(p))body+=["mode","home","off"].includes(why(p))?
        action("recipients",t("Изменить получателей","Change recipients"),"account-group-outline"):
        action("cell "+kind+" "+index,t("Проверить настройки","Review settings"),"tune");
      else body+='<div class="push"><div class="line">Home Assistant · Ramili</div><div class="flex">'+ebox(kind)+'<div><b>'+esc(pushTitle)+'</b><br>'+esc(pushMessage)+'</div></div>'+
        (snapshot&&cam?.snapshots?.includes(kind)?'<div class="snapshot">'+img("dream")+'</div>':"")+
        (actions.length?'<div class="buttons sample">'+actions.map(k=>'<span>'+esc(labels[k])+'</span>').join("")+'</div>':"")+'</div>';
      if(!why(p)&&platform==="android"&&actions.includes("camera"))body+=hint(t(
        "Если окно PiP не откроется, нажмите PiP в плеере.",
        "If picture-in-picture does not start, tap PiP in the player."));
      body+=hint(t("Это прогноз. Снимок и кнопки зависят от состояния камеры и прав получателя.",
                   "This is an estimate. Photos and buttons depend on camera state and recipient permissions."));
      body+=action("detail routing",t("Подробная проверка","Detailed routing"),"text-box-search-outline");
    }
    this.dialog.innerHTML=`<div class="sheethead"><div class="flex">${this.previous?btn("back",ic("arrow-left"),"back",t("Назад","Back")):""}
      <div class="grow"><h2 id="heading">${esc(title)}</h2>${hint(sub)}</div>${btn("dismiss",ic("close"),"circle",t("Закрыть","Close"))}</div></div>
      <div class="body">${body}</div><div class="feedback" role="status"></div>`;
    if(!this.dialog.open)this.dialog.showModal();
  }
  async act(act,a,b,c){
    if(this.editor.closed||this.host.hidden||this.ha.user?.is_admin!==true)return;
    if(act==="close")return this.editor.close();
    if(act==="dismiss")return this.dismiss();
    if(act==="prev"||act==="next"){
      const flow=this.main.querySelector(".flow");
      const first=Math.max(0,Math.min(this.data.phones.length-this.fit,this.first+(act==="prev"?-1:1)*this.fit));
      flow.scrollLeft=first*parseFloat(flow.style.getPropertyValue("--cw"));
      flow.onscroll();
      return;
    }
    if(act==="event"||act==="detail"){
      if(act==="event"?!Object.hasOwn(kinds,a):!detailKeys.includes(a))return;
      return this.editor.detail(act==="event"?"event_"+a:a,a==="phone"?Number(b):undefined);
    }
    if(act==="checkSetup"&&this.view?.type==="preview"){
      const cam=this.data.cameras[+a];
      if(!cam)return;
      this.selectedCamera=cam.model;
      return this.editor.detail(this.view.kind==="climate"?"monitor_climate":"monitor_status",cam.model);
    }
    if(act==="camera"){
      const cam=this.data.cameras[+a];
      if(!cam||cam.model===this.selectedCamera)return;
      this.selectedCamera=cam.model;
      const panel=this.main.querySelector(".cameraPanel");
      panel.innerHTML=this.cameraPanel();
      panel.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      return;
    }
    if(act==="shortcut"){
      if(!cameraPages.includes(b)||this.data.cameras[+a]?.model!==this.selectedCamera)return;
      return this.editor.detail(b,this.selectedCamera);
    }
    if(act==="start"||act==="resume")return this.save("pause",+a,act==="resume"?0:+b);
    if(act==="set")return this.save(a,+b,+c);
    if(act==="apply"&&this.view?.type==="recipients")return this.save("recipients",0,this.view.choice);
    if(act==="pick"&&this.view?.type==="recipients"){
      this.view.choice=+a;
      const body=this.dialog.querySelector(".body"),top=body.scrollTop;
      this.showSheet();
      this.dialog.querySelector(".body").scrollTop=top;
      this.dialog.querySelector('[data-do="pick '+Number(a)+'"]').focus({preventScroll:true});
      return;
    }
    if(act==="duration")this.view.minutes=+a;
    else if(act==="choose")this.view.index=+a;
    else if(act==="back"){
      this.view=this.previous;this.previous=null;
    }else{
      this.previous=this.view;
      const specific=act==="cell"||act==="preview";
      this.view={type:act,index:Number(specific?b:a)||0,kind:specific&&a?a:"motion",camera:this.selectedCamera,minutes:15};
    }
    this.showSheet();
    if(act==="choose")this.dialog.querySelector(".body").scrollTop=this.dialog.scrollHeight;
  }
  lock(busy){
    this.saving=busy;
    this.dialog.inert=this.main.inert=busy;
    this.editor.ui.setAttribute("aria-busy",String(busy));
  }
  async save(kind,index,value){
    const {revision,phones}=this.data;
    const generation=++this.generation,t=this.t;
    this.lock(true);
    const mode=kind==="recipients";
    try{
      const result=mode?await this.editor.setRecipients(this.data,value):
        await this.ha.callWS({type:"ramili_talk/matrix_set",revision,index,kind,value});
      if(generation!==this.generation)return;
      this.dismiss();
      this.data=result;
      // Options start with Off, Home and All, followed by the phone columns.
      if(mode&&value>=3)this.first=Math.floor((value-3)/this.fit)*this.fit;
      this.render();
      if(mode){
        const symbol=this.main.querySelector(".recipient .pill .ic");
        if(symbol){
          symbol.outerHTML=ic("check-circle-outline",17,"confirmed");
          const mark=this.main.querySelector(".confirmed");
          setTimeout(()=>{if(mark?.isConnected)mark.outerHTML=ic("account-group-outline",17)},2400);
        }
      }
      else if(kind==="pause"&&value)this.host.scrollTop=0;
      else this.toast(phones[index].label+" · "+(kind==="pause"?t("Пауза снята","Pause ended"):t("Сохранено","Saved")));
    }catch(err){
      if(generation!==this.generation)return;
      this.dismiss();
      this.toast(err?.code==="busy"?t("Камера занята. Повторите позже.","Camera busy. Try again later."):
        t("Сохранение не подтверждено. Проверяем настройки.","Save not confirmed. Checking settings."));
      this.nextRead=0;
    }finally{this.lock(false)}
  }
}
