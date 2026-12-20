/* Module Scrapping de Merly : la page « Mes sources » (reprise de la maquette Sources v2).
   L'ami ajoute les pages d'offres qu'il veut suivre, Merly fait un essai et montre ce qu'il lit,
   puis « Chercher les offres » lit chaque site actif et ajoute les nouvelles offres. */
(() => {
const M = MerlyModules, esc = M.esc, ID = "scrapping";
const CSS = `.so-tete .act{display:flex;align-items:center;gap:12px}
.so-tete .act .k{font-size:12px;color:var(--mute);text-align:right;line-height:1.4}
.so-corps.seul{grid-template-columns:1fr}
.so-corps.seul .so-d-in{margin:0 auto}
.so-plus{width:100%;display:flex;align-items:center;gap:10px;padding:11px 12px;border-radius:10px;font-size:14px;color:var(--ink);box-shadow:inset 0 0 0 1px var(--hair);background:#fff;margin-bottom:12px}
.so-plus b{width:22px;height:22px;border-radius:50%;background:var(--ink);color:#fff;display:grid;place-items:center;font:400 16px/1 var(--mono)}
.so-plus.on{box-shadow:inset 0 0 0 1.5px var(--ink)}
.so-it.pause{opacity:.55}
.so-pt{width:7px;height:7px;border-radius:50%;flex:none;background:var(--g3)}
.so-pt.ok{background:#3f7d58}
.so-pt.at{background:#c08a2d}
.so-pt.ko{background:#a5432f}
.so-pt.nv{background:var(--bec)}
.so-n{font:12px var(--mono);color:var(--mute)}
.so-neuf{font:11px var(--mono);background:var(--bec);color:var(--ink);border-radius:6px;padding:1px 6px}
.so-etat{font:11.5px var(--mono);padding:3px 9px;border-radius:6px;white-space:nowrap}
.so-etat.ok{color:#2f6b47;background:#e6f0ea}
.so-etat.at{color:#8a5a12;background:#f6ecd9}
.so-etat.ko{color:#8c2f22;background:#f5e3df}
.so-etat.nv{color:var(--ink);background:#fbefcd}
.so-add{display:flex;gap:8px}
.so-add input{flex:1;min-width:0;border:1px solid var(--hair);border-radius:99px;padding:11px 18px;font:14.5px inherit;background:#fff;outline:none}
.so-add input:focus{border-color:var(--ink)}
.so-ex{font-size:12px;color:var(--mute);margin-top:10px}
.so-ex a{color:var(--ink);text-decoration:underline;cursor:pointer;margin-left:10px}
.so-vide{max-width:620px;margin:6vh auto 0;text-align:left}
.so-vide h3{font:400 38px/1.08 var(--serif);letter-spacing:-.02em;margin:0 0 10px}
.so-vide p{font:17px/1.5 var(--serif);color:var(--g1);margin:0 0 6px}
.so-et{display:flex;align-items:center;gap:10px;font-size:13.5px;padding:4px 0;color:var(--mute)}
.so-et.ok{color:var(--ink)}
.so-et.ko{color:#8c2f22}
.so-et i{width:8px;height:8px;border-radius:50%;background:var(--g3);flex:none}
.so-et.ok i{background:var(--ink)}
.so-et.ko i{background:#a5432f}
.so-et.run i{background:var(--bec);animation:soP 1s infinite}
@keyframes soP{50%{opacity:.3}}
.so-of{display:grid;grid-template-columns:1fr auto;gap:2px 12px;padding:9px 0;border-top:1px solid var(--line)}
.so-of b{font-weight:500;font-size:14px}
.so-of .c{grid-row:1/3;grid-column:2;align-self:center;font:11px var(--mono);color:var(--mute)}
.so-q{background:#f5f5f3;border-radius:12px;padding:16px 18px;margin-top:14px}
.so-q>b{font:400 18px var(--serif)}
.so-q .bts{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.so-pq{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin-top:10px;font-size:13.5px;line-height:1.45}
.so-pq dt{font-weight:600}
.so-pq dd{margin:0;color:var(--g1)}
.so-pil{display:inline-flex;align-items:center;gap:6px;padding:5px 12px;border-radius:99px;box-shadow:inset 0 0 0 1px var(--hair);font-size:12.5px;background:#fff;cursor:pointer;margin:8px 6px 0 0}
.so-pil.on{background:var(--ink);color:#fff;box-shadow:none}
.so-chif{display:flex;gap:34px;flex-wrap:wrap}
.so-chif div{font-size:12.5px;color:var(--mute)}
.so-chif b{display:block;font:400 28px var(--serif);color:var(--ink)}
.so-sw{width:36px;height:21px;border-radius:99px;background:var(--g3);position:relative;cursor:pointer;flex:none}
.so-sw::after{content:"";position:absolute;top:2px;left:2px;width:17px;height:17px;border-radius:50%;background:#fff;transition:left .15s}
.so-sw.on{background:var(--ink)}
.so-sw.on::after{left:17px}
.so-note{border-left:2px solid var(--ink);padding:2px 0 2px 12px;font-size:13px;color:var(--g1);margin-top:10px}
.so-roue{width:12px;height:12px;border-radius:50%;border:2px solid #f0dca0;border-top-color:var(--ink);display:inline-block;animation:soTour .8s linear infinite;flex:none;margin-right:2px;vertical-align:-2px}
.so-roue.blanc{border-color:#555;border-top-color:var(--bec)}
@keyframes soTour{to{transform:rotate(360deg)}}
.so-fini{font-style:normal;font-size:11px;color:var(--ink);width:12px;flex:none;font-weight:700}
.so-encours{color:var(--ink);font-weight:500}
.so-tete .so-encours{display:inline-flex;align-items:center;gap:8px}
.sc-url{font:12px var(--mono);color:var(--mute);word-break:break-all}
.sc-tete-k{max-width:340px}`;
if (!document.getElementById("sc-css")) { const s = document.createElement("style"); s.id = "sc-css"; s.textContent = CSS; document.head.appendChild(s); }

const S = { sites: [], sel: "add", test: null, souci: [], enCours: null, faits: [], dern: null, pret: false };
const sauver = () => M.ecrire(ID, "sites", S.sites);
const site = id => S.sites.find(x => x.id === id);
const nomDe = (url, res) => {
  if (res && /^ats:/.test(res.methode || "") && res.offres && res.offres[0] && res.offres[0].e) return res.offres[0].e;
  const h = (url.match(/\/\/(?:www\.)?([^/:?#]+)/) || [, "Site"])[1], p = h.split(".");
  const n = p.length > 2 && /^(jobs|careers|carrieres|recrutement|emploi|apply)$/.test(p[0]) ? p[1] : p[0];
  return n.charAt(0).toUpperCase() + n.slice(1).replace(/-/g, " ");
};
const METHODE = m => !m ? ["Pas encore lu", ""] : m.startsWith("ats:") ? ["Logiciel de recrutement : " + m.slice(4), "Le site passe par un logiciel connu. Merly lit directement sa liste publique d'offres, c'est le plus fiable."]
  : m.startsWith("recette:") ? ["Recette de Merly", "L'équipe dev de Merly a réglé la lecture de ce site."]
  : ["Lecture automatique", "Merly repère les liens d'offres sur la page, lit les pages suivantes, puis ouvre chaque fiche pour l'intitulé, l'employeur, le lieu et la date."];
const ETAT = s => s.on === 0 ? ["", "en pause"] : s.etat === "ko" ? ["ko", "à vérifier"] : s.etat === "vide" ? ["at", "0 offre"] : ["ok", (s.total || 0) + " offre" + ((s.total || 0) > 1 ? "s" : "")];

async function charger() { if (S.pret) return; S.sites = (await M.lire(ID, "sites")) || []; S.dern = await M.lire(ID, "dernier"); S.pret = true; if (S.sites.length) S.sel = S.sites[0].id; }
function majFiltre() { try { const n = [...new Set(S.sites.filter(s => s.on !== 0).map(s => s.nm))]; FD.src.opts = n.map(x => [x, x]); } catch (e) {} }
const pg = () => document.getElementById("page");
const ouverte = () => document.querySelector(".cols").classList.contains("en-page") && document.querySelector(".side .it.on")?.dataset.v === "src";
const rendre = () => { if (ouverte()) dessiner(pg()); };

function tete() {
  const L = S.sites.filter(s => s.on !== 0);
  return `<div class="so-tete"><div><h2>Mes sources</h2><div class="sous">Les sites où Merly va chercher tes offres. Rien n'est envoyé ailleurs.</div></div>
  <div class="act"><div class="k sc-tete-k">${S.enCours ? `<span class="so-encours"><i class="so-roue"></i>Recherche en cours… tu peux continuer à utiliser Merly</span>` : S.dern ? `Dernière recherche : ${esc(M.quand(S.dern))}` : "Pas encore de recherche"}<br>${L.length} site${L.length > 1 ? "s" : ""} actif${L.length > 1 ? "s" : ""}</div>
  <button class="bt noir gros" ${L.length && !S.enCours ? "" : "disabled"} onclick="MerlyModules.mods.scrapping.chercher()">Chercher les offres</button></div></div>`;
}
function liste() {
  const P = S.enCours, it = s => { const cours = P === s.id, fait = S.faits.includes(s.id), e = ETAT(s);
    return `<div class="so-it ${S.sel === s.id ? "on" : ""} ${s.on === 0 ? "pause" : ""}" onclick="MerlyModules.mods.scrapping._sel('${s.id}')">
    <span class="nm">${cours ? `<i class="so-roue"></i>` : fait ? `<i class="so-fini">✓</i>` : `<i class="so-pt ${e[0]}"></i>`}${esc(s.nm)}${s.neuf && !cours ? `<span class="so-neuf">+${s.neuf}</span>` : ""}</span>
    <span class="so-n">${cours ? `<span class="so-encours">en cours…</span>` : e[1]}</span><span class="k">${esc(METHODE(s.methode)[0])}</span></div>`; };
  const on = S.sites.filter(s => s.on !== 0), off = S.sites.filter(s => s.on === 0);
  return `<button class="so-plus ${S.sel === "add" ? "on" : ""}" onclick="MerlyModules.mods.scrapping._sel('add')"><b>+</b>Ajouter un site</button>
  <div class="so-gt">Mes sites · ${on.length} actif${on.length > 1 ? "s" : ""}</div>${on.map(it).join("")}
  ${off.length ? `<div class="so-gt">En pause</div>${off.map(it).join("")}` : ""}`;
}
function aide() {
  return `<div class="so-2c" style="margin-top:22px">
  <div class="so-sec"><h4>Quelle adresse coller ?</h4><dl class="so-pq"><dt>Un employeur</dt><dd>Sa page « Carrières », « Recrutement » ou « Nous rejoindre », celle où ses offres sont listées.</dd><dt>Un site d'offres</dt><dd>Fais ta recherche sur le site (métier, ville), puis copie l'adresse de la page des résultats.</dd></dl></div>
  <div class="so-sec"><h4>Ce que Merly ne fait pas</h4><dl class="so-pq"><dt>Pas de compte</dt><dd>Merly ne se connecte nulle part. Les sites qui demandent un compte ne sont pas lus.</dd><dt>Pas de robot forcé</dt><dd>Si un site refuse les robots, Merly s'arrête et te le dit.</dd></dl></div></div>`;
}
function ajout() {
  return `<div class="so-d-in"><h3 class="so-h3">Ajouter un site</h3>
  <div class="k" style="font-size:14px">Colle l'adresse de la page où les offres sont listées. Merly fait un essai et te montre ce qu'il lit.</div>
  <div class="so-add" style="margin-top:18px"><input id="sc-url" autocomplete="off" spellcheck="false" placeholder="https://…" onkeydown="if(event.key==='Enter')MerlyModules.mods.scrapping._tester()" ${S.test && !S.test.fini ? "disabled" : ""} value="${esc(S.test ? S.test.url : "")}">
  <button class="bt noir gros" onclick="MerlyModules.mods.scrapping._tester()" ${S.test && !S.test.fini ? "disabled" : ""}>Essayer</button></div>
  ${S.test ? test() : aide()}</div>`;
}
function apercu(t) {
  const O = (t.res.offres || []).slice(0, 10);
  return `<div class="so-sec"><h4>Aperçu<span>${O.length} premières sur ${t.res.total}</span></h4><div class="so-2c">${O.map(o => `<div class="so-of"><b>${esc(o.t)}</b><span class="k">${esc(o.e || "Employeur non lu")} · ${esc(o.v || "Lieu non lu")}</span><span class="c">${esc(o.c || "")}</span></div>`).join("")}</div></div>`;
}
function test() {
  const t = S.test, et = `<div class="so-sec"><h4>Essai sur ${esc(t.nm)}<span>${t.fini ? "terminé" : "en cours…"}</span></h4>${(t.fini ? t.res.etapes : [["Lecture de la page…", "run"]]).map(([x, st]) => `<div class="so-et ${st}"><i></i>${esc(x)}</div>`).join("")}</div>`;
  if (!t.fini) return et;
  const r = t.res;
  if (t.envoye) return et + `<div class="so-note"><b>Demande envoyée.</b> L'équipe dev de Merly va regarder ce site. Quand Merly saura le lire, il suffira de refaire un essai.</div>`;
  if (r.etat === "ok" && !t.souci) return et + apercu(t) + `<div class="so-q"><b>Ces offres ressemblent à celles du site ?</b><div class="k" style="margin-top:4px">Compare avec la page ouverte dans ton navigateur : titres, employeurs, lieux.</div>
    <div class="bts"><button class="bt noir" onclick="MerlyModules.mods.scrapping._ajouter()">Oui, ajouter ce site</button><button class="bt" onclick="MerlyModules.mods.scrapping._souci()">Non, il y a un souci</button></div></div>`;
  const ok = r.etat === "ok" || r.etat === "douteux";
  return et + (ok ? apercu(t) : "") + `<div class="so-q"><b>${ok ? "Qu'est-ce qui ne va pas ?" : "Merly n'arrive pas à lire ce site tout seul."}</b>
    ${ok ? ["Il manque des offres", "Les infos sont fausses", "Ce ne sont pas des offres", "Autre chose"].map(x => `<span class="so-pil ${S.souci.includes(x) ? "on" : ""}" onclick="MerlyModules.mods.scrapping._pil('${x}')">${x}</span>`).join(" ")
      : `<dl class="so-pq"><dt>Pourquoi</dt><dd>${esc(r.raison || "Merly ne voit pas d'offres sur cette page.")}</dd><dt>Que faire</dt><dd>Vérifie que c'est bien la page où les offres sont listées. Sinon, demande-le : l'équipe dev de Merly le réglera, puis tout le monde en profitera.</dd></dl>`}
    <div class="k" style="margin-top:12px">Ce qui sera envoyé : l'adresse de la page et le résultat de l'essai${ok ? ", avec ce que tu as coché" : ""}. Tu le verras avant l'envoi.</div>
    <div class="bts"><button class="bt noir" onclick="MerlyModules.mods.scrapping._demander()">Demander qu'il soit réglé</button>${r.etat === "douteux" ? `<button class="bt" onclick="MerlyModules.mods.scrapping._ajouter()">L'ajouter quand même</button>` : ""}<button class="bt" onclick="MerlyModules.mods.scrapping._sel('add',1)">Laisser tomber</button></div></div>`;
}
function detail(s) {
  const e = ETAT(s), m = METHODE(s.methode);
  return `<div class="so-d-in"><h3 class="so-h3">${esc(s.nm)}<span class="so-etat ${e[0]}">${e[1]}</span></h3>
  <div class="sc-url">${esc(s.url)}</div>
  ${s.etat === "ko" || s.etat === "vide" ? `<div class="so-q"><b>${s.etat === "ko" ? "La dernière recherche n'a pas pu lire ce site." : "Aucune offre à la dernière recherche."}</b><dl class="so-pq"><dt>Pourquoi</dt><dd>${esc(s.raison || "Le site a peut-être changé, ou il n'a plus d'offres en ce moment.")}</dd><dt>Que faire</dt><dd>Refais un essai. Si rien ne vient, demande de l'aide.</dd></dl>
    <div class="bts"><button class="bt noir" onclick="MerlyModules.mods.scrapping._reessai('${s.id}')">Refaire un essai</button><button class="bt" onclick="MerlyModules.mods.scrapping._aide('${s.id}')">Demander de l'aide</button></div></div>` : ""}
  <div class="so-2c"><div class="so-sec"><h4>Ce que ça donne<span>${s.dern ? "dernière recherche " + esc(M.quand(s.dern)) : "pas encore cherché"}</span></h4>
    <div class="so-chif"><div><b>${s.total || 0}</b>offres sur le site</div><div><b>${s.neuf || 0}</b>nouvelles à la dernière recherche</div><div><b>${s.cumul || 0}</b>ajoutées depuis le début</div></div></div>
   <div class="so-sec"><h4>Comment Merly le lit</h4><div style="font-weight:500">${esc(m[0])}</div><div class="k" style="margin-top:4px;line-height:1.5">${esc(m[1])}</div></div></div>
  <div class="so-sec"><h4>Ce site</h4><div class="so-boite">
   <div class="so-li"><div>Chercher sur ce site<div class="k">${s.on === 0 ? "En pause : Merly ne le lit plus." : "Merly le lit à chaque recherche."}</div></div><span class="so-sw ${s.on === 0 ? "" : "on"}" onclick="MerlyModules.mods.scrapping._pause('${s.id}')"></span></div>
   <div class="so-li"><div>Refaire un essai<div class="k">Merly relit la page et te montre ce qu'il trouve.</div></div><button class="bt" onclick="MerlyModules.mods.scrapping._reessai('${s.id}')">Essayer</button></div>
   <div class="so-li"><div>Retirer ce site<div class="k">Ses offres restent dans ta liste.</div></div><button class="bt rouge" onclick="MerlyModules.mods.scrapping._retirer('${s.id}')">Retirer</button></div>
  </div></div></div>`;
}
function dessiner(p) {
  p.classList.add("so-plein"); const s = site(S.sel);
  p.innerHTML = tete() + `<div class="so-corps ${S.sites.length ? "" : "seul"}">${S.sites.length ? `<div class="so-g">${liste()}</div>` : ""}<div class="so-d">${S.sel === "add" || !s ? ajout() : detail(s)}</div></div>`;
}

M.enregistrer({
  id: ID, vue: "src",
  async page(p) { await charger(); dessiner(p); if (!S.sites.length && !S.test) setTimeout(() => document.getElementById("sc-url")?.focus(), 50); },
  async demarrer() { await charger(); majFiltre(); },
  reglages(el) {
    el.innerHTML = `<div class="so-boite"><div class="so-li"><div>Mes sources<div class="k">Les sites où Merly cherche tes offres : ${S.sites.length} pour l'instant.</div></div><button class="bt" onclick="document.querySelector('.side .it[data-v=src]').click()">Ouvrir Mes sources</button></div>
    <div class="so-li"><div>Comment Merly lit les sites<div class="k">Seulement les pages publiques, sans compte et sans IA, avec une pause d'une seconde entre deux pages du même site.</div></div></div></div>`;
  },
  _sel(id, vider) { S.sel = id; if (id === "add" || vider) { S.test = null; S.souci = []; } rendre(); if (id === "add") setTimeout(() => document.getElementById("sc-url")?.focus(), 50); },
  async _tester(url) {
    url = (url || document.getElementById("sc-url")?.value || "").trim();
    if (!url) { document.getElementById("sc-url")?.focus(); return; }
    if (!/^https?:\/\//i.test(url)) url = "https://" + url;
    S.sel = "add"; S.souci = []; S.test = { url, nm: nomDe(url), fini: 0 }; rendre();
    const r = await M.appeler(ID, "tester", url), t = S.test; if (!t || t.url !== url) return;
    t.res = r.erreur ? { etat: "erreur", etapes: [["Le module a eu un souci : " + r.erreur, "ko"]], offres: [], total: 0, raison: r.erreur } : r.ok;
    t.nm = nomDe(url, t.res); t.fini = 1; rendre();
  },
  async _ajouter() {
    const t = S.test; if (!t || !t.res) return;
    if (S.sites.some(s => s.url === t.url)) { M.toast("Ce site est déjà dans tes sources"); return; }
    const s = { id: "s" + Date.now().toString(36), nm: t.nm, url: t.url, on: 1, methode: t.res.methode, total: t.res.total, etat: t.res.etat === "ok" ? "ok" : "vide", neuf: 0, cumul: 0, ajoute: Date.now() };
    S.sites.unshift(s); await sauver(); majFiltre(); S.sel = s.id; const res = t.res; S.test = null; rendre();
    M.toast(t.nm + " ajouté. « Chercher les offres » ira le lire");
    M.retour({ type: "test_site", module: ID, site: t.url, resultat: res.etat === "douteux" ? "ajouté malgré un doute" : "ok", offres: String(res.total), detail: res.methode || "" });
  },
  _souci() { S.test.souci = 1; rendre(); },
  _pil(x) { const i = S.souci.indexOf(x); i < 0 ? S.souci.push(x) : S.souci.splice(i, 1); rendre(); },
  async _demander() {
    const t = S.test; if (!t) return;
    const r = await M.retour({ type: "approfondissement", module: ID, site: t.url, resultat: t.res.etat, offres: String(t.res.total || 0),
      detail: [S.souci.join(", "), t.res.methode, t.res.raison].filter(Boolean).join(" · ") }, { force: true });
    if (r.envoye) { t.envoye = 1; rendre(); }
  },
  _reessai(id) { const s = site(id); if (s) this._tester(s.url); },
  async _aide(id) { const s = site(id); if (!s) return;
    await M.retour({ type: "approfondissement", module: ID, site: s.url, resultat: s.etat, offres: String(s.total || 0), detail: [s.methode, s.raison].filter(Boolean).join(" · ") }, { force: true }); },
  async _pause(id) { const s = site(id); s.on = s.on === 0 ? 1 : 0; await sauver(); majFiltre(); rendre(); },
  async _retirer(id) { const s = site(id); S.sites = S.sites.filter(x => x.id !== id); await sauver(); majFiltre(); S.sel = S.sites[0] ? S.sites[0].id : "add"; rendre(); M.toast(s.nm + " retiré, ses offres restent dans ta liste"); },
  async chercher() {
    await charger(); if (S.enCours) return;
    const L = S.sites.filter(s => s.on !== 0);
    if (!L.length) { M.toast("Ajoute d'abord un site dans Mes sources"); document.querySelector('.side .it[data-v=src]')?.click(); return; }
    S.faits = []; let toutes = [], soucis = 0; M.balayer(true);
    try {
      for (let i = 0; i < L.length; i++) {
        const s = L[i]; S.enCours = s.id; M.progres(i / L.length + .02, `Recherche sur ${s.nm}… (${i + 1} sur ${L.length})`); rendre();
        const connus = TOUT.map(o => o.lien).filter(Boolean);
        const r = await M.appeler(ID, "collecter", s.url, connus);
        if (r.erreur || !r.ok) { s.etat = "ko"; s.raison = r.erreur || ""; soucis++; }
        else { const res = r.ok, nouv = await M.ajouterOffres(res.offres, s.nm);
          toutes.push(...nouv); s.neuf = nouv.length; s.cumul = (s.cumul || 0) + nouv.length; s.total = res.total || s.total; s.methode = res.methode || s.methode;
          s.etat = res.etat === "ok" || res.etat === "douteux" ? "ok" : res.etat === "vide" ? "vide" : "ko"; s.raison = res.raison || ""; if (s.etat === "ko") soucis++; }
        s.dern = Date.now(); S.faits.push(s.id); await sauver();
      }
      S.enCours = null; S.dern = Date.now(); await M.ecrire(ID, "dernier", S.dern);
      const ex = await M.enregistrerOffres(toutes); M.progres(null, "Dernière recherche " + M.quand(S.dern));
      M.toast(toutes.length ? `${toutes.length} nouvelle${toutes.length > 1 ? "s" : ""} offre${toutes.length > 1 ? "s" : ""}${ex ? ", les exemples sont partis" : ""}${soucis ? ` · ${soucis} site${soucis > 1 ? "s" : ""} à vérifier` : ""}` : soucis ? `Rien de nouveau · ${soucis} site${soucis > 1 ? "s" : ""} à vérifier dans Mes sources` : "Rien de nouveau");
    } catch (e) { M.progres(null, "La recherche a échoué"); M.toast("La recherche a échoué : " + e); }
    finally { S.enCours = null; rendre(); }
  }
});
})();
