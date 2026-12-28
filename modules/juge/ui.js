/* Module Juge de Merly : trie les offres, les note par des règles, apprend des oui et des non.
   Les notes restent en mémoire et dans les réglages du module : rien n'est écrit dans les offres.
   Tout texte affiché passe par esc ; les clics passent par data-a / data-x, jamais par du code construit. */
(() => {
const M = MerlyModules, ID = "juge", esc = s => M.esc(s == null ? "" : String(s)).replace(/'/g, "&#39;"), $ = s => document.querySelector(s);
const CSS = ".ju-badge{font:11px var(--mono);white-space:nowrap;background:var(--bec);color:var(--ink);border-radius:99px;padding:1px 7px}\n.ju-chif{display:flex;gap:14px;flex-wrap:wrap}\n.ju-chif>div{flex:1;min-width:150px;border:1px solid var(--line);border-radius:14px;padding:14px 18px;background:#fff;cursor:pointer}\n.ju-chif>div.on{box-shadow:inset 0 0 0 2px var(--ink)}\n.ju-chif b{display:block;font:400 40px/1 var(--serif);margin-bottom:4px}\n.ju-chif .k{font-size:13px}\n.ju-pts{display:flex;gap:3px;flex-wrap:wrap;margin:10px 0 2px}\n.ju-pts i{width:9px;height:9px;border-radius:50%;background:var(--hair)}\n.ju-pts i.on{background:var(--ink)}\n.ju-row{display:grid;grid-template-columns:44px 1fr auto;gap:2px 14px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}\n.ju-row:first-child{border-top:0}\n.ju-row .hex,.ju-row .cube-vide{width:40px;height:44px;grid-row:span 2}\n.ju-row .t{font-weight:500}\n.ju-row .k{grid-column:2/3}\n.ju-row .dr{grid-row:span 2;display:flex;gap:8px;align-items:center}\n.ju-row.deux{grid-template-columns:44px 18px 44px 1fr auto}\n.ju-row.deux .fl{color:var(--mute);grid-row:span 2;text-align:center}\n.ju-row.deux .k{grid-column:4/5}\n.ju-cit{font-style:italic;color:var(--ink);background:#f6f6f3;border-radius:6px;padding:1px 6px}\n.ju-chip{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:99px;font-size:12.5px;background:#f3f3f1;white-space:nowrap}\n.ju-chip.plus{background:#e8f3e8}.ju-chip.moins{background:#fbe9e7}\n.ju-chip a{cursor:pointer;opacity:.55}\n.ju-chips{display:flex;flex-wrap:wrap;gap:6px}\n.ju-cat{display:flex;align-items:center;gap:10px;margin:0 0 4px}\n.ju-cat .so-ico{width:26px;height:26px}\n.ju-com{margin-top:8px;display:flex;gap:8px}\n.ju-com input,.ju-in{flex:1;border:1px solid var(--hair);border-radius:99px;padding:7px 14px;font:inherit;font-size:13px;background:#fff}\n.ju-lien{font-size:12.5px;text-decoration:underline;cursor:pointer;color:var(--mute)}\n.ju-lien:hover{color:var(--ink)}\n.ju-asp{display:grid;grid-template-columns:22px 26px 1fr auto;gap:4px 12px;align-items:center}\n@media(max-width:1180px){.ju-asp>div:nth-child(4){grid-column:3/5;grid-row:2}}\n.ju-asp .fl{display:flex;flex-direction:column;line-height:1}\n.ju-asp .fl a{cursor:pointer;color:var(--mute);padding:1px 3px;font-size:11px}\n.ju-asp .fl a:hover{color:var(--ink)}\n.ju-asp .rg{font:400 22px var(--serif);text-align:center}\n.ju-asp .det{grid-column:3/5;display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:13px}\n.ju-asp .det input{width:74px;border:1px solid var(--hair);border-radius:8px;padding:4px 8px;font:inherit}\n.ju-aide{grid-column:3/5;font-size:13px;background:#fff8e1;border-radius:10px;padding:8px 12px}\n.so-seg button.on.rouge{background:#b3261e}\n.ju-envoi label{display:flex;gap:10px;align-items:flex-start;padding:7px 0;font-size:14px}\n.ju-envoi label input{margin-top:3px}\n.ju-roue{width:18px;height:18px;border-radius:50%;border:2px solid var(--hair);border-top-color:var(--ink);animation:juR .8s linear infinite;display:inline-block;vertical-align:middle}\n@keyframes juR{to{transform:rotate(360deg)}}\n.ju-pq{margin-top:18px;padding:12px 16px;border-radius:14px;background:#f6f6f3;border:1px solid var(--line)}.ju-pq h4{margin:0 0 6px;font:500 13px var(--mono);color:var(--mute)}.ju-pq .bas{display:flex;justify-content:flex-end;margin-top:4px}\n.ju-pq input{flex:1;border:0;background:transparent;font:inherit;font-size:13.5px;outline:none;min-width:120px}\n.ju-pq .k{font-size:12px;color:var(--mute);white-space:nowrap}\n.ju-pq kbd{font:10.5px var(--mono);border:1px solid var(--hair);border-bottom-width:2px;border-radius:4px;padding:0 4px;background:#fff}\n[data-tip]{position:relative;cursor:help}\n[data-tip]:hover::after{content:attr(data-tip);position:absolute;left:0;top:calc(100% + 6px);z-index:30;width:250px;background:var(--ink);color:#fff;font:400 12.5px/1.45 \"Inter\",system-ui,sans-serif;padding:9px 12px;border-radius:10px;white-space:normal;box-shadow:0 8px 24px rgba(0,0,0,.2)}\n.ju-mod{position:fixed;inset:0;z-index:980;background:rgba(11,11,11,.35);display:grid;place-items:center;padding:30px}\n.ju-mod>div{background:#fff;border-radius:18px;width:min(760px,100%);max-height:88vh;overflow:auto;padding:26px 30px;box-shadow:0 20px 60px rgba(0,0,0,.25);position:relative}\n.ju-mod .x{position:absolute;right:16px;top:14px;font-size:20px;color:var(--mute);cursor:pointer}\n.ju-mod .f-hd{grid-template-columns:84px 1fr}\n.ju-desc{font-size:14px;line-height:1.6;color:var(--g1);white-space:pre-line}\n.ju-dec{font-size:11.5px;padding:2px 9px;border-radius:99px;background:#f3f3f1;white-space:nowrap}\n.ju-dec.non{background:#fbe9e7}.ju-dec.oui{background:#e8f3e8}\n.ju-rem{font-size:12.5px}\n.ju-rem.bien{color:#2f7d32}.ju-rem.mal{color:#b3261e}\n.ju-row.clic{cursor:pointer;border-radius:10px}.ju-row.clic:hover{background:#fafaf8}\n.ju-envoi .sous{margin-left:28px;border-left:2px solid var(--line);padding-left:14px}\n.ju-envoi .sous label{font-size:13.5px;padding:5px 0}\n.ju-envoi textarea{width:100%;min-height:150px;border:1px solid var(--hair);border-radius:12px;padding:12px 14px;font:inherit;font-size:14px;resize:vertical;margin-top:4px}\n.ju-fixe{display:flex;gap:10px;align-items:center;font-size:13.5px;padding:8px 0;color:var(--mute)}\n.ju-sens{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;font-size:13px;font-weight:600}\n.ju-sens.oui{background:#e8f3e8;color:#2f7d32}.ju-sens.non{background:#fbe9e7;color:#b3261e}\n.ju-vs{display:inline-flex;align-items:center;gap:6px}\n.ju-bil>div{cursor:default}.ju-bil b{margin:6px 0 2px}\n.ju-pq textarea{display:block;width:100%;box-sizing:border-box;border:0;background:transparent;font:inherit;font-size:14px;outline:none;resize:none;overflow:hidden;min-height:24px;line-height:1.5}\n.ju-entl{display:flex;align-items:center;gap:10px;margin-top:8px}\n.ju-entb{display:inline-flex;gap:4px;padding:3px;border-radius:99px;background:#f4f4f1}\n.ju-entb button{width:30px;height:30px;border-radius:50%;display:grid;place-items:center;color:#9a9a94;transition:background .15s,color .15s,transform .1s}\n.ju-entb button svg{width:17px;height:17px}\n.ju-entb button:hover{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button:active{transform:scale(.92)}\n.ju-entb button.fav{background:#fff;color:#d99a00;box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button.noir{background:#fff;color:#c0392b;box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button[data-tip]:hover::after{width:auto;white-space:nowrap;left:50%;transform:translateX(-50%)}\n.ju-envs{margin:10px 0 8px;border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:#fcfcfa}\n.ju-asp .det .ju-envs input.ju-in{width:100%;border-radius:99px;padding:7px 14px;box-sizing:border-box;margin-bottom:6px}\n.ju-ecat{border-top:1px solid var(--line)}.ju-ecat:first-of-type{border-top:0}\n.ju-ecat .h{display:flex;align-items:center;gap:8px;padding:9px 2px;cursor:pointer}\n.crit .n[data-tip]{text-decoration:underline dotted var(--hair);text-underline-offset:3px}\nbody:not(.m-juge) .mod-juge{display:none!important}\n.ju-asp .det input.ju-long{width:auto;flex:1;min-width:180px}\n.ju-note{font-size:13px;background:#fff8e1;border-radius:10px;padding:10px 14px;margin-top:14px}\n.ju-ec{margin-top:14px;padding:12px 16px;border-radius:14px;background:#fbe9e7;font-size:13.5px;display:flex;gap:12px;align-items:center;justify-content:space-between}\n.ju-ec button{background:#fff;border-radius:99px;padding:6px 14px;font-size:13px;white-space:nowrap}\n.so-plein .ju-row button.bt{flex:none}\n";
const WIN = /Windows/i.test(navigator.userAgent), ENV_MAX = 10;
const ic = d => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const BAL = '<path d="M8 2v12M4 14h8M3 5h10M3 5l-2 4h4zM13 5l-2 4h4z"/>';
const JIC = { tri: ic('<path d="M2 3h12l-4.5 5.5V13l-3 1.5v-6z"/>'), prog: ic('<path d="M2 13l4-4 3 3 5-6"/>'),
  compris: ic('<circle cx="8" cy="6" r="3"/><path d="M3 14c1-3 3-4 5-4s4 1 5 4"/>'), hist: ic('<circle cx="8" cy="8" r="6"/><path d="M8 4.5V8l2.5 1.5"/>'),
  asp: ic('<path d="M3 4h10M3 8h7M3 12h4"/>'), ent: ic('<path d="M8 2l1.8 3.8 4.2.5-3.1 2.9.8 4.1L8 11.3 4.3 13.3l.8-4.1L2 6.3l4.2-.5z"/>'),
  envoi: ic('<path d="M14 2L2 7l5 2 2 5z"/>') };
const ASP = {
  metier: ["Le métier et tes envies", "Le poste correspond à tes métiers, et l'annonce parle de ce qui te motive. Tes retours affinent cette note."],
  lieu: ["La distance", "La distance à vol d'oiseau entre chez toi et le lieu de l'offre, quand l'annonce le donne."],
  salaire: ["Le salaire", "Le salaire annoncé, comparé à ta fourchette."],
  exp: ["L'expérience demandée", "Le nombre d'années d'expérience que l'offre exige."],
  contrat: ["Le contrat", "Le type de contrat : CDI, CDD, saisonnier, intérim."],
  permis: ["Diplômes, permis, CACES", "Ce que l'offre exige et que tu as, ou pas."],
  ent: ["L'entreprise", "Tes favorites gagnent des points, ta liste noire est toujours écartée."],
  horaires: ["Les horaires", "Week-ends, nuits, horaires décalés."],
  ambiance: ["L'ambiance et les valeurs", "Petite équipe, maison familiale, bio : ce que l'annonce en dit."] };
const UNITE = { lieu: "km", salaire: "€ net / mois", exp: "ans" }, SANS_R = ["permis", "ent", "ambiance"];
const CONTRATS = ["CDI", "CDD", "Saisonnier", "Intérim", "Alternance", "Stage"];
const EXIG = ["Permis B", "Permis BE", "Permis C", "Permis CE", "CACES", "Certiphyto", "Habilitation électrique", "CAP", "BEP", "Bac", "Bac pro", "BTS", "Licence", "Master"];
const ENV_CAT = { "Le contenu du travail": ["Manuel, concret", "Technique", "Créativité", "Résoudre des problèmes", "Automatisation", "Nouveauté", "Variété des tâches", "Travail de précision", "Chiffres, analyse", "Informatique, outils"],
  "La façon de travailler": ["Autonomie", "Responsabilités", "Prise d'initiative", "Horaires réguliers", "Rythme calme", "Rythme soutenu", "Télétravail", "Bouger, se déplacer", "Organisation, rigueur", "Polyvalence"],
  "Les gens": ["Travail d'équipe", "Contact client", "Petite équipe", "Grande entreprise", "Transmettre, former", "Encadrer une équipe", "Travailler seul", "Ambiance familiale"],
  "Le cadre": ["Travail dehors", "Nature, vigne", "Atelier", "Bureau", "Saisonnier", "Près de chez moi", "International"],
  "Apprendre et évoluer": ["Apprendre", "Se former", "Évoluer vite", "Stabilité", "Monter en compétences"],
  "Le sens": ["Utile aux autres", "Écologie, bio", "Produit local", "Savoir-faire, artisanat", "Qualité avant tout"] };
const AIDE = { salaire: "Une offre sous ta fourchette sera écartée, même dans une entreprise que tu adores. Souvent, « Ça compte » suffit : elle perd des points sans disparaître.",
  lieu: "Au-delà de cette distance, l'offre est écartée. Un poste idéal 2 km plus loin disparaîtra aussi.",
  contrat: "Les autres contrats sont écartés. Un CDD peut pourtant mener à un CDI.",
  exp: "Les offres hors de ce que tu as mis sont écartées. Beaucoup d'employeurs acceptent pourtant moins que ce qu'ils écrivent.",
  metier: "Les offres d'un autre métier sont écartées, même proches du tien.", horaires: "Les offres qui annoncent week-end, nuit ou horaires décalés sont écartées." };
const TIP = { "Métier": ASP.metier[1], "Lieu et trajet": ASP.lieu[1], "Contrat": "Le type de contrat, comparé à ceux que tu acceptes.", "Salaire": ASP.salaire[1],
  "Fraîcheur": "Une offre récente a plus de chances d'être encore ouverte.", "Expérience": "Les années d'expérience demandées, comparées à ta limite." };

const J = { vue: "tri", e: null, v: {}, triVu: "gardees", triOuv: null, enc: null, calc: false, ap: null, apL: null, compris: null, envQ: "", envCat: null, com: {}, ville: null, max: 30, err: "", retour: "", inc: { r: 1, n: 1, c: 0 } };
const pl = (n, m) => `${n.toLocaleString("fr-FR")} ${m}${n > 1 ? "s" : ""}`;
const jour = t => { const d = new Date(t); return isNaN(d) ? "" : d.toDateString() === new Date().toDateString() ? "aujourd'hui" : d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }); };
const ouverte = () => { const c = $(".cols"), b = $('.side .it[data-v="juge"]'); return !!(c && c.classList.contains("en-page") && b && b.classList.contains("on")); };

/* Un appel à la fois : le côté Python relit et réécrit les mêmes réglages. */
let file = Promise.resolve();
const suite = f => { const p = file.then(f); file = p.catch(() => {}); return p; };
const appel = (f, ...a) => suite(async () => { const r = await M.appeler(ID, f, ...a); if (!r || r.erreur) throw new Error((r && r.erreur) || "Le Juge n'a pas répondu."); return r.ok; });
const ecrire = (k, v) => suite(() => M.ecrire(ID, k, v));
const rate = e => { console.error(e); toast("Le Juge a eu un souci : " + (e.message || e)); };

/* ---------- les notes, posées sur les offres en mémoire seulement ---------- */
const vraies = () => TOUT.filter(o => !o.exemple);
const traitee = o => o.statut === "non" || (o.et || 0) >= 1 || !!o.fin;
const triee = o => !!(J.e && J.e.tri && J.e.tri.vus && J.e.tri.vus[o.id]);
const aTrier = () => vraies().filter(o => !traitee(o) && !triee(o));
const ecartee = o => !o.exemple && !traitee(o) && triee(o) && !!(J.v[o.id] && J.v[o.id].ec);
function poser() { for (const o of TOUT) { if (o.exemple) continue; const v = triee(o) || traitee(o) ? J.v[o.id] : null; o.n = v ? v.n : null; o.a = v && v.n != null ? v.a : null; o.rq = v ? v.rq : []; } }
const nu = o => o && !o.exemple ? Object.assign({}, o, { n: null, a: null, rq: [] }) : o;
async function noter(ids) { Object.assign(J.v, await appel("juger", ids || null)); poser(); }
/* un « pourquoi » tapé mais pas encore écrit dans la base reste celui qu'on montre */
async function recharger() { const e = await appel("etat"); Object.assign(e.pq, enVol, enAttente); J.e = e; }
/* ce que la fiche ouverte montre du Juge : redessinée après un tri seulement si ça a changé, et si on n'y écrit pas */
let ficheVue = null;
const vuDe = o => o && !o.exemple ? JSON.stringify([o.id, o.n, o.a, triee(o) || traitee(o), ecartee(o)]) : null;
function afficher() { poser();
  if (M.rafraichir) { if ($(".cols").classList.contains("en-page")) compteurs(); else { M.rafraichir(); if (vuDe(LISTE[SEL]) !== ficheVue) M.ficheAJour(); }
    if (ouverte()) M.sansPerdre(document.getElementById("page"), rendre); return; }
  /* Merly d'avant la 0.9.8 */
  const o = LISTE[SEL]; filtrerVue(); const i = LISTE.indexOf(o); SEL = i >= 0 ? i : Math.max(0, Math.min(SEL, LISTE.length - 1));
  if ($(".cols").classList.contains("en-page")) compteurs(); else tout(); if (ouverte()) rendre(); }

/* ---------- la page ---------- */
const aspOn = () => J.e.regl.asp.filter(a => a.on), asp = k => J.e.regl.asp.find(a => a.k === k);
const nb = v => Number(v).toLocaleString("fr-FR");
const vide = v => v == null || v === "";
function det(a) {
  if (UNITE[a.k]) { const u = UNITE[a.k], b = vide(a.val) ? null : a.val, h = vide(a.val2) ? null : a.val2;
    if (a.mode === "max") return h == null ? "à remplir" : `${nb(h)} ${u} au plus`;
    if (a.mode === "min") return b == null ? "à remplir" : `au moins ${nb(b)} ${u}`;
    return b == null || h == null ? "à remplir" : `de ${nb(b)} à ${nb(h)} ${u}`; }
  if (a.k === "metier") return (a.metiers || []).join(", ") || "à remplir";
  if (a.k === "horaires") return "ni week-end, ni nuit, ni décalés";
  return (a.ch || []).join(", ") || "à remplir"; }
const bt = (a, x, t, c, plus) => `<button class="bt ${c || ""}" data-a="${a}" data-x="${esc(x)}" ${plus || ""}>${t}</button>`;
const lien = (a, x, t) => `<span class="ju-lien" data-a="${a}" data-x="${esc(x)}">${t}</span>`;
const seg = L => `<div class="so-seg">${L.map(([a, x, t, on, c]) => `<button class="${on ? "on " + (c || "") : ""}" data-a="${a}" data-x="${esc(x)}">${t}</button>`).join("")}</div>`;
const cub = n => n == null ? `<div class="cube-vide" title="Pas assez d'infos dans l'annonce pour une note">?</div>` : `<div class="hex">${cube(n).replace(/^<div class="hex[^"]*"[^>]*>|<\/div>$/g, "")}</div>`;
const parId = id => TOUT.find(o => o.id === id);

function rendre() {
  const p = document.getElementById("page"); if (!p) return; p.classList.add("so-plein");
  if (J.err) { p.innerHTML = `<div class="vide">Le Juge n'a pas pu démarrer : ${esc(J.err)}</div>`; return; }
  if (!J.e) { p.innerHTML = `<div class="vide"><span class="ju-roue"></span> Le Juge ouvre ses dossiers…</div>`; return; }
  const E = J.e, nv = aTrier().length, tri = E.tri, pret = E.retours >= E.besoin, haut = $(".so-d") ? $(".so-d").scrollTop : 0, memo = p.dataset.juVue === J.vue;
  const it = (k, nm, sous, cl, b) => `<button class="so-it ${J.vue === k ? "on" : ""}" data-a="vue" data-x="${k}"><span class="so-ico ${cl || ""}">${JIC[k]}</span><span class="nm">${nm}</span>${b ? `<span class="ju-badge">${b}</span>` : "<span></span>"}<span class="k">${sous}</span></button>`;
  const ec = vraies().filter(ecartee).length;
  p.innerHTML = `<div class="so-tete"><div><h2>Juge</h2><div class="sous">Il trie tes nouvelles offres et les note selon ce qui compte pour toi. Il apprend surtout de tes retours.</div></div>
  <div class="act">${J.enc ? `<div class="k">Tri en cours</div>` : nv ? `<div class="k">${pl(nv, "nouvelle")} offre${nv > 1 ? "s" : ""}<br>pas encore triée${nv > 1 ? "s" : ""}</div>${bt("trier", "", "Lancer le tri", "noir gros")}` : `<div class="k">${vraies().length ? "Toutes tes offres<br>sont triées" : "Pas encore d'offre<br>à trier"}</div>`}</div></div>
 <div class="so-corps"><div class="so-g so-rnav">
  ${it("tri", "Tri des offres", nv ? `${nb(nv)} à trier` : tri ? `${nb(ec)} écartée${ec > 1 ? "s" : ""}` : "Rien à trier", "", nv || "")}
  ${it("prog", E.proposee ? "Nouvelle version prête" : J.calc ? "Calcul en cours" : pret ? "Nouvelle version possible" : "Progrès", E.proposee ? "À regarder" : pret ? "Lance le calcul quand tu veux" : `${E.retours} retour${E.retours > 1 ? "s" : ""} sur ${E.besoin}`, "", E.proposee || pret ? "1" : "")}
  ${it("compris", "Ce que j'ai compris de toi", J.compris ? (J.compris.length ? pl(J.compris.length, "remarque") : "Rien encore") : "D'après tes retours")}
  ${it("hist", "Historique", `Version ${E.active} en place`)}
  <div class="so-gt">Tes réglages</div>
  ${it("asp", "Ce qui compte pour toi", pl(aspOn().length, "aspect"), "clair", !(asp("metier").metiers || []).length ? "!" : "")}
  ${it("ent", "Tes entreprises", `${pl(E.regl.fav.length, "favorite")}, ${E.regl.noir.length} en liste noire`, "clair")}
  <div class="so-gt"></div>
  ${it("envoi", "Envoyer un retour", "sur le Juge, à l'équipe dev", "clair")}
 </div><div class="so-d"><div class="so-d-in">${({ tri: vTri, prog: vProg, compris: vCompris, hist: vHist, asp: vAsp, ent: vEnt, envoi: vEnvoi })[J.vue]()}</div></div></div>`;
  p.dataset.juVue = J.vue; if (memo) $(".so-d").scrollTop = haut;
}

/* ----- Tri ----- */
function vTri() {
  const E = J.e, nv = aTrier().length, reds = aspOn().filter(a => a.r && !SANS_R.includes(a.k)), sansM = !(asp("metier").metiers || []).length;
  const regles = `<div class="so-sec"><h4>Ce qui écarte une offre<span>tes critères rédhibitoires</span></h4><div class="so-boite"><div class="ju-chips">${reds.map(a => `<span class="ju-chip moins">${ASP[a.k][0]} : ${esc(det(a))}</span>`).join("")}<span class="ju-chip moins">Liste noire : ${pl(E.regl.noir.length, "entreprise")}</span></div>
  <div class="k" style="margin-top:10px">Le reste n'écarte jamais : ça fait juste monter ou baisser la note. Une info absente de l'annonce n'écarte jamais non plus. ${lien("vue", "asp", "Changer")}</div></div></div>`;
  const avert = sansM ? `<div class="ju-note">Le Juge ne connaît pas encore tes métiers : ses notes seront peu utiles. ${lien("vue", "asp", "Les ajouter")}</div>` : "";
  if (J.enc) return `<h3 class="so-h3"><span class="ju-roue"></span> Tri en cours</h3><div class="k" style="font-size:14px"><b id="ju-tn" style="color:var(--ink)">${J.enc.fait}</b> offres lues sur ${J.enc.total}. Tu peux continuer à utiliser Merly.</div>${regles}`;
  if (!vraies().length) return `<h3 class="so-h3">Pas encore d'offre à trier</h3><div class="k" style="font-size:14px">Ajoute des offres à Merly, puis reviens ici. En attendant, dis au Juge ce qui compte pour toi.</div><div style="margin-top:20px">${bt("vue", "asp", "Ce qui compte pour toi", "noir gros")}</div>${regles}`;
  if (nv) return `<h3 class="so-h3">${pl(nv, "nouvelle")} offre${nv > 1 ? "s" : ""} à trier</h3><div class="k" style="font-size:14px">Le Juge écarte celles qui touchent un critère rédhibitoire, et note les autres. Rien n'est supprimé : tu pourras tout revoir.</div>${avert}
  <div style="margin-top:20px">${bt("trier", "", "Lancer le tri", "noir gros")}</div>${regles}${E.tri ? resultat() : ""}`;
  return `<h3 class="so-h3">${E.tri ? `Tri du ${jour(E.tri.quand) === "aujourd'hui" ? "jour" : jour(E.tri.quand)} : ${pl(E.tri.lues, "offre")} lue${E.tri.lues > 1 ? "s" : ""}` : "Rien à trier"}</h3><div class="k" style="font-size:14px">Si une offre écartée t'intéresse, remets-la : le Juge ne l'écartera plus.</div>${avert}${resultat()}${regles}`;
}
function resultat() {
  const T = vraies().filter(o => !traitee(o) && triee(o)), E = T.filter(ecartee), G = T.filter(o => !ecartee(o)).sort((a, b) => (b.n ?? -1) - (a.n ?? -1)), vu = J.triVu; let l;
  if (vu === "gardees") l = `<div class="so-boite">${G.slice(0, 8).map(o => `<div class="ju-row clic" data-a="voir" data-x="${esc(o.id)}">${cub(o.n)}<div class="t">${txt(o.t)}</div><div class="dr"><span class="k">${txt(o.c)}</span></div><div class="k">${txt(o.e)} · ${txt(o.v)}</div></div>`).join("") || `<div class="k">Aucune offre gardée pour l'instant.</div>`}
   ${G.length ? `<div class="k" style="padding-top:10px;border-top:1px solid var(--line)">${G.length > 8 ? `Et ${nb(G.length - 8)} autre${G.length > 9 ? "s" : ""}, rangée${G.length > 9 ? "s" : ""}` : "Rangées"} dans « À voir » de la meilleure note à la moins bonne. ${lien("avoir", "", "Ouvrir À voir")}</div>` : ""}</div>`;
  else { const g = new Map(); E.forEach(o => { const [r, a] = J.v[o.id].ec; if (!g.has(r)) g.set(r, { a, l: [] }); g.get(r).l.push(o); });
    l = [...g.entries()].sort((a, b) => b[1].l.length - a[1].l.length).map(([r, x], i) => { const ouv = J.triOuv === r || (J.triOuv === null && i === 0);
      return `<div class="so-boite"><div class="so-li" style="cursor:pointer" data-a="raison" data-x="${esc(ouv ? "" : r)}"><div><b>${esc(r)}</b> <span class="k">· ${pl(x.l.length, "offre")}</span><div class="k">Règle : ${esc(x.a)}</div></div><span class="ju-lien">${ouv ? "Masquer" : "Voir"}</span></div>
   ${ouv ? `<div style="margin-top:8px">${x.l.slice(0, J.max).map(o => `<div class="ju-row clic" data-a="voir" data-x="${esc(o.id)}">${cub(o.n)}<div class="t">${txt(o.t)}</div><div class="dr">${btRemettre(o.id)}</div><div class="k">${txt(o.e)}${J.v[o.id].ec[2] ? ` · l'annonce dit <span class="ju-cit">« ${txt(J.v[o.id].ec[2])} »</span>` : ""}</div></div>`).join("")}${x.l.length > J.max ? `<div class="k" style="padding-top:8px">Et ${nb(x.l.length - J.max)} autres du même genre. ${lien("plus", "", "En voir plus")}</div>` : ""}</div>` : ""}</div>`; }).join("") || `<div class="so-boite"><div class="k">Aucune offre écartée.</div></div>`; }
  return `<div class="ju-chif" style="margin-top:18px"><div class="${vu === "gardees" ? "on" : ""}" data-a="trivu" data-x="gardees"><b>${nb(G.length)}</b><span class="k">gardée${G.length > 1 ? "s" : ""} dans « À voir »</span></div>
   <div class="${vu === "ecartees" ? "on" : ""}" data-a="trivu" data-x="ecartees"><b>${nb(E.length)}</b><span class="k">écartée${E.length > 1 ? "s" : ""}, chacune avec sa raison</span></div></div>
  <div class="so-sec"><h4>${vu === "gardees" ? "Les mieux notées" : "Pourquoi elles sont écartées"}<span>${vu === "gardees" ? "clique une offre pour l'aperçu" : "clique une raison, puis une offre"}</span></h4>${l}</div>`;
}
async function trier() {
  if (J.enc) return; const L = aTrier(); if (!L.length) return;
  J.vue = "tri"; J.enc = { fait: 0, total: L.length }; if (ouverte()) rendre();
  try {
    for (let i = 0; i < L.length; i += 200) { const b = L.slice(i, i + 200).map(o => o.id); Object.assign(J.v, await appel("juger", b)); J.enc.fait = Math.min(L.length, i + 200); const e = document.getElementById("ju-tn"); if (e) e.textContent = J.enc.fait; }
    const la = new Set(TOUT.map(o => o.id)), vus = {}; Object.keys((J.e.tri && J.e.tri.vus) || {}).forEach(i => { if (la.has(i)) vus[i] = 1; }); L.forEach(o => vus[o.id] = 1);
    const t = { quand: Date.now(), lues: L.length, vus }; await ecrire("tri", t); J.e.tri = t; J.triVu = "gardees"; J.triOuv = null;
    const g = L.filter(o => !ecartee(o)).length; toast(`Tri fini : ${g} offre${g > 1 ? "s" : ""} gardée${g > 1 ? "s" : ""}, ${L.length - g} écartée${L.length - g > 1 ? "s" : ""}`);
  } catch (e) { rate(e); } finally { J.enc = null; afficher(); }
}
/* Une offre en liste noire ne se remet pas seule : c'est l'entreprise qu'on retire de la liste. */
const btRemettre = (id, c) => J.v[id].ec[1] === "liste noire" ? bt("sortirNoir", id, "Retirer de la liste noire", c) : bt("remettre", id, "La remettre", c);
async function sortirNoir(id) { const o = parId(id), R = J.e.regl; if (!o) return; try { R.noir = R.noir.filter(x => !meme(x, o.e)); await ecrire("regl", R); await noter(); afficher(); const ec = J.v[id] && J.v[id].ec; toast(ec ? `Retirée de la liste noire. L'offre reste écartée : ${ec[0]}` : `${o.e} : retirée de la liste noire`); } catch (e) { rate(e); } }
async function remettre(id) { try { await appel("remettre", id); J.e.remis[id] = 1; await noter([id]); afficher(); toast("Remise dans « À voir »"); } catch (e) { rate(e); } }
function critHtml(o, v) { return CRIT.map(([k, nom]) => { const [n, w] = v.a[k] || [null, ""]; return `<div class="crit ${n == null ? "inconnu" : n >= 75 ? "haut" : n >= 50 ? "moyen" : "bas"}"><div class="n">${nom}</div>${distrib(k, n == null ? -1 : n)}<div class="p">${n == null ? "—" : n}</div><div class="why">${esc(w)}</div></div>`; }).join(""); }
function voir(id) { const o = parId(id), v = J.v[id]; if (!o || !v) return; const ec = ecartee(o) ? v.ec : null, d = document.createElement("div"); d.className = "ju-mod so-plein"; const t = String(o.texte || "");
  d.innerHTML = `<div><span class="x" data-a="fermer">×</span><div class="f-hd">${cub(v.n)}<div>${ec ? `<div class="chips"><span class="chip" style="background:#fbe9e7">Écartée par le tri</span></div>` : ""}<div class="titre" style="font-size:26px">${txt(o.t)}</div><div class="qui">${txt(o.e)} · ${txt(o.v)}</div></div></div>
  ${ec ? `<div class="ju-aide" style="margin-top:14px">${esc(ec[0])}${ec[2] ? ` : l'annonce dit <span class="ju-cit">« ${txt(ec[2])} »</span>` : ""}</div>` : ""}
  <div class="bloc"><h4>${v.n == null ? "Pas assez d'infos pour une note" : `Pourquoi ${v.n} ?`}</h4>${critHtml(o, v)}</div>
  <div class="bloc"><h4>L'annonce</h4><div class="ju-desc">${t ? txt(t.slice(0, 6000)) + (t.length > 6000 ? "…" : "") : "Le texte de l'annonce n'a pas été récupéré."}</div></div>
  <div style="display:flex;gap:8px;margin-top:16px">${ec ? btRemettre(id, "noir") : ""}${bt("fermer", "", "Fermer")}</div></div>`;
  document.body.appendChild(d); }

/* ----- Progrès, nouvelle version ----- */
const marq = ok => `<span class="ju-sens ${ok ? "oui" : "non"}" title="${ok ? "Va dans le sens de ton choix" : "Va contre ton choix"}">${ok ? "✓" : "✗"}</span>`;
function compare(n) { const L = J.apL; if (!L) return `<div class="so-boite"><span class="ju-roue"></span></div>`; if (!L.length) return `<div class="so-boite"><div class="k">Pas encore d'offre traitée à comparer.</div></div>`;
  const c = k => L.filter(x => x[k]).length, bx = (t, x, on) => `<div class="${on ? "on" : ""}"><span class="k">${t}</span><b>${x} <span style="font-size:20px;color:var(--mute)">/ ${L.length}</span></b><span class="k">dans le sens de tes choix</span></div>`;
  return `<div class="ju-chif ju-bil">${bx(`Version ${J.e.active} (en place)`, c("sa"))}${bx(`Version ${n}`, c("sb"), 1)}</div>
 <div class="k" style="margin:10px 0 8px;font-size:13.5px">${marq(1)} la note va dans le sens de ce que tu as fait : 60 ou plus si tu l'as gardée, moins si tu n'en voulais pas. ${marq(0)} elle va contre.</div>
 <div class="so-boite">${L.map(x => { const o = parId(x.id); return o ? `<div class="ju-row deux">${cub(x.a)}<span class="fl">→</span>${cub(x.b)}<div class="t">${txt(o.t)}</div><div class="dr"><span class="ju-dec ${x.oui ? "oui" : "non"}">Ton choix : ${x.oui ? "oui" : "non"}</span><span class="ju-vs">${marq(x.sa)}<span class="fl">→</span>${marq(x.sb)}</span></div><div class="k">${txt(o.e)}</div></div>` : ""; }).join("")}</div>`; }
async function chargerApercu(n) { J.apL = null; rendre(); try { J.apL = await appel("apercu", n); } catch (e) { J.apL = []; rate(e); } if (ouverte()) rendre(); }
function vProg() {
  const E = J.e, v = E.versions.find(x => x.n === E.active) || E.versions[0], suiv = Math.max(...E.versions.map(x => x.n)) + 1;
  if (E.proposee) return vIter();
  if (J.calc) return `<h3 class="so-h3"><span class="ju-roue"></span> Le Juge prépare la version ${suiv}</h3><div class="k" style="font-size:14px">Il relit tes ${E.total} retours et cherche ce qui revient dans tes oui, tes non et tes « pourquoi ».</div>`;
  const place = `<div class="so-sec"><h4>Version en place</h4><div class="so-boite"><div class="so-li"><div><b>Version ${v.n}</b> <span class="k">· depuis ${jour(v.quand) === "aujourd'hui" ? "aujourd'hui" : "le " + jour(v.quand)}</span><div class="k">${esc(v.e)}</div></div>${bt("vue", "hist", "Historique")}</div></div></div>`;
  if (E.retours >= E.besoin) return `<h3 class="so-h3">Tu as ${E.retours} retours : de quoi faire une nouvelle version</h3><div class="k" style="font-size:14px">Le Juge relit tout ce que tu lui as dit, prépare une nouvelle version, puis te montre ce qu'elle changerait. Rien ne change tant que tu n'as pas dit oui.</div>
  <div style="margin-top:20px;display:flex;gap:12px;align-items:center">${bt("calculer", "", `Lancer le calcul de la version ${suiv}`, "noir gros")}<span class="k">Tu peux aussi attendre d'avoir plus de retours.</span></div>${place}`;
  return `<h3 class="so-h3">Ton Juge apprend de tes retours</h3><div class="k" style="font-size:14px">Un retour, c'est un oui ou un non sur une offre, avec ou sans « pourquoi ». Quand il en a assez, le Juge te propose une nouvelle version de ses notes : 50 retours pour la 2<sup>e</sup> version, 40 ensuite, puis 30, jamais moins de 20.</div>
 <div class="so-sec"><h4>Prochaine version<span>${E.retours} / ${E.besoin}</span></h4><div class="so-boite"><div class="ju-pts">${Array.from({ length: E.besoin }, (_, i) => `<i class="${i < E.retours ? "on" : ""}"></i>`).join("")}</div>
  <div class="k" style="margin-top:8px">Encore ${pl(E.besoin - E.retours, "retour")}. Il lui faut des oui et des non. Les « pourquoi » l'aident aussi, même en vrac.</div></div></div>${place}`; }
function vIter() { const E = J.e, P = E.proposee;
  return `<h3 class="so-h3">La version ${P.n} est prête <span class="ju-badge">${P.r} retours</span></h3><div class="k" style="font-size:14px">Regarde ce qui change et les nouvelles notes de tes offres, puis applique, ou attends.</div>
 <div class="so-sec"><h4>Ce qui change<span>réponds seulement si tu sais</span></h4><div class="k" style="margin-bottom:8px;font-size:13.5px">« Non » retire ce changement de la nouvelle version. Si tu ne sais pas, laisse vide. Reclique sur un bouton pour l'enlever.</div><div class="so-boite">${P.change.map(c => { const v = E.avisC[c.id], co = J.com[c.id] !== undefined ? J.com[c.id] : E.com[c.id];
    return `<div class="so-li" style="display:block"><div style="display:flex;gap:12px;align-items:flex-start"><span class="ju-chip ${c.s === "+" ? "plus" : c.s === "-" ? "moins" : ""}">${c.s === "-" ? "−" : esc(c.s)}</span><div style="flex:1"><b>${esc(c.t)}</b><div class="k">${esc(c.d)}</div></div>${seg([["avisC", c.id + "|1", "Oui, c'est bien", v === 1], ["avisC", c.id + "|0", "Non", v === 0]])}${co === undefined ? lien("com", c.id, "Commenter") : ""}</div>
   ${co !== undefined ? `<div class="ju-com"><input data-com="${esc(c.id)}" maxlength="300" placeholder="Ton commentaire" value="${esc(co)}">${bt("comOk", c.id, "OK")}</div>` : ""}</div>`; }).join("")}</div></div>
 <div class="so-sec"><h4>Tes offres avec les nouvelles notes<span>offres que tu as déjà traitées</span></h4>${compare(P.n)}</div>
 <div class="so-sec" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">${bt("appliquer", "", `Appliquer la version ${P.n}`, "noir gros")}${bt("attendre", "", "Pas maintenant", "gros")}
  <span class="k" style="flex:1;min-width:240px">Si tu attends, la version ${E.active} reste en place et le Juge recalculera avec plus de retours.</span></div>`; }
async function calculer() { if (J.calc) return; J.calc = true; rendre(); let r;
  try { r = await appel("calculer"); await recharger(); } catch (e) { rate(e); } J.calc = false;
  if (r && r.rien) { toast("Rien de net dans tes retours : la version en place reste la bonne"); rendre(); } else if (J.e.proposee) await chargerApercu(J.e.proposee.n); else rendre(); }
async function decider(f, msg, ...a) { try { await appel(f, ...a); await recharger(); J.ap = J.apL = J.compris = null; J.com = {}; await noter(); afficher(); toast(msg); } catch (e) { rate(e); } }

/* ----- Ce que j'ai compris ----- */
async function chargerCompris() { try { J.compris = await appel("compris"); } catch (e) { J.compris = []; rate(e); } if (ouverte()) rendre(); }
function vCompris() { const T = `<h3 class="so-h3">Ce que j'ai compris de toi</h3><div class="k" style="font-size:14px">Personne ne sait exactement ce qu'il cherche. Voici ce que le Juge a remarqué dans tes retours, rangé par thème. Dis-lui s'il a vu juste : ça compte pour la prochaine version.</div>`;
  if (!J.compris) return T + `<div class="so-sec"><span class="ju-roue"></span></div>`;
  if (!J.compris.length) return T + `<div class="so-sec"><div class="so-boite"><div class="k">Rien de net pour l'instant. Il faut quelques oui, quelques non, et des offres qui se ressemblent.</div></div></div>`;
  const g = {}; J.compris.forEach(x => (g[x.theme] = g[x.theme] || []).push(x));
  return T + Object.entries(g).map(([th, l]) => `<div class="so-sec"><h4>${esc(th)}</h4><div class="so-boite">${l.map(x => { const v = J.e.avis[x.id]; return `<div class="so-li"><div style="display:flex;gap:12px;align-items:flex-start"><span class="ju-chip ${x.s === "+" ? "plus" : "moins"}">${x.s === "+" ? "Tu aimes" : "Tu évites"}</span><div><b>${esc(x.t)}</b><div class="k">${esc(x.d)}</div></div></div>
  <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px">${seg([["avis", x.id + "|1", "C'est ça", v === 1], ["avis", x.id + "|0", "Pas vraiment", v === 0]])}${v === 1 || v === 0 ? `<span class="k">${v ? "Confirmé" : "Noté : ne comptera pas"} · reclique pour annuler</span>` : ""}</div></div>`; }).join("")}</div></div>`).join(""); }

/* ----- Historique ----- */
function vHist() { const E = J.e, ap = J.ap;
  return `<h3 class="so-h3">Historique</h3><div class="k" style="font-size:14px">Chaque version est gardée avec sa date. Avant de revenir à une ancienne, regarde ce que ça changerait sur tes offres.</div>
 <div class="so-sec"><h4>Tes versions</h4><div class="so-boite">${E.versions.slice().reverse().map(v => `<div class="so-li"><div><b>Version ${v.n}</b> <span class="k">· ${jour(v.quand)} · ${v.r ? `calculée sur ${pl(v.r, "retour")}` : "avant tout retour"}</span><div class="k">${esc(v.e)}</div></div>${v.n === E.active ? `<span class="ju-badge">En place</span>` : bt("apercu", ap === v.n ? "" : v.n, ap === v.n ? "Fermer l'aperçu" : "Aperçu", ap === v.n ? "noir" : "")}</div>`).join("")}</div></div>
 ${ap ? `<div class="so-sec"><h4>Avec la version ${ap}<span>offres que tu as déjà traitées</span></h4>${compare(ap)}<div style="display:flex;gap:10px;margin-top:14px">${bt("revenir", ap, `Revenir à la version ${ap}`, "noir gros")}${bt("apercu", "", `Garder la version ${E.active}`, "gros")}</div></div>` : ""}`; }

/* ----- Ce qui compte pour toi ----- */
const chip = (a, x, t, on, plus) => `<span class="ju-chip ${on ? "plus" : ""}" style="cursor:pointer" data-a="${a}" data-x="${esc(x)}" ${plus || ""}>${t}</span>`;
function detEdit(a) {
  if (a.k === "metier") { const q = J.envQ.toLowerCase(), env = a.env || [], plein = env.length >= ENV_MAX;
    return `<div style="width:100%"><div class="ju-chips" style="align-items:center"><span class="k">Tes métiers :</span>${(a.metiers || []).map((m, i) => `<span class="ju-chip plus">${esc(m)} <a data-a="metMoins" data-x="${i}">×</a></span>`).join("")}</div>
   <div class="ju-com" style="margin-bottom:12px"><input class="ju-long" id="ju-met" maxlength="60" placeholder="Un métier, comme dans une annonce : vendeur, comptable…">${bt("metPlus", "", "Ajouter")}</div>
   <div class="ju-chips" style="align-items:center"><span class="k">Ce qui te motive :</span>${env.map(c => `<span class="ju-chip plus">${esc(c)} <a data-a="env" data-x="${esc(c)}">×</a></span>`).join("")}<span class="ju-badge" style="${plein ? "background:#f3c5bf" : ""}">${env.length} / ${ENV_MAX}</span></div>
  <div class="ju-envs"><input class="ju-in" id="ju-envq" placeholder="Chercher une envie : autonomie, dehors, équipe…" value="${esc(J.envQ)}">
  ${Object.entries(ENV_CAT).map(([cat, l]) => { const v = l.filter(c => !q || c.toLowerCase().includes(q) || cat.toLowerCase().includes(q)); if (!v.length) return ""; const ouv = q || J.envCat === cat, n = l.filter(c => env.includes(c)).length;
    return `<div class="ju-ecat"><div class="h" data-a="envCat" data-x="${esc(cat)}"><b>${esc(cat)}</b> <span class="k">${n ? pl(n, "choisie") + " · " : ""}${l.length} envies</span><span class="k" style="margin-left:auto">${ouv ? "▴" : "▾"}</span></div>${ouv ? `<div class="ju-chips" style="padding:8px 0 4px">${v.map(c => { const on = env.includes(c); return chip("env", c, (on ? "✓ " : "+ ") + esc(c), on); }).join("")}</div>` : ""}</div>`; }).join("")}</div>
  <div class="k">10 au plus : le Juge cherche ces envies dans l'annonce, puis tes retours ajustent.</div></div>`; }
  if (UNITE[a.k]) { const inp = f => `<input inputmode="numeric" data-val="${a.k}|${f}" value="${vide(a[f]) ? "" : esc(a[f])}">`;
    return `${seg([["min", "Au moins"], ["max", "Au plus"], ["entre", "Entre"]].map(([v, l]) => ["mode", a.k + "|" + v, l, a.mode === v]))} ${a.mode === "min" ? inp("val") : a.mode === "max" ? inp("val2") : inp("val") + ` <span class="k">et</span> ` + inp("val2")} <span class="k">${UNITE[a.k]}</span>
    ${a.k === "lieu" ? `<span style="flex-basis:100%"></span><span class="k">Tu pars de :</span><input class="ju-long" id="ju-ville" maxlength="80" placeholder="Ta commune" value="${esc(a.ville || "")}"><span class="k">${!a.ville ? "Reste sur ton ordinateur" : J.ville === null ? "" : J.ville ? `✓ ${esc(J.ville.nom)} (${esc(J.ville.dep)})` : "Commune pas reconnue : vérifie l'écriture"}</span>` : ""}`; }
  if (a.k === "contrat") return `<span class="k">Tu acceptes :</span>${CONTRATS.map(c => chip("ch", a.k + "|" + c, c, (a.ch || []).includes(c))).join("")}`;
  if (a.k === "permis") return `<span class="k">Tu as :</span>${EXIG.map(c => chip("ch", a.k + "|" + c, c, (a.ch || []).includes(c))).join("")}`;
  return ""; }
function vAsp() { const on = aspOn(), off = J.e.regl.asp.filter(a => !a.on);
  return `<h3 class="so-h3">Ce qui compte pour toi</h3><div class="k" style="font-size:14px">Du plus important au moins important. « Rédhibitoire » écarte l'offre au tri ; « Ça compte » fait juste monter ou baisser la note.</div>
 <div class="so-sec"><h4>Tes aspects<span>flèches pour classer</span></h4><div class="so-boite">${on.map((a, i) => { const d = detEdit(a); return `<div class="so-li" style="display:block"><div class="ju-asp"><div class="fl"><a data-a="monter" data-x="${a.k}|-1">▲</a><a data-a="monter" data-x="${a.k}|1">▼</a></div><span class="rg">${i + 1}</span>
  <div><b title="${esc(ASP[a.k][1])}">${ASP[a.k][0]}</b></div><div style="display:flex;gap:8px;align-items:center">${SANS_R.includes(a.k) ? `<span class="k">Fait juste varier la note</span>` : seg([["red", a.k + "|0", "Ça compte", !a.r], ["red", a.k + "|1", "Rédhibitoire", !!a.r, "rouge"]])}<span class="ju-lien" title="Ne compte pas" data-a="on" data-x="${a.k}|0">×</span></div>
  ${d ? `<div class="det">${d}</div>` : ""}${a.r && !SANS_R.includes(a.k) ? `<div class="ju-aide">${AIDE[a.k] || ""}</div>` : ""}</div></div>`; }).join("")}</div>
 ${off.length ? `<div class="k ju-chips" style="margin-top:12px;align-items:center">Autres aspects possibles : ${off.map(a => chip("on", a.k + "|1", "+ " + ASP[a.k][0], 0, `title="${esc(ASP[a.k][1])}"`)).join(" ")}</div>` : ""}</div>`; }

/* ----- Tes entreprises ----- */
function vEnt() { const l = (c, nm, d) => `<div class="so-sec"><h4>${nm}<span>${J.e.regl[c].length}</span></h4><div class="so-boite"><div class="k" style="margin-bottom:10px">${d}</div><div class="ju-chips">${J.e.regl[c].map((e, i) => `<span class="ju-chip ${c === "fav" ? "plus" : "moins"}">${c === "fav" ? "★" : "✕"} ${esc(e)} <a data-a="entMoins" data-x="${c}|${i}">×</a></span>`).join("")}</div>
  <div class="ju-com" style="margin-top:12px"><input id="ju-${c}" maxlength="120" placeholder="Nom de l'entreprise">${bt("entPlus", c, "Ajouter")}</div></div></div>`;
  return `<h3 class="so-h3">Tes entreprises</h3><div class="k" style="font-size:14px">Tu peux aussi les marquer depuis une offre, à côté du nom de l'entreprise.</div>${l("fav", "Favorites", "Elles gagnent des points.")}${l("noir", "Liste noire", "Leurs offres sont toujours écartées.")}`; }

/* ----- Envoyer un retour ----- */
function vEnvoi() { const c = (k, t) => `<label><input type="checkbox" data-inc="${k}" ${J.inc[k] ? "checked" : ""}> ${t}</label>`;
  return `<h3 class="so-h3">Envoyer un retour sur le Juge</h3><div class="k" style="font-size:14px">Le Juge se trompe ? Raconte-le à l'équipe dev de Merly. Tu verras exactement ce qui part avant l'envoi.</div>
 <div class="so-sec ju-envoi"><h4>Ce qui ne va pas</h4><textarea id="ju-env-t" maxlength="300" placeholder="Explique avec tes mots, en 300 caractères. Ex. : il écarte toutes les offres à temps partiel alors que c'est ce que je cherche.">${esc(J.retour)}</textarea>${WIN ? `<div class="k">Astuce : Windows + H pour dicter.</div>` : ""}</div>
 <div class="so-sec"><h4>Ce qui part avec</h4><div class="so-boite ju-envoi">${c("r", "L'ordre de tes aspects et ceux qui sont rédhibitoires")}${c("n", "Des chiffres : offres triées, écartées, nombre de retours")}${c("c", "Tes commentaires sur « ce qui change »")}
  <div class="ju-fixe">✓ Toujours envoyé : le numéro de version du Juge et de Merly.</div></div>
  <div class="k" style="margin-top:10px">Jamais ajouté : ton CV, ta commune, tes métiers, tes entreprises, tes offres, tes « pourquoi ».</div><div style="margin-top:14px">${bt("envoyer", "", "Envoyer", "noir gros")}</div></div>`; }
async function envoyer() { const t = J.retour.trim(); if (!t) { toast("Écris d'abord ce qui ne va pas"); return; } const d = [t];
  if (J.inc.n) d.push(`v${J.e.active}, ${J.e.total} retours, ${vraies().filter(triee).length} triées, ${vraies().filter(ecartee).length} écartées`);
  if (J.inc.r) d.push("aspects : " + aspOn().map(a => a.k + (a.r ? "!" : "")).join(">"));
  if (J.inc.c) { const c = Object.values(J.e.com).filter(Boolean); if (c.length) d.push("commentaires : " + c.join(" / ")); }
  try { const r = await M.retour({ type: "avis", module: ID, resultat: "juge", detail: d.join("\n") }, { force: true }); if (r && r.envoye) { J.retour = ""; rendre(); } } catch (e) { rate(e); } }

/* ---------- réglages : enregistrés tout de suite, notes refaites juste après ---------- */
let tR;
function reglage(dessin) { if (dessin !== false) rendre(); clearTimeout(tR); tR = setTimeout(async () => { tR = null; try { await ecrire("regl", J.e.regl); await noter(); afficher(); } catch (e) { rate(e); } }, 450); }
async function verifierVille() { const v = asp("lieu").ville; J.ville = null; if (v) try { const r = await appel("ville", v); if (asp("lieu").ville === v) J.ville = r || false; } catch (e) { rate(e); } if (ouverte() && J.vue === "asp") rendre(); }
function focus(id) { const i = document.getElementById(id); if (i) { i.focus(); try { i.setSelectionRange(999, 999); } catch (e) {} } }
function plusMetier() { const i = document.getElementById("ju-met"), a = asp("metier"), v = (i.value || "").trim(); if (!v) return; a.metiers = a.metiers || []; v.split(/[,;]/).map(x => x.trim()).filter(Boolean).forEach(x => { if (!a.metiers.some(y => y.toLowerCase() === x.toLowerCase())) a.metiers.push(x); }); reglage(); focus("ju-met"); }
function plusEnt(c) { const i = document.getElementById("ju-" + c), v = (i.value || "").trim(); if (!v) return; marquer(c, v, true); reglage(); focus("ju-" + c); }
/* Même règle que meme_ent() dans module.py : « Exemple » et « Exemple SAS » sont la même entreprise. */
const nomEnt = x => String(x || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").replace(/\b(sas|sarl|sa|eurl|scea|earl|gfa|sasu|snc|groupe)\b/g, " ").replace(/\s+/g, " ").trim();
const meme = (a, b) => { const x = nomEnt(a), y = nomEnt(b); return x || y ? x === y : String(a || "").trim().toLowerCase() === String(b || "").trim().toLowerCase(); };
function marquer(c, e, seul) { const R = J.e.regl, au = c === "fav" ? "noir" : "fav", la = R[c].some(x => meme(x, e)); if (la) { if (!seul) R[c] = R[c].filter(x => !meme(x, e)); return false; } R[c].push(e); R[au] = R[au].filter(x => !meme(x, e)); return true; }
function avis(cle, x) { const i = x.lastIndexOf("|"), id = x.slice(0, i), v = +x.slice(i + 1), A = J.e[cle]; if (A[id] === v) delete A[id]; else A[id] = v; return ecrire(cle, A); }

const ACTES = {
  vue(x) { J.vue = x; J.ap = null; J.apL = null; rendre(); $(".so-d").scrollTop = 0; if (x === "compris") { J.compris = null; rendre(); chargerCompris(); } if (x === "prog" && J.e.proposee) chargerApercu(J.e.proposee.n); if (x === "asp" && asp("lieu").on) verifierVille(); },
  trier, voir, remettre(x) { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); return remettre(x); }, sortirNoir(x) { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); return sortirNoir(x); }, fermer(x, el) { el.closest(".ju-mod").remove(); },
  trivu(x) { J.triVu = x; J.triOuv = null; rendre(); }, raison(x) { J.triOuv = x; J.max = 30; rendre(); }, plus() { J.max += 50; rendre(); }, avoir() { vue($('.side .it[data-v="voir"]')); },
  calculer, appliquer() { return decider("appliquer", "Nouvelle version appliquée. Tes notes sont à jour."); }, attendre() { return decider("attendre", "La version en place ne change pas."); },
  revenir(x) { return decider("revenir", `Tu es revenu à la version ${x}. Tes notes sont recalculées.`, +x); },
  apercu(x) { J.ap = x ? +x : null; if (J.ap) return chargerApercu(J.ap); rendre(); },
  async avisC(x) { try { await avis("avisC", x); await chargerApercu(J.e.proposee.n); } catch (e) { rate(e); } }, async avis(x) { try { const p = avis("avis", x); rendre(); await p; } catch (e) { rate(e); } },
  com(x) { J.com[x] = ""; rendre(); }, async comOk(x) { J.e.com[x] = J.com[x] !== undefined ? J.com[x] : J.e.com[x]; if (!J.e.com[x]) delete J.e.com[x]; delete J.com[x]; try { await ecrire("com", J.e.com); toast("Commentaire gardé"); } catch (e) { rate(e); } rendre(); },
  metPlus: plusMetier, metMoins(x) { asp("metier").metiers.splice(+x, 1); reglage(); },
  env(x) { const a = asp("metier"); a.env = a.env || []; const i = a.env.indexOf(x); if (i >= 0) a.env.splice(i, 1); else if (a.env.length >= ENV_MAX) return toast("10 envies au plus : enlève-en une d'abord"); else a.env.push(x); reglage(); },
  envCat(x) { J.envCat = J.envCat === x ? null : x; rendre(); }, mode(x) { const [k, v] = x.split("|"); asp(k).mode = v; reglage(); },
  ch(x) { const i = x.indexOf("|"), a = asp(x.slice(0, i)), c = x.slice(i + 1); a.ch = a.ch || []; const j = a.ch.indexOf(c); j < 0 ? a.ch.push(c) : a.ch.splice(j, 1); reglage(); },
  monter(x) { const [k, d] = x.split("|"), on = aspOn(), i = on.findIndex(a => a.k === k), j = i + +d; if (j < 0 || j >= on.length) return; const A = J.e.regl.asp, p = A.indexOf(on[i]), q = A.indexOf(on[j]); [A[p], A[q]] = [A[q], A[p]]; reglage(); },
  red(x) { const [k, v] = x.split("|"); asp(k).r = +v; reglage(); }, on(x) { const [k, v] = x.split("|"); asp(k).on = +v; reglage(); if (k === "lieu" && +v) verifierVille(); },
  entPlus: plusEnt, entMoins(x) { const [c, i] = x.split("|"); J.e.regl[c].splice(+i, 1); reglage(); }, envoyer,
  marque(x) { const o = LISTE[SEL]; if (!o || !J.e) return; const la = marquer(x, o.e); toast(x === "fav" ? (la ? `★ ${o.e} : favorite` : "Retirée des favorites") : la ? `${o.e} : ses offres sont écartées` : "Retirée de la liste noire"); reglage(false); fiche(); } };
function clic(ev) { if (!MODULES.juge) return; const m = ev.target; if (m.classList && m.classList.contains("ju-mod")) return m.remove(); const b = m.closest && m.closest("[data-a]"); if (!b || !b.closest("#page,.ju-mod,#fiche")) return;
  if (b.closest("#page") && !ouverte()) return; if (b.closest("#fiche") && !b.closest(".ju-entb,.ju-ec")) return;
  const f = Object.prototype.hasOwnProperty.call(ACTES, b.dataset.a) && ACTES[b.dataset.a]; if (f) f(b.dataset.x, b); }
let tP; const enAttente = {}, enVol = {};
function vider() { clearTimeout(tP); const L = Object.entries(enAttente); L.forEach(([id, t]) => { delete enAttente[id]; enVol[id] = t; }); return Promise.all(L.map(([id, t]) => appel("pourquoi", id, t).finally(() => { if (enVol[id] === t) delete enVol[id]; }))); }
function saisie(ev) { const i = ev.target; if (!J.e || !i.dataset) return;
  if (i.id === "ju-pq") { i.style.height = "auto"; i.style.height = i.scrollHeight + "px"; J.e.pq[i.dataset.o] = i.value; enAttente[i.dataset.o] = i.value; clearTimeout(tP); tP = setTimeout(() => vider().catch(rate), 700); }
  else if (i.id === "ju-envq") { J.envQ = i.value; rendre(); focus("ju-envq"); } else if (i.id === "ju-env-t") J.retour = i.value; else if (i.dataset.com) J.com[i.dataset.com] = i.value; }
function change(ev) { const i = ev.target; if (!J.e || !i.dataset) return; if (i.id === "ju-pq") { vider().catch(rate); return; } /* zone quittée : écrit tout de suite */
  if (i.dataset.val) { const [k, f] = i.dataset.val.split("|"), t = i.value.replace(/[\s\u00a0\u202f€]/g, "").replace(",", "."), n = t === "" ? null : Number(t); if (n !== null && !(n >= 0)) { toast("Écris un nombre"); i.value = vide(asp(k)[f]) ? "" : asp(k)[f]; return; } asp(k)[f] = n; reglage(false); }
  else if (i.id === "ju-ville") { asp("lieu").ville = i.value.trim(); reglage(false); verifierVille(); } else if (i.dataset.inc) J.inc[i.dataset.inc] = i.checked ? 1 : 0; }
function touche(ev) { if (ev.key === "Escape") { const m = $(".ju-mod"); if (m) m.remove(); return; } if (ev.key !== "Enter") return; const i = ev.target.id; if (i === "ju-met") plusMetier(); else if (i === "ju-fav" || i === "ju-noir") plusEnt(i.slice(3)); else if (i === "ju-ville") ev.target.blur(); }

/* ---------- sur la fiche d'une offre ---------- */
function surFiche() { const o = LISTE[SEL], el = document.getElementById("fiche"); ficheVue = J.e ? vuDe(o) : null; if (!J.e || !o || !el || o.exemple) return;
  const q = el.querySelector(".f-hd .qui"), f = J.e.regl.fav.some(x => meme(x, o.e)), n = J.e.regl.noir.some(x => meme(x, o.e));
  if (q && o.e && o.e !== "Entreprise non précisée" && !el.querySelector(".ju-entb")) { q.insertAdjacentHTML("beforebegin", `<div class="ju-entl"><span class="ju-entb"><button class="${f ? "fav" : ""}" data-a="marque" data-x="fav" title="${f ? "Favorite · clique pour retirer" : "Entreprise favorite"}"><svg viewBox="0 0 20 20" fill="${f ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M10 2.6l2.3 4.7 5.1.7-3.7 3.6.9 5.1-4.6-2.4-4.6 2.4.9-5.1L2.6 8l5.1-.7z"/></svg></button><button class="${n ? "noir" : ""}" data-a="marque" data-x="noir" title="${n ? "Liste noire · clique pour retirer" : "Liste noire : toujours écartée"}"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10" cy="10" r="7"/><path d="M5.1 14.9l9.8-9.8"/></svg></button></span></div>`); const l = el.querySelector(".ju-entl"); l.appendChild(q); q.style.marginTop = "0"; }
  if (ecartee(o)) { const e = J.v[o.id].ec; el.querySelector(".f-hd").insertAdjacentHTML("afterend", `<div class="ju-ec"><span><b>Écartée par le tri.</b> ${esc(e[0])}${e[2] ? ` : <span class="ju-cit">« ${txt(e[2])} »</span>` : ""}</span>${btRemettre(o.id)}</div>`); }
  const c = el.querySelector(".crit"), ap = c ? c.closest(".bloc") : [...el.querySelectorAll(".bloc")].find(b => /Pas encore de note/.test(b.textContent));
  if (!c && ap) ap.querySelector(".note").textContent = triee(o) || traitee(o) ? "L'annonce ne donne pas assez d'infos pour une note." : "Lance le tri dans la page Juge pour noter cette offre.";
  if (ap && !el.querySelector(".ju-pq")) { const t = J.e.pq[o.id] || ""; ap.insertAdjacentHTML("afterend", `<div class="ju-pq"><h4>Pour le Juge : pourquoi oui, pourquoi non ? <span style="font-family:inherit">(facultatif)</span></h4><textarea id="ju-pq" rows="1" maxlength="4000" data-o="${esc(o.id)}" placeholder="Écris en vrac, aussi long que tu veux.">${esc(t)}</textarea>${WIN ? `<div class="bas k"><span><kbd>Windows</kbd> + <kbd>H</kbd> pour dicter</span></div>` : ""}</div>`); const a = document.getElementById("ju-pq"); if (t) a.style.height = a.scrollHeight + "px"; }
  el.querySelectorAll(".crit .n").forEach(x => { const t = TIP[x.textContent.trim()]; if (t) x.title = t; });
  const r = el.querySelector(".regle"); if (r) r.innerHTML = `<span class="bec-pt"></span>Note calculée par des règles simples à partir de tes choix. Rien ne quitte ton ordinateur.`; }
/* un choix vient d'être fait : le garder comme retour, et dire ce que le Juge retient du « pourquoi » */
async function retour(o, avant) { if (!J.e || !o || o.exemple) return; const ap = o.statut === "non" ? false : (o.et || 0) >= 1 ? true : null; if (ap === avant) return;
  try { const t = (J.e.pq[o.id] || "").trim(); await vider(); const prets = J.e.retours >= J.e.besoin; await recharger(); if (!J.v[o.id]) await noter([o.id]); compteurs();
    const L = t && ap !== null ? await appel("raisons", t, ap) : []; const nouv = !prets && J.e.retours >= J.e.besoin && !J.e.proposee;
    if (ap !== null && (t || nouv)) toast((ap ? "Rangée dans « Intéressé »." : "Rangée dans « Pas pour moi ».") + (nouv ? " Le Juge a de quoi préparer une nouvelle version." : L.length ? " Le Juge retient : " + L.join(", ") + "." : " Le Juge garde tes mots.")); if (ouverte()) rendre(); } catch (e) { rate(e); } }
const choix = o => !o ? null : o.statut === "non" ? false : (o.et || 0) >= 1 ? true : null;

/* ---------- branchement, une seule fois, même si le module est réinstallé sans redémarrer ---------- */
function menu() { if ($('.side .it[data-v="juge"]')) return; const m = $('.side .it[data-v="cv"]'); if (!m) return; const r = m.cloneNode(true); r.dataset.v = "juge"; r.dataset.t = "Juge"; r.className = "it mod-juge"; r.querySelector(".lb").textContent = "Juge"; r.querySelector(".ic").innerHTML = ic(BAL).replace('"1.6"', '"1.5"');
  const n = r.querySelector(".n"); if (n) n.remove(); r.insertAdjacentHTML("beforeend", '<span class="n" id="n-juge"></span>'); m.after(r); }
function badge() { const e = document.getElementById("n-juge"); if (!e || !J.e) return; const n = aTrier().length; e.textContent = n || (J.e.proposee || J.e.retours >= J.e.besoin ? "1" : ""); }
function repartition(cle, v) { const bins = Array(20).fill(0); for (const id in J.v) { const x = (J.v[id].a[cle] || [])[0]; if (x != null) bins[Math.min(19, Math.floor(x / 5))]++; }
  const mx = Math.max(1, ...bins), ici = v < 0 ? -1 : Math.min(19, Math.floor(v / 5)); return `<div class="dist">${bins.map((b, i) => `<i class="${i === ici ? "ici" : ""}" style="height:${i === ici ? 100 : Math.max(8, b / mx * 100)}%"></i>`).join("")}</div>`; }
const H = { ecartee, surFiche, retour, choix, badge, poser, nu, clic, saisie, change, touche, repartition };
const deja = window.MerlyJuge; window.MerlyJuge = H;
function brancher() { if (deja) return; const on = f => (...a) => { if (MODULES.juge) try { return window.MerlyJuge[f](...a); } catch (e) { console.error(e); } };
  const v0 = VUES.voir; VUES.voir = o => v0(o) && !on("ecartee")(o);
  const fl = filtrerVue; filtrerVue = function () { on("poser")(); return fl.apply(this, arguments); };
  const c0 = compteurs; compteurs = function () { c0.apply(this, arguments); on("badge")(); };
  const f0 = fiche; fiche = function () { f0.apply(this, arguments); on("surFiche")(); };
  const d0 = distrib; distrib = function (k, v) { const o = LISTE[SEL]; return MODULES.juge && (!o || !o.exemple || document.querySelector(".ju-mod")) ? window.MerlyJuge.repartition(k, v) : d0(k, v); };
  const suivre = f => function () { const o = LISTE[SEL], a = choix(o), r = f.apply(this, arguments); setTimeout(() => on("retour")(o, a), 30); return r; };
  action = suivre(action); suivant = suivre(suivant); changerEtape = suivre(changerEtape);
  const s0 = DB.sauver, t0 = DB.sauverTout; DB.sauver = function (o) { return s0.call(this, window.MerlyJuge.nu(o)); }; DB.sauverTout = function (T) { return t0.call(this, T.map(window.MerlyJuge.nu)); };
  [["click", "clic"], ["input", "saisie"], ["change", "change"], ["keydown", "touche"]].forEach(([e, f]) => document.addEventListener(e, on(f))); }

const st = document.getElementById("ju-css") || document.head.appendChild(Object.assign(document.createElement("style"), { id: "ju-css" })); st.textContent = CSS;
brancher();
M.enregistrer({ id: ID, vue: "juge",
  page() { rendre(); if (J.e && !J.enc) recharger().then(() => { if (ouverte()) { rendre(); if (J.vue === "prog" && J.e.proposee && !J.apL) chargerApercu(J.e.proposee.n); if (J.vue === "compris") chargerCompris(); } }).catch(rate); },
  async demarrer() { menu(); try { J.err = ""; await recharger(); await noter(); afficher(); } catch (e) { J.err = e.message || String(e); console.error(e); if (ouverte()) rendre(); } },
  reglages(el) { el.innerHTML = `<div class="so-boite"><div class="so-li"><div><b>Les réglages du Juge sont dans sa page</b><div class="k">Tes métiers, ce qui compte, tes entreprises et l'historique des versions.</div></div><button class="bt noir" id="ju-ouvrir">Ouvrir le Juge</button></div></div>`; el.querySelector("#ju-ouvrir").onclick = () => { J.vue = "asp"; vue($('.side .it[data-v="juge"]')); }; },
  _etat: J, _trier: trier });
})();
