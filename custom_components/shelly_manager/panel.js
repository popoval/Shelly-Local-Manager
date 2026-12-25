// AI-generated interface. No external dependencies.
class ShellyManager extends HTMLElement {
  set hass(value) {
    this._hass = value;
    if (!this.started && this.isConnected) this.start();
  }
  connectedCallback() { if (this._hass && !this.started) this.start(); else if(this.started)this.beginPolling(); }
  disconnectedCallback(){clearInterval(this.timer);}
  beginPolling(){clearInterval(this.timer);this.timer=setInterval(()=>{if(!this.busy)this.load(false,false,true);},30000);}
  start() {
    this.started = true;
    this.lang = this._hass.language?.startsWith("nb") || this._hass.language?.startsWith("no");
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = `<style>
    :host{display:block;color:var(--primary-text-color);background:var(--primary-background-color);min-height:100%;font:14px system-ui;--accent:var(--primary-color,#03a9f4);--good:#27a96d;--bad:#e05c66;--warn:#d69b35}
header{display:flex;align-items:center;gap:12px;padding:16px 22px;border-bottom:1px solid var(--divider-color);background:var(--app-header-background-color,var(--card-background-color))}
h1{font-size:21px;margin:0}main{padding:24px;max-width:1440px;margin:auto}.eyebrow{color:var(--secondary-text-color);font-size:12px;letter-spacing:.04em}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:18px 0}.metric{border:1px solid var(--divider-color);border-radius:14px;background:var(--card-background-color);padding:16px;border-top:3px solid var(--accent)}.metric.good{border-top-color:var(--good)}.metric.bad{border-top-color:var(--bad)}.metric.warn{border-top-color:var(--warn)}.metric .number{font-size:28px;font-weight:700;line-height:1.2}.metric small{display:block;margin-top:5px}
button,input,select{font:inherit;padding:11px 13px;border:1px solid var(--divider-color);border-radius:9px;background:var(--card-background-color);color:inherit}button{cursor:pointer;font-weight:600}button:disabled{opacity:.5}.refresh{background:var(--accent);color:var(--text-primary-color,#fff);border-color:transparent}.tools{display:flex;flex-wrap:wrap;gap:9px;margin:18px 0}input{flex:1;min-width:160px}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,275px),1fr));gap:14px}
article{background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:15px;padding:16px;overflow-wrap:anywhere;box-shadow:0 2px 6px #00000010;display:flex;flex-direction:column;gap:11px}.heading{display:flex;align-items:center;gap:10px}.device-icon{display:grid;place-items:center;width:38px;height:38px;border-radius:11px;background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent);flex-shrink:0}.device-icon ha-icon{--mdc-icon-size:22px}h2{font-size:16px;margin:0 0 3px}.sub{font-size:12px;color:var(--secondary-text-color)}.pills{display:flex;gap:5px;flex-wrap:wrap}.pill{font-size:11px;font-weight:600;padding:5px 8px;border-radius:20px;background:var(--secondary-background-color)}.pill.good{color:var(--good);background:color-mix(in srgb,var(--good) 13%,transparent)}.pill.bad{color:var(--bad);background:color-mix(in srgb,var(--bad) 13%,transparent)}.pill.warn{color:var(--warn);background:color-mix(in srgb,var(--warn) 13%,transparent)}.meta{display:grid;grid-template-columns:auto minmax(0,1fr);gap:5px 10px;font-size:12px}.meta span:nth-child(odd){color:var(--secondary-text-color)}.meta span:nth-child(even){text-align:right;font-variant-numeric:tabular-nums}footer{margin-top:auto;padding-top:10px;border-top:1px solid var(--divider-color);display:flex;flex-direction:column;gap:9px}a{color:var(--accent);font-weight:600;text-decoration:none;display:block;border:1px solid var(--divider-color);border-radius:8px;text-align:center;padding:9px}a:hover{background:var(--secondary-background-color)}small{color:var(--secondary-text-color);font-size:11px}.status{min-height:0;color:var(--secondary-text-color)}.empty{padding:30px;text-align:center;color:var(--secondary-text-color)}@media(max-width:650px){main{padding:14px}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.tools button{flex:1}header{padding:12px}}.tabs{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}.tabs button[aria-selected="true"]{background:var(--accent);color:var(--text-primary-color,#fff)}.admin-check{display:flex;align-items:center;gap:8px;cursor:pointer;font-size:12px;color:var(--secondary-text-color)}.admin-check input{appearance:auto!important;display:inline-block!important;width:20px;height:20px;min-width:20px;flex:none;padding:0;margin:0;accent-color:var(--accent);cursor:pointer}.admin-check input:disabled{cursor:default;opacity:.5}.admin-selected{outline:2px solid var(--accent);outline-offset:-2px}.admin-reason{color:var(--warn);font-size:11px;display:block;margin-top:3px}.batch-notice{padding:14px;border:1px solid var(--divider-color);border-left:4px solid var(--accent);border-radius:9px;background:color-mix(in srgb,var(--accent) 9%,var(--card-background-color));display:flex;flex-direction:column;gap:7px}.batch-notice.good{border-left-color:var(--good)}.batch-notice.warn{border-left-color:var(--warn)}.batch-notice.bad{border-left-color:var(--bad)}.batch-result{display:flex;flex-wrap:wrap;align-items:center;gap:8px}[hidden]{display:none!important}
.cards.list{grid-template-columns:minmax(0,1fr);container-type:inline-size;gap:8px}
.cards.list article:not(.admin-toolbar){padding:10px 12px;gap:6px}
.admin-toolbar select{min-width:0;max-width:100%}
dialog{box-sizing:border-box;overflow-wrap:anywhere}
.metric{overflow-wrap:anywhere}
@container (min-width:560px){
  .cards.list article:not(.admin-toolbar){display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);align-items:start;column-gap:12px}
  .cards.list .meta,.cards.list footer,.cards.list article>small,.cards.list article>.pill{grid-column:2}
}
</style><header><ha-menu-button></ha-menu-button><img src="/shelly_manager_logo.webp" alt="" width="42" height="42" style="border-radius:8px;flex-shrink:0"><h1>Shelly Local Manager</h1></header><main><div class="eyebrow">AI-generated software · ChatGPT · 0.1.0</div><nav class="tabs" aria-label="Device type"><button data-tab="ip"></button><button data-tab="blu"></button><button data-tab="gateway"></button><button data-tab="admin"></button></nav><div class="stats"></div><div class="tools"><input><select></select><button class="view" aria-pressed="false"></button><button class="refresh"></button><button class="scan"></button></div><p class="status" role="status"></p><div class="cards"></div></main>`;
    const q=s=>this.shadowRoot.querySelector(s); this.q=q;
    q("ha-menu-button").hass=this._hass;
    q("input").placeholder=this.t("Search name, IP, model","Søk navn, IP, modell");
    for (const [value,label] of [["all",this.t("All","Alle")],["missing",this.t("Not in HA","Ikke i HA")],["offline",this.t("UniFi offline","UniFi frakoblet")]]) q("select").add(new Option(label,value));
    this.list=false;
    q(".view").textContent=this.t("List view","Listevisning");
    q(".view").onclick=()=>{this.list=!this.list;q(".view").textContent=this.list?this.t("Card view","Kortvisning"):this.t("List view","Listevisning");q(".view").setAttribute("aria-pressed",String(this.list));this.render();};
    q(".refresh").textContent=this.t("Refresh","Oppdater");
    q(".scan").textContent=this.t("Scan configured networks","Søk i valgte nettverk");
    q("input").oninput=q("select").onchange=()=>this.render();
    q(".refresh").onclick=()=>this.load(false,true); q(".scan").onclick=()=>this.load(true);
    this.rows=[]; this.blu={devices:[],gateways:[]};this.tab="ip";this.admin={devices:[],results:[],busy:false};this.selection=new Set();this.action="cloud_off";
    const labels={ip:this.t("IP devices","IP-enheter"),blu:this.t("BLU devices","BLU-enheter"),gateway:this.t("Bluetooth receivers","Bluetooth-mottakere"),admin:this.t("Administration","Administrasjon")};
    for(const button of this.shadowRoot.querySelectorAll(".tabs button")){
      button.textContent=labels[button.dataset.tab];
      button.onclick=()=>{this.tab=button.dataset.tab;this.render();this.load(false,this.tab==="admin");};
    }
    this.load(false); this.beginPolling();
  }
  t(en,no){return this.lang?no:en;}
  async load(scan,refresh=false,quiet=false){
    if(this.busy)return;this.busy=true;
    const q=this.q; q(".refresh").disabled=q(".scan").disabled=true;
    if(!quiet)q(".status").textContent=this.t("Refreshing…","Oppdaterer…");
    try{if(this.tab==="ip")this.rows=await this._hass.callWS({type:"shelly_manager/inventory",scan,refresh});else if(this.tab==="admin")this.admin=await this._hass.callWS({type:"shelly_manager/admin",refresh});else this.blu=await this._hass.callWS({type:"shelly_manager/blu"});this.render();q(".status").textContent="";}
    catch(e){q(".status").textContent=String(e.message||e);}
    finally{this.busy=false;q(".refresh").disabled=q(".scan").disabled=false;}
  }
  renderAdmin(){
    const q=this.q,make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;};
    const stats=q(".stats"),cards=q(".cards"),data=this.admin.devices||[],search=q("input").value.toLowerCase();
    stats.replaceChildren();cards.replaceChildren();cards.classList.toggle("list",this.list);
    const policy=(label,ok,unknown)=>{const metric=make("div","metric");metric.append(make("div","number",ok+"/"+data.length),make("small","",label+" · "+unknown+" "+this.t("unknown","ukjent")));stats.append(metric);};
    policy(this.t("Cloud disabled","Cloud deaktivert"),data.filter(r=>r.source==="device"&&r.cloud===false).length,data.filter(r=>r.source!=="device"||r.cloud==null).length);
    policy(this.t("Proxy configured","Proxy konfigurert"),data.filter(r=>r.proxy&&r.proxy!=="disabled").length,data.filter(r=>r.proxy==null).length);
    policy(this.t("AP disabled","AP deaktivert"),data.filter(r=>r.source==="device"&&r.ap===false).length,data.filter(r=>r.source!=="device"||r.ap==null).length);
    policy(this.t("Firmware current","Firmware oppdatert"),data.filter(r=>r.updates?.length&&r.updates.every(u=>u.known&&!u.available&&u.installed&&u.latest&&u.installed===u.latest)).length,data.filter(r=>!r.updates?.length||r.updates.some(u=>!u.known||!u.installed||!u.latest)).length);
    const toolbar=make("article","admin-toolbar");toolbar.style.gridColumn="1/-1";
    toolbar.append(make("h2","",this.t("Bulk actions","Masseendringer")));
    const actions={cloud_off:this.t("Disable Cloud","Deaktiver Cloud"),cloud_on:this.t("Enable Cloud","Aktiver Cloud"),proxy_passive:this.t("Enable passive Bluetooth proxy","Aktiver passiv Bluetooth-proxy"),firmware:this.t("Install offered firmware via HA","Installer tilbudt firmware via HA")};
    const select=make("select");for(const [key,label] of Object.entries(actions))select.add(new Option(label,key));select.value=this.action;select.onchange=()=>{this.action=select.value;this.selection.clear();this.renderAdmin();};toolbar.append(select);
    const eligible=r=>r.reachable&&(this.action==="cloud_off"?r.source==="device"&&r.cloud===true:this.action==="cloud_on"?r.source==="device"&&r.cloud===false:this.action==="proxy_passive"?r.proxy==="disabled":(r.updates||[]).filter(u=>u.available&&u.supported&&!u.busy&&u.latest).length===1);
    const visible=data.filter(r=>JSON.stringify(r).toLowerCase().includes(search));
    const picked=visible.filter(r=>eligible(r)&&this.selection.has(r.mac));
    const clear=make("button","",this.t("Clear selection","Fjern alle valg"));clear.disabled=!!this.admin.busy||!this.selection.size;clear.onclick=()=>{this.selection.clear();this.renderAdmin();};
    const controls=make("div","pills"),all=make("button","",this.t("Select eligible (max 30)","Velg aktuelle (maks 30)")),apply=make("button","refresh",this.t("Review and apply","Kontroller og utfør")+" ("+picked.length+")");
    all.disabled=!!this.admin.busy;all.onclick=()=>{this.selection=new Set(visible.filter(eligible).slice(0,30).map(r=>r.mac));this.renderAdmin();};
    apply.disabled=!!this.admin.busy||!picked.length||picked.length>30;apply.onclick=()=>this.confirmBulk(picked,actions[this.action]);
    controls.append(all,clear,apply);toolbar.append(make("small","",this.t("Select individual devices below, or select all eligible visible devices. Only checked, visible devices are included.","Velg én eller flere enheter nedenfor, eller velg alle aktuelle synlige enheter. Kun avkryssede, synlige enheter blir med.")),controls,make("small","",this.t("Configuration refresh is limited to once per minute. Firmware uses HA update entities and requires device internet access. No automatic updates.","Konfigurasjon leses maks én gang per minutt. Firmware bruker HA-oppdateringer og krever internettilgang for enheten. Ingen automatiske oppdateringer.")));
    const results=this.admin.results||[];
    if(this.admin.busy||results.length){
      const running=!!this.admin.busy,allVerified=results.length>0&&results.every(r=>r.status==="verified");
      const notice=make("div","batch-notice "+(running?"":allVerified?"good":results.some(r=>r.status==="failed")?"bad":"warn"));
      notice.setAttribute("role","status");
      notice.append(make("h2","",running?this.t("Request received – processing","Bestilling mottatt – behandling pågår"):allVerified?this.t("Reported changes verified","Rapporterte endringer bekreftet"):this.t("Processing finished – review results","Behandling ferdig – se resultat")));
      if(running)notice.append(make("div","",this.t("Home Assistant has accepted the request. You can leave this page and return in 1–2 minutes to check the status. The overview updates automatically every 30 seconds. Firmware and larger batches may take longer.","Home Assistant har mottatt bestillingen. Du kan forlate siden og sjekke status her igjen om 1–2 minutter. Oversikten oppdateres automatisk hvert 30. sekund. Firmware og større jobber kan ta lengre tid.")));
      else notice.append(make("small","",this.t("Results below are from the last operation. Requested does not mean verified.","Resultatene nedenfor gjelder siste handling. En forespurt endring er ikke nødvendigvis bekreftet.")));
      const statuses={verified:[this.t("Verified","Bekreftet"),"good"],requested:[this.t("Requested – check status","Forespurt – sjekk status"),"warn"],skipped:[this.t("Skipped","Hoppet over"),""],failed:[this.t("Failed","Mislyktes"),"bad"],unconfirmed:[this.t("Unconfirmed","Ikke bekreftet"),"warn"]};
      for(const r of results){const line=make("div","batch-result"),[label,cls]=statuses[r.status]||[r.status,"warn"];line.append(make("strong","",String(r.name||r.mac||this.t("Operation","Handling"))),make("span","pill "+cls,label));if(r.detail)line.append(make("small","",r.detail));notice.append(line);}
      if(!running&&results.some(r=>r.status==="requested"||r.status==="unconfirmed"))notice.append(make("small","",this.t("Check again in 1–2 minutes using Refresh. Bluetooth receiver status may need separate verification.","Sjekk igjen om 1–2 minutter med Oppdater. Bluetooth-mottakeren kan kreve egen kontroll.")));
      toolbar.append(notice);
    }
    cards.append(toolbar);
    for(const r of visible){
      const article=make("article"),heading=make("div","heading"),check=make("input"),label=make("label","admin-check");check.type="checkbox";check.disabled=!!this.admin.busy||!eligible(r)||(!this.selection.has(r.mac)&&picked.length>=30);check.checked=eligible(r)&&this.selection.has(r.mac);check.onchange=()=>{if(check.checked)this.selection.add(r.mac);else this.selection.delete(r.mac);this.renderAdmin();};
      article.classList.toggle("admin-selected",check.checked);
      label.append(check,make("span","",eligible(r)?this.t("Select device","Velg enhet"):this.t("Not eligible for this action","Ikke aktuell for valgt handling")));
      heading.append(make("h2","",r.name||r.mac));article.append(heading,label);
      const reason=code=>({rate_limited:this.t("Too many requests; waiting before retry","For mange forespørsler; venter før nytt forsøk"),cooldown:this.t("Device cooling down; refresh later","Midlertidig pause; oppdater senere"),automatic_ble:this.t("Automatic scanning (firmware 2.x+)","Automatisk skanning (firmware 2.x+)"),update_unavailable:this.t("Firmware information unavailable","Firmwareinformasjon utilgjengelig"),timeout:this.t("Device did not respond in time","Enheten svarte ikke innen tidsfristen"),connection:this.t("Connection failed","Kunne ikke koble til"),authentication:this.t("Local API requires authentication or denied access","Lokalt API krever innlogging eller avviser tilgang"),endpoint:this.t("API endpoint unavailable","API-endepunkt utilgjengelig"),unverified:this.t("IP address not verified","IP-adresse ikke verifisert"),identity:this.t("Device identity could not be confirmed","Enhetens identitet kunne ikke bekreftes"),invalid_response:this.t("Unexpected API response","Uventet API-svar"),missing_field:this.t("Expected setting missing in API response","Forventet innstilling mangler i API-svaret"),gen1:this.t("Not supported by generation 1","Ikke støttet av generasjon 1"),proxy_unconfirmed:this.t("HA proxy support not confirmed","HA-proxystøtte ikke bekreftet"),no_ha_entry:this.t("No Shelly integration entry","Ingen Shelly-integrasjonsoppføring"),no_update_entity:this.t("No enabled HA firmware update entity found","Fant ingen aktiv firmware-entitet i HA"),no_reservation_data:this.t("No reservation data from UniFi","Ingen reservasjonsdata fra UniFi")}[code]||code||this.t("No diagnostic information; refresh","Ingen diagnostikk; trykk Oppdater"));
      const meta=make("div","meta"),field=(label,value,key)=>{const v=make("span","",String(value??this.t("Unknown","Ukjent")));if(value==null&&key)v.append(make("small","admin-reason",reason(r.reasons?.[key])));meta.append(make("span","",label),v);};
      const flag=v=>v===true?this.t("Enabled","Aktivert"):v===false?this.t("Disabled","Deaktivert"):null;
      field("IP",r.ip);field("Cloud",flag(r.cloud),"cloud");field("Bluetooth",r.reasons?.ble==="automatic_ble"?this.t("Automatic","Automatisk"):r.reasons?.ble==="gen1"?this.t("Not supported","Ikke støttet"):flag(r.ble),"ble");field("WiFi AP",flag(r.ap),"ap");field("HA Proxy",r.proxy,"proxy");field(this.t("DHCP reservation","DHCP-reservasjon"),flag(r.reserved),"reserved");if(!r.updates?.length)field("Firmware",null,"updates");article.append(meta);
      if(r.source==="ha_cache")article.append(make("small","admin-reason",this.t("HA cache (not freshly verified)","HA-cache (ikke nylig verifisert)")+" · "+reason(r.cache_reason)));
      if(r.checked_at)article.append(make("small","",this.t("Last checked: ","Sist kontrollert: ")+new Date(r.checked_at).toLocaleTimeString(this.lang?"nb-NO":undefined)));
      for(const u of r.updates||[])article.append(make("span","pill "+(!u.known||!u.installed||!u.latest||u.available?"warn":"good"),(u.installed||"—")+" → "+(u.latest||"—")+(u.busy?" · "+this.t("Updating","Oppdaterer"):"")));
      cards.append(article);
    }
  }
  async confirmBulk(picked,label){
    const action=this.action,versions={};if(action==="firmware")for(const r of picked){const u=(r.updates||[]).find(u=>u.available&&u.supported&&!u.busy&&u.latest);if(u)versions[r.mac]=u.latest;}
    const q=this.q,dialog=document.createElement("dialog"),heading=document.createElement("h2"),description=document.createElement("p"),list=document.createElement("ul");
    dialog.style.cssText="color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:12px;max-width:90%;max-height:80%;";
    heading.textContent=label;description.textContent=this.t("Confirm changes to these devices. Firmware may restart the device. Cloud changes may affect app access.","Bekreft endring av følgende enheter. Firmware kan starte enheten på nytt. Cloud-endringer kan påvirke app-tilgang.");
    for(const r of picked){const li=document.createElement("li");li.textContent=(r.name||r.mac)+(versions[r.mac]?" · "+versions[r.mac]:"");list.append(li);}
    const cancel=document.createElement("button"),apply=document.createElement("button");cancel.textContent=this.t("Cancel","Avbryt");apply.textContent=this.t("Confirm","Bekreft");apply.className="refresh";
    cancel.onclick=()=>dialog.close();apply.onclick=async()=>{apply.disabled=true;cancel.disabled=true;apply.textContent=this.t("Sending…","Sender…");try{const response=await this._hass.callWS({type:"shelly_manager/bulk",action,macs:picked.map(r=>r.mac),versions,confirm:true});if(!response?.accepted)throw new Error(this.t("Request not accepted","Bestillingen ble ikke mottatt"));this.admin={...this.admin,busy:true,results:[]};this.selection.clear();dialog.close();if(this.tab==="admin")this.renderAdmin();await this.load(false);}catch(e){description.textContent=String(e.message||e);apply.disabled=false;cancel.disabled=false;apply.textContent=this.t("Confirm","Bekreft");}};
    dialog.addEventListener("close",()=>dialog.remove(),{once:true});dialog.append(heading,description,list,cancel,apply);this.shadowRoot.append(dialog);dialog.showModal();
  }

  renderBlu(){
    const q=this.q,make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;};
    const cards=q(".cards"),stats=q(".stats"),isBlu=this.tab==="blu",search=q("input").value.toLowerCase();
    cards.replaceChildren();stats.replaceChildren();cards.classList.toggle("list",this.list);
    const all=isBlu?this.blu.devices:this.blu.gateways;
    const metric=make("div","metric");metric.append(make("div","number",all.length),make("small","",isBlu?this.t("BLU devices","BLU-enheter"):this.t("Bluetooth receivers","Bluetooth-mottakere")));stats.append(metric);
    const rows=all.filter(r=>JSON.stringify(r).toLowerCase().includes(search));
    for(const r of rows){
      const article=make("article"),heading=make("div","heading"),icon=make("div","device-icon"),chip=make("ha-icon");chip.setAttribute("icon",isBlu?"mdi:bluetooth":"mdi:access-point");icon.append(chip);heading.append(icon,make("h2","",r.name));article.append(heading);
      const meta=make("div","meta"),field=(label,value)=>{if(value!==undefined&&value!==null)meta.append(make("span","",label),make("span","",String(value)));};
      if(isBlu){
        field(this.t("Model","Modell"),r.model);field("MAC",r.address);field(this.t("Area","Rom"),r.area);field("HA",r.in_ha?this.t("Integrated","Integrert"):this.t("Not integrated","Ikke integrert"));
        field(this.t("Battery","Batteri"),r.battery!=null?r.battery+" %":null);field(this.t("Reported receiver","Rapportert mottaker"),r.receiver||this.t("Unknown","Ukjent"));
        field("RSSI",r.rssi!=null?r.rssi+" dBm":null);field(this.t("Last observation age","Sist mottatt"),r.age_seconds!=null?r.age_seconds+" s":this.t("Unknown","Ukjent"));
        article.append(meta);
        for(const receiver of r.receivers||[]){const pill=make("span","pill "+(receiver.rssi>=-67?"good":receiver.rssi>=-75?"warn":"bad"),receiver.name+" · "+(receiver.rssi??"—")+" dBm");article.append(pill);}
      }else{
        field("Source",r.source);field(this.t("Connectable","Tilkoblingsstøtte"),r.connectable==null?this.t("Unknown","Ukjent"):r.connectable?this.t("Yes","Ja"):this.t("No","Nei"));field(this.t("Observed BLU devices","Observerte BLU-enheter"),r.devices?.length||0);article.append(meta);
        for(const d of r.devices||[])article.append(make("span","pill",d.name+" · "+(d.rssi??"—")+" dBm"));
      }
      cards.append(article);
    }
    if(!rows.length)cards.append(make("div","empty",this.blu.unavailable?this.t("Bluetooth integration unavailable","Bluetooth-integrasjonen er utilgjengelig"):this.t("No matching devices","Ingen enheter passer søket")));
  }

  render(){
    for(const button of this.shadowRoot.querySelectorAll(".tabs button"))button.setAttribute("aria-selected",String(button.dataset.tab===this.tab));
    this.q(".scan").hidden=this.tab!=="ip";this.q("select").hidden=this.tab!=="ip";
    if(this.tab==="admin"){this.renderAdmin();return;}
    if(this.tab!=="ip"){this.renderBlu();return;}
    const q=this.q, search=q("input").value.toLowerCase(), filter=q("select").value;
    const make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;};
    const stats=q(".stats");stats.replaceChildren();
    for(const [label,count,cls] of [
      [this.t("Devices","Enheter"),this.rows.length,""],
      [this.t("API verified","API bekreftet"),this.rows.filter(r=>r.api_online===true).length,"good"],
      [this.t("UniFi offline","UniFi frakoblet"),this.rows.filter(r=>r.unifi===false).length,"bad"],
      [this.t("Not in HA","Uten HA"),this.rows.filter(r=>!r.in_ha).length,"warn"]]){
      const metric=make("div","metric "+cls);metric.append(make("div","number",count),make("small","",label));stats.append(metric);
    }
    const cards=q(".cards");cards.replaceChildren();cards.classList.toggle("list",this.list);
    const rows=this.rows.filter(r=>JSON.stringify(r).toLowerCase().includes(search)&&(filter==="all"||filter==="missing"&&!r.in_ha||filter==="offline"&&r.unifi===false));
    for(const r of rows){
      const article=make("article"), heading=make("div","heading"), icon=make("div","device-icon"), chip=make("ha-icon");
      chip.setAttribute("icon","mdi:chip");icon.append(chip);
      const names=make("div");names.append(make("h2","",r.name||r.mac),make("div","sub",r.model||"Shelly"));heading.append(icon,names);article.append(heading);
      const pills=make("div","pills");
      const status=(label,v,unknown)=>pills.append(make("span","pill "+(v===true?"good":v===false?"bad":"warn"),label+": "+(v===true?this.t("Online","Tilkoblet"):v===false?this.t("Offline","Frakoblet"):unknown||this.t("Unknown","Ukjent"))));
      status("HA",r.in_ha?r.ha_online:null,r.in_ha?undefined:this.t("Not integrated","Ikke integrert"));
      status("UniFi",r.unifi);status("API",r.api_online,this.t("Not verified","Ikke bekreftet"));article.append(pills);
      const meta=make("div","meta");const field=(label,v)=>{if(v!==null&&v!==undefined&&v!=="")meta.append(make("span","",label),make("span","",String(v)));};
      field("IP",r.ip||"—");field("MAC",r.mac);field(this.t("Area","Rom"),r.area);field("SSID",r.ssid);field("VLAN",r.vlan);field("AP",r.ap_name||r.ap);field("RSSI",r.rssi!=null?r.rssi+" dBm":null);field(this.t("IP mode","IP-modus"),r.ip_mode==="static"?this.t("Static","Statisk"):r.ip_mode==="dhcp"?"DHCP":this.t("Unknown","Ukjent"));field(this.t("DHCP reservation","DHCP-reservasjon"),r.reserved===true?this.t("Reserved","Reservert"):r.reserved===false?this.t("Not reserved","Ikke reservert"):this.t("Unknown","Ukjent"));if(r.fixed_ip){field(this.t("Reserved IP","Reservert IP"),r.fixed_ip);if(r.ip&&r.ip!==r.fixed_ip)field(this.t("IP warning","IP-varsel"),this.t("Reservation differs","Avvik fra reservasjon"));}field("Firmware",r.firmware);article.append(meta);if(typeof r.rssi==="number"){const meter=make("div","pills");const strength=r.rssi>=-55?4:r.rssi>=-67?3:r.rssi>=-75?2:1;const bar=make("span","pill "+(strength>=3?"good":strength===2?"warn":"bad"),"▂▅▇█".slice(0,strength)+"  "+r.rssi+" dBm");meter.append(bar);article.append(meter);}
      const footer=make("footer");
      if(r.last_seen)footer.append(make("small","",this.t("Last verified: ","Sist bekreftet: ")+new Date(r.last_seen).toLocaleString(this.lang?"nb-NO":undefined)));
      if(r.verified_ip&&/^(?:\d{1,3}\.){3}\d{1,3}$/.test(r.verified_ip)){const a=make("a","",this.t("Open local admin ↗","Åpne lokal admin ↗"));a.href="http://"+r.verified_ip;a.target="_blank";a.rel="noopener noreferrer";footer.append(a);}
      article.append(footer);cards.append(article);
    }
    if(!rows.length)cards.append(make("div","empty",this.t("No matching devices","Ingen enheter passer søket")));
  }
}
customElements.define("shelly-manager-panel",ShellyManager);
